# 🔬 Driftwatch — Real-Time Semantic Drift Monitor for Multi-Agent Systems

**Driftwatch** detects when your multi-agent AI system silently loses alignment — agents drifting apart semantically, converging into groupthink, or pursuing different goals than intended. It's the observability tool you didn't know you needed until your 5-agent committee starts contradicting itself.

##  Problem

Multi-agent LLM systems suffer from **semantic drift** — agents that started with a shared goal gradually develop divergent interpretations. Research (arXiv 2601.04170) shows a **42% reduction in task success** from accumulated drift. Existing observability tools (Langfuse, Arize) monitor model outputs, not *alignment between agents*.

Driftwatch gives you:
- **Real-time drift detection** — pairwise cosine similarity between agent outputs
- **Groupthink alerts** — agents that converged to near-identical reasoning
- **Goal alignment checking** — agents restating the shared goal for comparison
- **Trend tracking** — drift trajectory over conversation rounds
- **No LLM API required for core scanning** — uses free local sentence-transformers

## Quick Start

```bash
# Install
pip install driftwatch

# Or clone and install from source
cd driftwatch
pip install -r requirements.txt
pip install -e .
```

> **Note:** sentence-transformers downloads the `all-MiniLM-L6-v2` model (~80MB) on first use. The fallback char-n-gram mode works without it.

## Usage

### Run a Simulation (3 agents, 5 rounds)

```bash
driftwatch simulate --agents 3 --rounds 5 --task "design a fraud detection system"
```

This launches 3 synthetic agents with different perspectives (analyst, engineer, skeptic). The last agent is programmed to progressively drift so you can see Driftwatch in action.

### Custom Drift Thresholds

```bash
driftwatch simulate \
  --agents 4 \
  --rounds 8 \
  --task "evaluate this investment strategy" \
  --drift-threshold 0.20 \
  --groupthink-threshold 0.92
```

### View History from a Previous Run

```bash
driftwatch history --db driftwatch_output/driftwatch.db
```

### List Tracked Agents

```bash
driftwatch agents --db driftwatch_output/driftwatch.db
```

## Output Example

```
╔══════════════════════════════════════╗
║      DRIFTWATCH — Drift Report       ║
╚══════════════════════════════════════╝

Status: DRIFT_DETECTED
Total pair comparisons: 15
Drift events: 2 severe, 3 moderate, 4 mild
Groupthink events (too similar): 1
Average similarity: 0.412
Average drift delta: -0.187

⚠ Most divergent pair:
  Agent_2 ↔ Agent_0
  Similarity: 0.241
  Delta: -0.413 [severe]

— Alignment Check —
  ✅ Agent_0: goal-sim=0.891 — Well-aligned
  ⚠️ Agent_2: goal-sim=0.423 — CRITICAL divergence
```

## Driftwatch API

Driftwatch has 3 internal agent roles that work together:

| Agent | Role | What It Does |
|-------|------|-------------|
| **DriftScanner** | Embedding & Similarity | Embeds agent outputs with sentence-transformers, tracks rolling baselines per agent pair, computes pairwise cosine similarity |
| **AlignmentChecker** | Goal Verification | Prompts each agent to restate the shared goal in its own words, compares interpretations for semantic divergence |
| **DriftReporter** | Alerting & Reporting | Classifies drift severity, generates structured JSON reports, creates human-readable summaries, fires real-time alerts |

### Programmatic Usage

```python
from driftwatch.models import SimulationConfig
from driftwatch.scanner import DriftScanner
from driftwatch.reporter import DriftReporter
from driftwatch.aligner import AlignmentChecker
from driftwatch.storage import DriftStore

config = SimulationConfig(agent_count=3, rounds=5, task="analyze this proposal")
store = DriftStore("my_run.db")
scanner = DriftScanner(config, store)
reporter = DriftReporter(config, store)

# Feed agent outputs in real-time
scanner.scan_output(agent_output)
records = scanner.check_pairs(current_round)

# Generate report
report = reporter.generate_report(records)
summary = reporter.print_summary(report)
```

## Architecture

```
┌─────────────────────────────────────────┐
│              CLI (driftwatch)            │
│         simulate | history | agents      │
└──────────────┬──────────────────────────┘
               │
      ┌────────┴──────────────┐
      │   DriftScanner        │
      │   - sentence-transformers       │
      │   - cosine similarity           │
      │   - rolling baselines           │
      └────────┬──────────────┘
               │
      ┌────────┴──────────────┐
      │   AlignmentChecker    │
      │   - goal restatement  │
      │   - semantic comparison         │
      └────────┬──────────────┘
               │
      ┌────────┴──────────────┐
      │   DriftReporter       │
      │   - severity classify │
      │   - JSON + CLI output │
      │   - real-time alerts  │
      └────────┬──────────────┘
               │
      ┌────────┴──────────────┐
      │   DriftStore (SQLite)  │
      │   - persistent history │
      │   - baseline tracking  │
      └───────────────────────┘
```

## Tests

```bash
pip install pytest
pytest tests/ -v
```

30 tests across models, storage, scanner, reporter, alignment, simulation, and integration.

## Roadmap

- [ ] Real agent hook — intercept outputs from CrewAI/LangGraph/AutoGen
- [ ] Web dashboard with real-time drift charts
- [ ] Slack/Discord webhook alerts
- [ ] Multi-run trend analysis across experiments
- [ ] Configurable alert routing per severity level

## License

MIT

---

**Why Driftwatch?** Because multi-agent systems need performance monitoring too — and performance isn't just about latency and tokens. It's about whether your agents are still working on the same problem.