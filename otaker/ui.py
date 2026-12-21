

from __future__ import annotations
from .deps import sys

# ═══════════════════════════════════════════════════════════════════
#   COLORS
# ═══════════════════════════════════════════════════════════════════

class C:
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    BOLD    = "\033[1m"
    RESET   = "\033[0m"
    MAGENTA = "\033[95m"
    BLUE    = "\033[94m"
    DIM     = "\033[2m"
    ORANGE  = "\033[38;5;208m"
    LBLUE   = "\033[38;5;39m"
    PINK    = "\033[38;5;213m"

def c(text, *codes) -> str:
    return "".join(codes) + str(text) + C.RESET

def _tty() -> bool:
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()

def strip_ansi(s: str) -> str:
    import re
    return re.sub(r"\033\[[0-9;]*m", "", s)
