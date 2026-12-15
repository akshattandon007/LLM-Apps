# BillSage 📋💰

**Multi-agent bill optimizer — save hundreds on recurring bills.**

BillSage coordinates four specialized AI agents to analyze your bills, find better rates, calculate savings, and draft negotiation scripts so you can call your provider armed with leverage.

## How it works

```
You describe a bill → Bill Scanner → Market Comparer → Savings Calculator → Negotiator → 📋 Report
```

## Quick start

```bash
pip install -r requirements.txt  # (stdlib only, no real deps)
python -m billsage "I pay Verizon $85/month for 5G Play More"
```

## Examples

```bash
# Analyze a bill
python -m billsage "My Comcast internet bill is $69.99 for 300Mbps"

# Try built-in examples
python -m billsage --example internet
python -m billsage --example mobile
python -m billsage --example electricity

# Interactive mode
python -m billsage --interactive

# JSON output
python -m billsage --json "I pay Duke Energy $122.50/month"
```

## Architecture

| Agent | Responsibility |
|-------|---------------|
| **Bill Scanner** | Parses natural language bill descriptions into structured data |
| **Market Comparer** | Researches alternative plans and competing providers |
| **Savings Calculator** | Compares costs, computes annual savings, ranks options |
| **Negotiator** | Drafts retention scripts with competitor leverage |
| **Orchestrator** | Coordinates the pipeline, assembles the report |

## Project structure

```
billsage/
├── __init__.py        # Package root
├── __main__.py        # CLI entry point
├── orchestrator.py    # Pipeline coordinator
├── scanner.py         # Bill Scanner Agent
├── comparer.py        # Market Comparer Agent
├── calculator.py      # Savings Calculator Agent
├── negotiator.py      # Negotiator Agent
├── models.py          # Data models
└── utils.py           # Shared utilities
tests/
├── test_scanner.py
├── test_comparer.py
├── test_calculator.py
└── test_orchestrator.py
Decisions.md           # Architectural decisions log
Flow.md                # Execution trace & data flow
```

## License

MIT
