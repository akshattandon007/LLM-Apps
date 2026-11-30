# Decisions.md — Driftwatch

## 1. **CLI-first, not web**

**Chosen:** Python CLI with argparse  
**Rejected:** Web UI (Flask/Streamlit), Jupyter notebook, GUI app  
**Why:** Driftwatch is a monitoring/observability tool that integrates into existing agent pipelines. A CLI pipes cleanly into logs, dashboards, and CI/CD. A web UI adds deployment complexity that distracts from the core value. Users who want a dashboard can pipe the JSON output.

---

## 2. **Sentence-transformers as primary, char-n-gram fallback**

**Chosen:** sentence-transformers (`all-MiniLM-L6-v2`) with fallback to deterministic char-n-gram embedding  
**Rejected:** LLM API for every embedding, TF-IDF only, pre-computed static embeddings  
**Why:** sentence-transformers runs locally (free, no API key), gives semantically meaningful embeddings (384-dim), and the fallback means driftwatch works even without it. LLM API per embedding would be too slow and expensive for real-time monitoring. Pure TF-IDF misses semantic similarity.

---

## 3. **SQLite for persistence**

**Chosen:** SQLite via stdlib sqlite3  
**Rejected:** PostgreSQL, Redis, JSON file dump, in-memory only  
**Why:** SQLite gives structured querying (baseline averages, per-agent histories) with zero infrastructure. For a CLI tool that runs per-experiment, this is the right trade-off. In-memory would lose data between runs. JSON files would need ad-hoc query logic. PostgreSQL is overkill for local monitoring.

---

## 4. **Three-agent architecture**

**Chosen:** DriftScanner, AlignmentChecker, DriftReporter as separate classes  
**Rejected:** Single monolithic analyzer, microservice split, plugin-based  
**Why:** Three clear responsibilities — embedding/comparison, goal verification, reporting/alerting — each with its own data and failure modes. Monolithic would violate SRP. Microservices are over-engineered for a CLI tool. Plugins add interface complexity without immediate need.

---

## 5. **Cosine similarity over Euclidean distance**

**Chosen:** Cosine similarity  
**Rejected:** Euclidean distance, Manhattan distance, dot product, Jaccard similarity  
**Why:** Cosine similarity is the standard for semantic embedding comparison — it measures orientation (semantic direction) independent of magnitude (verbosity). An agent that writes more text about the same topic should still be "close" to co-agents. Euclidean penalizes length differences.

---

## 6. **Rolling baseline, not global baseline**

**Chosen:** Mean of first 5 pairwise comparisons as baseline per agent pair  
**Rejected:** Global mean across all pairs, fixed baseline of 1.0, no baseline  
**Why:** Each agent pair has a natural "dialect" similarity (two analysts may start at 0.9, analyst+skeptic at 0.6). A per-pair rolling baseline captures each pair's normal range. Global mean would miss pair-specific dynamics. Fixed 1.0 would trigger false positives for naturally-dissimilar pairs.

---

## 7. **Drift threshold as configurable parameter (default 0.30), not hardcoded**

**Chosen:** User-configurable `--drift-threshold` with sensible default (0.30)  
**Rejected:** Hardcoded 0.20, auto-detected threshold, unit-based threshold  
**Why:** Different tasks have different tolerance for drift. A creative brainstorming session expects diverse outputs (tolerate more drift). A fact-checking pipeline needs strict alignment. The default 0.30 is from the semantic drift literature (arXiv 2601.04170).

---

## 8. **Separate groupthink detection (similarity > 0.95)**

**Chosen:** Explicit `--groupthink-threshold` (default 0.95) for the *upper* bound  
**Rejected:** Single threshold treating both directions the same  
**Why:** Drift and groupthink are semantically different problems with different mitigations. Drift = agents lost alignment. Groupthink = agents lost diversity (all saying the same thing). Same-threshold logic would conflate them. 0.95 means "near-identical" in 384-dim embedding space.

---

## 9. **Synthetic simulation for demo, not production-only**

**Chosen:** `simulate` subcommand with generated multi-agent conversation turn data  
**Rejected:** CLI only works by hooking real agents (CrewAI/AutoGen), require machine learning framework dependency  
**Why:** A simulation mode lets users understand driftwatch immediately without setting up a multi-agent framework. The architecture supports real agent injection through the same `AgentOutput` model. Simulated agents use personality profiles (analyst, creative, skeptic) that naturally exhibit drift patterns.

---

## 10. **No external LLM API required for core functionality**

**Chosen:** Core drift detection works entirely offline with sentence-transformers  
**Rejected:** Require OpenAI/Anthropic API for embedding or analysis  
**Why:** Drift monitoring should not introduce external API dependencies that themselves could fail. Alerting during an agent run is the most critical time for monitoring. However, the AlignmentChecker optionally uses an LLM for richer goal restatement analysis when available.

---

## 11. **JSON report + CLI summary, not just terminal output**

**Chosen:** Both structured JSON (for piping/analysis) and formatted text (for reading)  
**Rejected:** Text-only output, JSON-only output  
**Why:** A DevOps monitoring tool needs machine-readable output (for dashboards, CI, log aggregation) AND human-readable output (for `driftwatch simulate` terminal session). Both are generated from the same internal `Dict` report.

---

## 12. **Per-agent config in SimulationConfig, not environment variables**

**Chosen:** `SimulationConfig` dataclass with CLI arg mapping  
**Rejected:** `.env` file, YAML config, JSON config  
**Why:** Python dataclasses are self-documenting, type-safe, and can be instantiated programmatically. CLI args map directly to config fields. A YAML file adds a dependency and indirection for a tool that only has ~10 parameters.

---

## 13. **Test strategy: model isolation + integration**

**Chosen:** Pytest with fixtures for each component, integration tests for end-to-end flows  
**Rejected:** Manual testing only, doctests, snapshot testing  
**Why:** 30 tests cover every component in isolation (models, storage, scanner, aligner, reporter, simulation) plus 3 integration flows. This catches regressions from any change. Doctests don't cover integration paths. Manual testing doesn't scale.

---

## 14. **Delta-based severity classification, not absolute similarity**

**Chosen:** Severity based on delta from baseline, not absolute similarity value  
**Rejected:** Threshold on absolute similarity (e.g., <0.5 = severe)  
**Why:** Two naturally divergent agents might have baseline 0.3. A drop to 0.2 is a bigger alarm than a drop from 0.9→0.7. Delta-based classification normalizes for pair-specific baselines. Also bakes in groupthink detection (high absolute similarity + positive delta → moderate severity).

---

## 15. **MIT License**

**Chosen:** MIT  
**Rejected:** GPL, Apache 2.0, proprietary, no license  
**Why:** MIT maximizes adoption for an infrastructure/monitoring tool. Users integrating driftwatch into their agent stack shouldn't worry about license compatibility. Apache 2.0 is equivalent in practice but has more text. GPL would deter corporate adoption.