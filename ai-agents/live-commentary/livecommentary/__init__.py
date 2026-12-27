"""live-commentary: pluggable, multilingual live sports commentary.

Public surface:
    from livecommentary import Runner, create_provider
    from livecommentary.engine import ClaudeEngine, TemplateEngine
"""

from .models import (
    EventType,
    MatchEvent,
    MatchState,
    MatchSummary,
    Team,
)
from .providers import create_provider
from .runner import CommentaryLine, Runner

__version__ = "1.0.0"

__all__ = [
    "CommentaryLine",
    "EventType",
    "MatchEvent",
    "MatchState",
    "MatchSummary",
    "Runner",
    "Team",
    "__version__",
    "create_provider",
]
