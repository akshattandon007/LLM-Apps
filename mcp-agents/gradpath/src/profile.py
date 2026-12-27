"""Get detailed profile for a specific college."""

from __future__ import annotations

from src.models import College
from src.scorecard import get_college_profile


def _money(v: int | None) -> str:
    return f"${v:,}" if v is not None else "N/A"


def _pct(v: float | None) -> str:
    return f"{v * 100:.1f}%" if v is not None else "N/A"


def _format_profile(c: College) -> str:
    """Format a College model into a readable profile."""
    lines: list[str] = []
    lines.extend(
        (
            f"{c.name}",
            f"{c.city}, {c.state}",
            "",
            "COSTS",
            f"  Net price (avg after aid):  {_money(c.net_price)}",
            f"  Tuition (in-state):         {_money(c.tuition_in_state)}",
            f"  Tuition (out-of-state):     {_money(c.tuition_out_of_state)}",
            "",
            "OUTCOMES",
            f"  Graduation rate (4yr):      {_pct(c.graduation_rate)}",
            f"  Median earnings (10 yrs):   {_money(c.median_earnings)}",
            "",
            "ADMISSIONS",
            f"  Average SAT:                 {c.sat_average or 'N/A'}",
            f"  ACT midpoint:                {c.act_midpoint or 'N/A'}",
            "",
            "STUDENT BODY",
            f"  Enrollment:                  {c.enrollment_size:,}"
            if c.enrollment_size
            else "  Enrollment: N/A",
            "",
        )
    )

    if c.programs:
        lines.append("PROGRAMS")
        for p in c.programs:
            lines.append(f"  - {p}")

    return "\n".join(lines)


async def college_profile(school_name: str) -> str:
    """Get a detailed profile for a specific college by name."""
    c = await get_college_profile(school_name)
    if c is None:
        return f"College '{school_name}' not found. Try a different name or use find_colleges to search."

    return _format_profile(c)
