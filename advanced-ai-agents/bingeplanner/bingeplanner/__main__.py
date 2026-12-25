"""Allow running as: python -m bingeplanner"""

from .cli import main
import sys

sys.exit(main())
