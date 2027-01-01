"""Format comparison results for terminal output."""

import sys
from .compare import ComparisonResult


# ANSI colour codes
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"
DIM = "\033[2m"


def _fmt(currency: str, price: float, unit: str) -> str:
    """Format a price with currency and unit, e.g. '$2.50/100g'."""
    if price == float("inf"):
        return "∞"
    return f"{currency}{price:.2f}/{unit}"


def print_comparison(result: ComparisonResult, use_color: bool = True) -> None:
    """Print a formatted comparison table to stdout."""
    if not result.entries:
        print("No entries to compare.")
        return

    c = lambda code, text: f"{code}{text}{RESET}" if use_color else text

    # Header
    cat_label = result.category.capitalize()
    print()
    print(c(BOLD, f"  📊 Price Comparison ({cat_label})"))
    print(c(DIM, f"  {'─' * 60}"))
    print()

    # Ranked table
    for i, entry in enumerate(result.entries):
        rank = i + 1
        marker = "⭐" if rank == 1 else "  "
        is_best = rank == 1
        is_worst = rank == len(result.entries)

        # Format the normalised price
        price_str = _fmt(entry.currency, entry.price_per_reference, entry.reference_unit)

        # Format original info
        orig = f"{entry.currency}{entry.original_price:.2f} for {entry.original_quantity:.0f} {entry.original_unit}"

        line = f"  {marker}  #{rank}  {c(GREEN if is_best else RED if is_worst else '', price_str):<22}  {c(DIM, orig):<30}"

        # Add badge for best value
        if is_best:
            line += c(GREEN, " ← BEST VALUE")

        print(line)

    print()
    print(c(DIM, f"  {'─' * 60}"))

    # Summary
    if result.savings_pct > 0:
        best_price = _fmt(result.best.currency, result.best.price_per_reference, result.best.reference_unit)
        worst_price = _fmt(result.worst.currency, result.worst.price_per_reference, result.worst.reference_unit)
        print(f"\n  {c(GREEN, 'Savings:')} {c(BOLD, f'{result.savings_pct:.1f}%')} cheaper than average of other options")
        print(f"  {c(GREEN, 'Best:')}   {best_price}  ({result.best.raw_text})")
        print(f"  {c(RED, 'Worst:')}  {worst_price}  ({result.worst.raw_text})")

    print()


def print_error(msg: str) -> None:
    """Print an error message to stderr."""
    print(f"{RED}Error:{RESET} {msg}", file=sys.stderr)


def print_help() -> None:
    """Print usage information."""
    print(f"""
{BOLD}PricePer{RESET} — Compare unit prices at a glance

{DIM}Usage:{RESET}
  python3 -m priceper "<price string 1>" "<price string 2>" ...
  python3 -m priceper -i         (interactive mode)
  echo "<prices>" | python3 -m priceper

{DIM}Examples:{RESET}
  python3 -m priceper "$4.99 for 12 oz" "3 for $12" "$1.99 each"
  python3 -m priceper "500g at $3.80" "2 lb for $5.99"
  python3 -m priceper -i

{DIM}Price string formats:{RESET}
  "$4.99 for 12 oz"    "3 for $12"          "500g at $3.80"
  "$2.50/100g"         "$1.99 each"         "£3.50 for 1L"
  "2 lb for $5.99"     "$5.99 - 2 lb bag"

{DIM}Units supported:{RESET}
  Mass:    g, kg, oz, lb
  Volume:  ml, l, fl oz, cup, pint, quart, gallon
  Count:   item, each, dozen

{DIM}Options:{RESET}
  -i, --interactive    Interactive mode (enter prices one by one)
  --no-color           Disable ANSI color output
  -h, --help           Show this help
""".strip())
