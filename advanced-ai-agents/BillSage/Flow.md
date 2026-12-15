# Execution Flow

## Entry point

```
python -m billsage "I pay Verizon $85/month for 5G Play More"
```

## Module dependency graph

```
billsage/__main__.py
  └── billsage/orchestrator.py ──────────────┐
        ├── billsage/scanner.py              │
        │     └── billsage/models.py         │
        │     └── billsage/utils.py          │
        ├── billsage/comparer.py             │
        │     └── billsage/models.py         │
        ├── billsage/calculator.py           │
        │     └── billsage/models.py         │
        └── billsage/negotiator.py           │
              └── billsage/models.py         │
                                             │
billsage/models.py ◄─────────────────────────┘
billsage/utils.py ◄──────────────────────────┘
```

## Execution trace (CLI path)

### 1. `__main__.main()`
   - Parses CLI args via `argparse`
   - Routes to `run_single()`, `run_interactive()`, or example mode

### 2. `run_single(text, output_json, output_path)`
   - Instantiates `BillSageOrchestrator`
   - Calls `orchestrator.analyze(text)`

### 3. `BillSageOrchestrator.analyze(user_input)`

   **Step 3a — `BillScannerAgent.scan(text)`**
   ```
   input: "I pay Verizon $85/month for 5G Play More with 50GB data"
   output: BillDetails(provider="Verizon", monthly_cost=85.0, ...)
   ```
   Call chain:
   - `_extract_provider()` — matches against known provider list, regex fallback
   - `_extract_monthly_cost()` — regex patterns for "$X/month", "X dollars a month"
   - `_extract_plan_name()` — patterns like "Plan: X", "X plan"
   - `_extract_speed()` — "300Mbps", "300mbps"
   - `_extract_data_allowance()` — "50GB", "50gb"
   - `_extract_contract_term()` — "12 month contract", "2-year"
   - `guess_service_type()` — keyword matching on provider + text
   - `_calculate_confidence()` — 0.0-1.0 based on field completeness

   **Step 3b — `MarketComparerAgent.compare(bill)`**
   ```
   input: BillDetails(provider="Verizon", service_type=MOBILE, monthly_cost=85.0)
   output: [AlternativePlan, AlternativePlan, ...]
   ```
   Call chain:
   - Checks `_known_alternatives[service_type]` — curated list of competitors
   - Calls `_get_provider_alternatives(bill)` — same-provider upgrade/downgrade options
   - Checks market rate vs `_market_rates[service_type]["avg"]`
   - Deduplicates by provider name
   - Returns sorted list of `AlternativePlan` objects

   **Step 3c — `SavingsCalculatorAgent.analyze(bill, alternatives)`**
   ```
   input: BillDetails + [AlternativePlan, ...]
   output: SavingsAnalysis
   ```
   Call chain:
   - Computes `current_monthly` (base + fees) and `current_annual`
   - For each alternative:
     - Computes effective monthly (handling promo periods)
     - Computes `monthly_saving` and `annual_saving`
     - Adjusts for setup fees
     - Assigns score = annual_saving
   - Sorts by score (highest first)
   - Sets `best_alternative`, `max_monthly_savings`, `max_annual_savings`
   - Determines `switching_difficulty` (hard/medium/easy based on contract)
   - Calls `_generate_recommendation()` for plain-language advice

   **Step 3d — `NegotiatorAgent.draft_script(bill, savings)`**
   ```
   input: BillDetails + SavingsAnalysis
   output: NegotiationScript
   ```
   Call chain:
   - `_build_opener()` — greeting + statement of intent + competitor leverage
   - `_build_key_points()` — cost breakdown, talking points, strategy
   - `_expected_offers()` — what retention offers to expect (based on service type)
   - `_build_closing()` — polite closing + request for confirmation
   - Looks up `provider_retention_numbers` map for direct dial number

   **Step 3e — `BillSageOrchestrator._generate_summary()`**
   - One-paragraph summary based on whether savings were found

   **Step 3f — `BillSageOrchestrator._generate_tips()`**
   - Contextual money-saving tips based on bill details

### 4. Output formatting

   **Human-readable mode (default):**
   - Formatted string with sections: bill details → savings → recommendation → script → tips

   **JSON mode (`--json`):**
   - Serialized `dict` with summary, bill, savings, script, tips

   **File output (`--output`):**
   - `save_report()` writes JSON to specified path

## Data flow diagram

```
USER INPUT: "I pay Verizon $85/month for 5G Play More"
     │
     ▼
┌─────────────────┐
│ BillScanner     │  Parses text → structured BillDetails
│ Agent           │  ┌─────────────────────────────┐
│                 │  │ provider: "Verizon"          │
│  regex          │  │ service_type: MOBILE         │
│  keyword match  │  │ monthly_cost: 85.0           │
│                 │  │ plan: "5G Play More"         │
└────────┬────────┘  │ data_allowance: 50GB         │
         │           └─────────────────────────────┘
         ▼
┌─────────────────┐
│ MarketComparer  │  Finds alternatives → [AlternativePlan...]
│ Agent           │  ┌─────────────────────────────┐
│                 │  │ Mint Mobile $15/mo           │
│  known alts     │  │ Visible $25/mo               │
│  provider alts  │  │ T-Mobile $60/mo              │
│  market avg     │  │ Market Avg $55/mo            │
└────────┬────────┘  └─────────────────────────────┘
         │
         ▼
┌─────────────────┐
│ SavingsCalc     │  Compares → SavingsAnalysis
│ Agent           │  ┌─────────────────────────────┐
│                 │  │ current_annual: $1,020       │
│  cost compare   │  │ max_savings: $780/yr         │
│  rank/sort      │  │ best: Mint Mobile            │
│  difficulty     │  │ difficulty: easy             │
└────────┬────────┘  └─────────────────────────────┘
         │
         ▼
┌─────────────────┐
│ Negotiator      │  Drafts script → NegotiationScript
│ Agent           │  ┌─────────────────────────────┐
│                 │  │ opener: "Hi, I'm calling..." │
│  template       │  │ key_points: [5 items]        │
│  provider map   │  │ retention_number: 1-800-...  │
└────────┬────────┘  └─────────────────────────────┘
         │
         ▼
┌─────────────────┐
│ BillSageReport  │  Assembled output
│                 │  ├── bill (BillDetails)
│                 │  ├── savings (SavingsAnalysis)
│                 │  ├── script (NegotiationScript)
│                 │  ├── tips [list]
│                 │  └── summary (str)
└─────────────────┘
```

## Interactive mode flow

```
__main__.run_interactive()
  │
  └── loop:
       ├── input(">> ")  ← user types bill description
       ├── run_single(text)
       │     └── (same pipeline as above)
       └── print formatted report
```

## Test execution paths

### `tests/test_scanner.py`
- Tests each extraction function in isolation
- Edge cases: empty text, unknown providers, contract terms, data allowances

### `tests/test_comparer.py`
- Tests known alternatives per service type
- Deduplication logic
- Provider-specific alternative suggestions

### `tests/test_calculator.py`
- Savings calculation correctness
- Zero-savings edge case
- Contract-based switching difficulty
- Fee inclusion in effective monthly

### `tests/test_orchestrator.py`
- Full pipeline integration tests
- File output verification
- Report completeness checks
