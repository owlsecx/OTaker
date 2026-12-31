

from __future__ import annotations
from .constants import DEVELOPER, VERSION, WEBSITE
from .ui import C, c

# ═══════════════════════════════════════════════════════════════════
#   BANNER
# ═══════════════════════════════════════════════════════════════════

def banner() -> None:
    art = r"""
  ██████╗ ████████╗ █████╗ ██╗  ██╗███████╗██████╗
 ██╔═══██╗╚══██╔══╝██╔══██╗██║ ██╔╝██╔════╝██╔══██╗
 ██║   ██║   ██║   ███████║█████╔╝ █████╗  ██████╔╝
 ██║   ██║   ██║   ██╔══██║██╔═██╗ ██╔══╝  ██╔══██╗
 ╚██████╔╝   ██║   ██║  ██║██║  ██╗███████╗██║  ██║
  ╚═════╝    ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝"""
    print(c(art, C.CYAN))
    print()
    print(c(f"  {'Subdomain Asset Visualizer':^58}", C.BOLD + C.MAGENTA))
    print(c(f"  {'Threading · Screenshots · ASN · Wayback · HTML/JSON/CSV':^58}", C.WHITE))
    print()
    devline = (
        c("  Developer : ", C.DIM + C.WHITE) + c(DEVELOPER, C.CYAN) +
        c("   |   Website : ", C.DIM + C.WHITE) + c(WEBSITE, C.CYAN) +
        c("   |   Version : ", C.DIM + C.WHITE) + c(VERSION, C.MAGENTA)
    )
    print(devline)
    print(c("─" * 66, C.CYAN))
    print()
