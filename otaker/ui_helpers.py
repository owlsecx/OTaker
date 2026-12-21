

from __future__ import annotations
from .deps import Any, List, Optional, datetime, os, threading
from .ui import C, c

# ═══════════════════════════════════════════════════════════════════
#   UI HELPERS
# ═══════════════════════════════════════════════════════════════════

def clear() -> None:
    os.system("cls" if os.name == "nt" else "clear")

def pause() -> None:
    global INPUT_CLOSED
    try:
        input(c("\n  [↩] Press Enter to continue...", C.YELLOW))
    except EOFError:
        INPUT_CLOSED = True

def print_header(title: str) -> None:
    print()
    print(c("─" * 66, C.CYAN))
    print(c("  " + title, C.BOLD + C.CYAN))
    print(c("─" * 66, C.CYAN))

def section(title: str) -> None:
    print()
    print(c("  ┌─ " + title, C.YELLOW + C.BOLD))

def row(key: str, val: Any, width: int = 24, val_color: str = "") -> None:
    vc  = val_color or C.WHITE
    pad = width - len(str(key))
    print("  " + c("│", C.YELLOW) + "  " +
          c(str(key) + ":" + " " * max(pad, 1), C.CYAN) +
          c(str(val), vc))

def ok(msg: str) -> None:
    print("  " + c("[✔]", C.GREEN) + "  " + c(msg, C.WHITE))

def err(msg: str) -> None:
    print("  " + c("[✘]", C.RED) + "  " + c(msg, C.RED))

def warn(msg: str) -> None:
    print("  " + c("[!]", C.ORANGE) + "  " + c(msg, C.YELLOW))

def nfo(msg: str) -> None:
    print("  " + c("[*]", C.CYAN) + "  " + c(msg, C.DIM + C.WHITE))

def safe_print(msg: str, lock: threading.Lock) -> None:
    with lock:
        print(msg)

def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def now_ts() -> str:
    return datetime.now().strftime("%H:%M:%S")

def status_color(code: Optional[int]) -> str:
    if code is None:          return C.DIM
    if 200 <= code < 300:     return C.GREEN
    if 300 <= code < 400:     return C.CYAN
    if 400 <= code < 500:     return C.YELLOW
    if code >= 500:           return C.RED
    return C.WHITE

INPUT_CLOSED = False

def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    global INPUT_CLOSED
    try:
        val = input(c(f"  [»] {prompt}{suffix}: ", C.YELLOW)).strip()
    except EOFError:
        INPUT_CLOSED = True
        return default
    except KeyboardInterrupt:
        return default
    return val if val else default

def ask_choice(prompt: str, choices: List[str], default: str = "") -> str:
    opts = "/".join(choices)
    while True:
        val = ask(f"{prompt} ({opts})", default).lower()
        if val in choices:
            return val
        err(f"Choose one of: {opts}")

def progress_bar(done: int, total: int, width: int = 30) -> str:
    if total == 0:
        return ""
    filled = int(width * done / total)
    bar    = "█" * filled + "░" * (width - filled)
    pct    = int(100 * done / total)
    return c(f"  [{bar}] {done}/{total} ({pct}%)", C.CYAN)
