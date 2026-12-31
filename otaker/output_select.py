

from __future__ import annotations
from .deps import os
from .constants import FORMAT_ALL, FORMAT_CSV, FORMAT_HTML, FORMAT_JSON
from .ui import C, c
from .ui_helpers import ask, ask_choice, nfo, print_header

# ═══════════════════════════════════════════════════════════════════
#   OUTPUT FORMAT SELECTOR
# ═══════════════════════════════════════════════════════════════════

def ask_output_format() -> str:
    print()
    print_header("Output Format Selection")
    print()
    fmts = [
        (FORMAT_HTML,  "Interactive HTML visual grid report (recommended)"),
        (FORMAT_JSON,  "Raw JSON — machine-readable, pipeline-friendly"),
        (FORMAT_CSV,   "CSV spreadsheet — Excel / LibreOffice compatible"),
        (FORMAT_ALL,   "All formats: HTML + JSON + CSV simultaneously"),
    ]
    for fmt, desc in fmts:
        tag = c(f"  [{fmt.upper():4}]", C.YELLOW)
        print(tag + "  " + c(desc, C.WHITE))
    print()
    choice = ask_choice("Select output format", [FORMAT_HTML, FORMAT_JSON, FORMAT_CSV, FORMAT_ALL], FORMAT_ALL)
    return choice

def ask_output_path(session_default: str) -> str:
    print()
    nfo(f"Default output directory: {c(session_default, C.CYAN)}")
    custom = ask("Custom output path (leave blank for default)", "")
    if custom:
        path = os.path.abspath(os.path.expanduser(custom))
    else:
        path = os.path.abspath(session_default)
    return path
