# Flow.md — Driftwatch Execution Trace

## CLI Entry Point

```
run.py
 └─ driftwatch.cli:main()
     └─ args.func(args)  → dispatches to cmd_simulate / cmd_history / cmd_agents
```

### Command: `driftwatch simulate`

```
cmd_simulate(args)
 │
 ├── 1. Build SimulationConfig from CLI arguments
 │     └── models.SimulationConfig(agent_count, rounds, task, thresholds, ...)
 │
 ├── 2. Instantiate core components
 │     ├── DriftStore(db_path)          → storage.py
 │     ├── DriftScanner(config, store)  → scanner.py
 │     ├── AlignmentChecker(config, store) → aligner.py
 │     └── DriftReporter(config, store) → reporter.py
 │
 ├── 3. Instantiate SimulationRunner(config) → simulation.py
 │
 ├── 4. For each round (1..rounds):
 │     │
 │     ├── 4a. runner.run_round(round_num)
 │     │     └── For each agent:
 │     │           └── simulation.py:SimulationRunner._gen_output(agent_name, profile, round, task)
 │     │               ├── Compute drift_factor from round_number for drift agents
 │     │               ├── Select opener template based on drift_factor range
 │     │               └── Return synthesized analysis text
 │     │
 │     ├── 4b. For each output:
 │     │     └── scanner.scan_output(output)
 │     │           ├── store.save_output(output)  → SQLite INSERT
 │     │           ├── scanner._embed(text)
 │     │           │     ├── Attempt: sentence_transformers.SentenceTransformer.encode(text)
 │     │           │     └── Fallback: scanner._fallback_embed(text, dim=384)
 │     │           │           ├── Hash-based char frequency → 384-dim vector
 │     │           │           └── L2 normalize
 │     │           └── Cache in scanner._embed_cache[agent_name]
 │     │
 │     └── 4c. records = scanner.check_pairs(round_num)
 │           ├── For each unique agent pair (i, j):
 │           │     ├── scanner.cosine_similarity(vec_a, vec_b)
 │           │     ├── store.get_baseline_similarity(a, b)
 │           │     │     └── SQLite: AVG(first 5 drift_records for pair)
 │           │     ├── delta = similarity - baseline
 │           │     ├── severity = scanner._classify_severity(delta, similarity)
 │           │     │     ├── > groupthink_threshold → MILD or MODERATE (by delta sign)
 │           │     │     └── |delta| ranges → NONE / MILD / MODERATE / SEVERE
 │           │     ├── Build DriftRecord(delta, severity, ...)
 │           │     └── store.save_drift(record) → SQLite INSERT
 │           └── Return List[DriftRecord]
 │
 ├── 5. Generate alignment check
 │     ├── For each tracked agent:
 │     │     ├── aligner._query_restatement(agent, goal, recent_output)
 │     │     │     └── Extract first line of agent's recent work as restatement
 │     │     ├── aligner._compute_goal_similarity(restated, original)
 │     │     │     ├── Attempt: sentence_transformers emb + cosine sim
 │     │     │     └── Fallback: aligner._char_overlap(a, b) → 3-gram Jaccard
 │     │     └── aligner._generate_divergence_notes(restated, original, sim)
 │     │           └── Rule-based: >0.8="aligned" / >0.6="minor" / >0.4="significant" / else="CRITICAL"
 │     └── Return List[AlignmentResult]
 │
 ├── 6. reporter.generate_report(all_records, alignment_results)
 │     ├── Compute summary stats (severity counts, avg_similarity, avg_delta)
 │     ├── Find most_divergent_pair (min delta)
 │     ├── Build drift_timeline (round -> pair -> similarity -> delta)
 │     └── Return Dict report
 │
 ├── 7. reporter.print_summary(report)
 │     └── Format box-drawing summary text
 │
 └── 8. Write report to output_dir/drift_report.json
```

### Command: `driftwatch history`

```
cmd_history(args)
 ├── DriftStore(db_path)          → storage.py
 ├── DriftReporter(config, store) → reporter.py
 ├── store.get_recent_drift(limit)
 │     └── SQLite: SELECT * FROM drift_records ORDER BY timestamp DESC
 ├── reporter.generate_report(records)
 └── reporter.print_summary(report)
```

### Command: `driftwatch agents`

```
cmd_agents(args)
 ├── DriftStore(db_path)  → storage.py
 ├── store.get_all_agents()
 │     └── SQLite: SELECT DISTINCT agent_name FROM agent_outputs
 └── For each agent:
       └── store.get_recent_outputs(agent, limit=1)
```

---

## Module Dependency Graph

```
run.py
  └── driftwatch.cli
        ├── driftwatch  ← (__init__.py - version only)
        │
        ├── driftwatch.models        (no deps — dataclasses + Enum)
        ├── driftwatch.storage       (stdlib sqlite3, models.AgentOutput/DriftRecord)
        ├── driftwatch.scanner       (numpy, sentence_transformers [optional], models.*, storage.DriftStore)
        ├── driftwatch.aligner       (sentence_transformers [optional], models.*, storage.DriftStore)
        ├── driftwatch.reporter      (models.*, storage.DriftStore)
        └── driftwatch.simulation    (models.SimulationConfig/AgentOutput, random)
```

**Direction of imports:**
```
models ← no dependencies
    ↑
storage ─── uses models (AgentOutput, DriftRecord, DriftSeverity)
    ↑
scanner ─── uses models + storage
aligner ─── uses models + storage
reporter ── uses models + storage
simulation ── uses models (SimulationConfig, AgentOutput)
    │
    └── all used by cli.py
```

---

## Data Flow

```
User CLI args
      │
      v
SimulationConfig (dataclass) ────────────────────┐
      │                                           │
      v                                           v
SimulationRunner.run_round()              DriftScanner / AlignmentChecker
      │                                           │
      v                                           v
AgentOutput(text, agent, round)          Embedding vector (384-dim float32[])
      │                                           │
      └─────→ DriftScanner.scan_output() ───────→ SQLite: agent_outputs
                      │
                      v
              Cosine Similarity Matrix
              (for each pair A-B)
                      │
                      v
              DriftRecord(delta, severity) ─────→ SQLite: drift_records
                      │
                      v
              DriftReporter.generate_report()
                      │
             ┌────────┴────────┐
             v                 v
       JSON Report      CLI Summary
      (drift_report.json)  (stdout)
```

---

## Key Design Patterns

| Pattern | Where | Why |
|---------|-------|-----|
| **Strategy** | Scanner._embed() | Two strategies: sentence-transformers (primary) and char-n-gram (fallback) |
| **Repository** | DriftStore | Single source of truth for all persisted data; abstracts SQLite |
| **Builder** | Reporter.generate_report() | Builds complex report dict step by step from raw records |
| **Observer** | Scanner.check_pairs() | Periodically observes outputs and notifies reporter of drift events |