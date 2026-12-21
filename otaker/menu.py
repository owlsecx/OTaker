

from __future__ import annotations
from .deps import sys
from .banner import banner
from .help import show_help
from .modules import module_developer, module_scan
from .ui import C, c
from . import ui_helpers
from .ui_helpers import ask, clear, err, now_str, pause

# ═══════════════════════════════════════════════════════════════════
#   MAIN MENU
# ═══════════════════════════════════════════════════════════════════

def main_menu() -> None:
    while True:
        clear()
        banner()

        print("  " + c(now_str(), C.DIM + C.WHITE))
        print()

        items = [
            ("1", "Enterprise Scan  ", "Full pipeline: probe + screenshot + ASN + Wayback + report",  C.GREEN),
            ("2", "Developer Info   ", "Tool details, all features, use cases, requirements",          C.CYAN),
        ]
        for num, name, desc, clr in items:
            print("  " + c(f"[{num}]", clr) + "  " +
                  c(name, C.BOLD + C.WHITE) + " " +
                  c("─ " + desc, C.DIM))

        print()
        print(c("  [H]", C.YELLOW) + c("  Help              ", C.WHITE) +
              c("─ Full usage guide, formats, pipeline, requirements", C.DIM))
        print(c("  [0]", C.RED)    + c("  Exit", C.WHITE) +
              c(" " * 14, C.WHITE) + c("─ Goodbye", C.DIM))
        print()
        print(c("─" * 66, C.CYAN))

        choice = ask("Select option").upper()
        if ui_helpers.INPUT_CLOSED:
            print(c("\n  [✔] Goodbye — owlsec.org  🦉\n", C.GREEN))
            return

        if choice == "0":
            print(c("\n  [✔] Goodbye — owlsec.org  🦉\n", C.GREEN))
            sys.exit(0)
        elif choice == "H":
            clear()
            banner()
            show_help()
            pause()
            if ui_helpers.INPUT_CLOSED:
                return
        elif choice == "1":
            module_scan()
            pause()
            if ui_helpers.INPUT_CLOSED:
                return
        elif choice == "2":
            module_developer()
            pause()
            if ui_helpers.INPUT_CLOSED:
                return
        else:
            err("Invalid option. Type H for help.")
            pause()
            if ui_helpers.INPUT_CLOSED:
                return
