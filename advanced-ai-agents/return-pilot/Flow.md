# Flow — Return Pilot

## Module Dependency Graph

```
main.py
 ├── models.py                    (dataclasses: Purchase, ReturnPolicy, ReturnAction, ReturnStatus)
 ├── store.py                     (JSON persistence: save/load purchases & policies)
 │    └── models.py
 └── agents/
      ├── email_parser.py         (parse email/text → Purchase objects)
      │    └── models.py
      ├── policy_lookup.py        (check deadlines against retailer policies)
      │    └── models.py
      ├── calendar_agent.py       (schedule reminder actions)
      │    └── models.py
      ├── label_gen.py            (generate QR-code labels / printable instructions)
      │    └── models.py
      └── refund_tracker.py       (track return-shipment → refund lifecycle)
           └── models.py
```

## Execution Flow: `main.py orchestrator_scan()`

```
orchestrator_scan(purchases, policies)
 │
 ├── policy_lookup.run(purchases, policies)
 │    └── For each purchase:
 │         ├── policies.get(retailer)      → ReturnPolicy or None
 │         ├── calculate_deadline()         → deadline_date
 │         ├── Compare deadline with today  → ReturnStatus update
 │         ├── Check restocking fee         → action (restocking_fee_warning)
 │         └── Return list[ReturnAction]
 │              ├── window_expired       [if days_remaining < 0]
 │              ├── deadline_approaching [if 0 < days_remaining <= 5]
 │              └── within_window        [otherwise]
 │
 ├── calendar_agent.run(purchases)
 │    └── For each active purchase:
 │         ├── Check days_until_deadline
 │         ├── Match against [5, 2, 1] day windows
 │         └── Return list[ReturnAction]
 │              ├── reminder             [at exact windows]
 │              └── deadline_alert       [within 5 days, general]
 │
 ├── label_gen.run(purchases, policies)
 │    └── For each purchase needing label:
 │         ├── LabelGen._retailer_return_url() → URL or None
 │         ├── generate_qr_label()             → PNG file path or None
 │         │    └── qrcode.make(qr_data)       → QR image
 │         │    └── PIL.ImageDraw.text()       → info banner
 │         └── generate_printable_instructions() → .txt file path
 │         └── Return list[ReturnAction]
 │              ├── label_generated        [QR code created]
 │              ├── instructions_generated [fallback text]
 │
 └── refund_tracker.run(purchases)
      └── For each purchase in return/refund flow:
           ├── Check status: RETURN_INITIATED → awaiting_dropoff
           ├── Check status: IN_TRANSIT       → in_transit_alert
           ├── Check status: REFUND_PENDING   → refund_delayed
           └── Return list[ReturnAction]
```

## CLI Command Flow

```
main.py add <retailer> <item> <price>
 │
 ├── (1) Create Purchase with today's date
 ├── (2) orchestrator_scan()                    ← runs ALL agents
 │    ├── policy_lookup → sets status, deadline
 │    ├── calendar_agent → sets reminders
 │    ├── label_gen → generates label  (if QR-supported)
 │    └── refund_tracker → checks flow
 ├── (3) save_purchases() to JSON
 └── (4) Print confirmation + actions

main.py scan
 │
 ├── (1) load_purchases() from JSON
 ├── (2) orchestrator_scan()                    ← runs ALL agents
 └── (3) Group actions by priority: urgent > recommended > info

main.py list [--all]
 │
 ├── load_purchases()
 └── Sort by deadline_date → print formatted table

main.py initiate <id>
 │
 ├── load_purchases()
 ├── Set purchase.status = RETURN_INITIATED
 └── save_purchases()

main.py track <id> <status>
 │
 ├── load_purchases()
 ├── Set purchase.status = new status
 │    (in_transit | refund_pending | refunded | failed)
 └── save_purchases()

main.py status
 │
 ├── load_purchases()
 ├── load_policies()
 └── Print aggregate counts
```

## Data Flow: Purchase Lifecycle

```
PENDING ──→ WITHIN_WINDOW ──→ DEADLINE_SOON ──→ EXPIRED
                 │                    │
                 │                    └──→ RETURN_INITIATED
                 └──→ RETURN_INITIATED
                           │
                           ↓
                      LABEL_GENERATED
                           │
                           ↓
                       IN_TRANSIT
                           │
                           ↓
                    REFUND_PENDING ──→ REFUNDED
                           │
                           └──→ FAILED
```

## File Structure

```
~/.return-pilot/                    # User data directory
 ├── purchases.json                  # All tracked purchases
 ├── policies.json                   # Cached return policies
 └── labels/                         # Generated label files
      ├── return_<id>.png           # QR-code labels
      └── instructions_<id>.txt     # Printable instructions
```
