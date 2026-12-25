# Flow.md — BingePlanner Execution Flow

## Module Dependency Graph

```
bingeplanner/__main__.py  ──>  bingeplanner/cli.py
                                      │
                                      ├──> bingeplanner/coordinator.py
                                      │         │
                                      │         ├──> bingeplanner/show_service.py
                                      │         │         └──> bingeplanner/models.py
                                      │         │
                                      │         ├──> bingeplanner/tracker.py
                                      │         │         └──> bingeplanner/models.py
                                      │         │
                                      │         ├──> bingeplanner/recap.py
                                      │         │         └──> bingeplanner/models.py
                                      │         │
                                      │         └──> bingeplanner/scheduler.py
                                      │                   └──> bingeplanner/models.py
                                      │
                                      └──> bingeplanner/models.py (dataclasses)

tests/test_show_service.py  ──>  bingeplanner/show_service.py
tests/test_tracker.py       ──>  bingeplanner/tracker.py
tests/test_scheduler.py     ──>  bingeplanner/scheduler.py
tests/test_coordinator.py   ──>  bingeplanner/coordinator.py
```

## Execution Paths

### 1. Show Search Path
```
CLI: bingeplanner search "Severance"
 │
 ├── cli.py: main() → parse args → cmd_search()
 │    │
 │    └── BingeCoordinator.search_show("Severance")
 │         │
 │         └── show_service.search_shows("Severance")
 │              │
 │              ├── urllib.request → GET /search/shows?q=Severance
 │              ├── JSON parse response
 │              └── Return list[Show] (models.py dataclass)
 │
 └── CLI prints show cards (name, ID, status, genres, summary)
```

### 2. Watch Group Creation Path
```
CLI: bingeplanner group create "Severance"
 │
 ├── cli.py: main() → cmd_group() → cmd_group_create()
 │    │
 │    ├── BingeCoordinator.search_show("Severance")  [see above]
 │    ├── User picks first result (or only result)
 │    │
 │    └── BingeCoordinator.create_group(show_id, "Severance")
 │         │
 │         └── tracker.create_group(456, "Severance")
 │              │
 │              ├── Read ~/.bingeplanner/groups.json
 │              ├── Append new group entry
 │              └── Write file
 │
 └── CLI: "✅ Created watch group for 'Severance'"
```

### 3. Add Friend Path
```
CLI: bingeplanner group add "Severance" --name Alice --season 1 --episode 3
 │
 ├── cli.py: main() → cmd_group() → cmd_group_add()
 │    │
 │    └── BingeCoordinator.add_friend_to_group("Severance", "Alice", 1, 3)
 │         │
 │         └── tracker.add_friend("Severance", "Alice", 1, 3)
 │              │
 │              ├── find_group("Severance") → read JSON, match name
 │              ├── Remove existing "Alice" entry (if any)
 │              ├── Append Friend(name="Alice", season=1, episode=3)
 │              └── _update_group() → write JSON
 │
 └── CLI: "✅ Added Alice (S01E03) to 'Severance'."
```

### 4. Generate Watch Plan Path
```
CLI: bingeplanner plan "Severance"
 │
 ├── cli.py: main() → cmd_plan()
 │    │
 │    └── BingeCoordinator.generate_plan("Severance")
 │         │
 │         ├── tracker.find_group("Severance")
 │         │    └── Read JSON → WatchGroup with friends list
 │         │
 │         ├── group.min_watched() → (1, 1) [least-watched friend]
 │         │
 │         ├── BingeCoordinator.get_next_group_episode(group)
 │         │    │
 │         │    └── show_service.get_next_episode(456, 1, 1)
 │         │         │
 │         │         ├── show_service.get_episodes(456)
 │         │         │    └── GET /shows/456/episodes
 │         │         │
 │         │         └── Find episode after S01E01 → Return Episode
 │         │
 │         └── Build WatchPlan(show_name, episode, participants)
 │
 └── CLI prints:
     📋 Watch Plan for 'Severance'
        Participants: Alice, Bob
        📽️ Next group watch: S01E02 — The Aftermath
        📊 Progress Gap: Alice is ahead by 2 episodes
```

### 5. Catch-Up Recap Path
```
CLI: bingeplanner recap "Severance" --name Bob
 │
 ├── cli.py: main() → cmd_recap()
 │    │
 │    └── BingeCoordinator.get_recap_for_friend("Severance", "Bob")
 │         │
 │         ├── tracker.find_group("Severance")
 │         ├── Find friend "Bob" in group
 │         │
 │         ├── show_service.get_episodes_up_to(456, 1, 3)
 │         │    └── GET /shows/456/episodes → filter up to S01E03
 │         │
 │         └── recap.generate_recap(episodes, last_ep)
 │              └── Template-based: Season headers → episode cards
 │
 └── CLI prints structured recap with no spoilers beyond Bob's position
```

### 6. Spoiler Risk Check Path
```
CLI: bingeplanner spoiler "Severance" --day Wednesday
 │
 ├── cli.py: main() → cmd_spoiler()
 │    │
 │    └── BingeCoordinator.check_spoiler_risk("Severance", "Wednesday")
 │         │
 │         ├── tracker.find_group("Severance")
 │         ├── Find max_watched and min_watched friends
 │         ├── Calculate episode gap
 │         └── Return severity message based on gap size
 │
 └── CLI: "🔴 Spoiler risk! Alice is 4 episodes ahead of Bob."
```

### 7. Progress Update Path
```
CLI: bingeplanner progress "Severance" --name Alice --season 2 --episode 1
 │
 ├── cli.py: main() → cmd_progress()
 │    │
 │    └── BingeCoordinator.update_progress("Severance", "Alice", 2, 1)
 │         │
 │         └── tracker.update_progress("Severance", "Alice", 2, 1)
 │              │
 │              ├── find_group → find friend → update fields
 │              └── _update_group() → write JSON
 │
 └── CLI: "✅ Updated Alice to S02E01 on 'Severance'."
```

## Key Data Flow

```
User Input (CLI args)
    │
    ▼
cli.py (argparse parsing & dispatch)
    │
    ▼
BingeCoordinator (orchestration layer)
    │
    ├──► show_service.py ◄──► TVMaze API (HTTP/JSON)
    │
    ├──► tracker.py ◄──► ~/.bingeplanner/groups.json (JSON file)
    │
    ├──► scheduler.py (pure logic, no I/O)
    │
    └──► recap.py (pure logic, no I/O)
    │
    ▼
Formatted Output (stdout)
```

## Agent Interaction Model

The "multi-agent" aspect is implemented as a **coordinator pattern** — not separate processes, but separate concerns:

| Agent Role | Module | Responsibility |
|---|---|---|
| **Show Agent** | `show_service.py` | Fetches and parses show/episode data from TVMaze |
| **Tracker Agent** | `tracker.py` | Maintains watch progress per friend per show |
| **Scheduler Agent** | `scheduler.py` | Finds common available time slots |
| **Recap Agent** | `recap.py` | Generates spoiler-free episode summaries |
| **Coordinator Agent** | `coordinator.py` | Orchestrates all agents for a given query |
| **CLI Agent** | `cli.py` | Parses user intent and formats output |

Each "agent" is a Python module with a single responsibility, called synchronously by the coordinator. This avoids the complexity of async IPC while preserving clean separation of concerns — if any agent needed to be replaced with an LLM-powered version, the interface boundary is already defined.
