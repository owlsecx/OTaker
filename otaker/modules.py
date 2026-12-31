

from __future__ import annotations
from .deps import os, time
from .banner import banner
from .constants import APP_NAME, DEFAULT_WORKERS, DEVELOPER, MAX_WORKERS_HARD, VERSION, VISUAL_THRESHOLD, WEBSITE
from .compare import run_comparison
from .output_select import ask_output_format, ask_output_path
from .scan import enterprise_scan
from .ui import C, c
from .ui_helpers import ask, clear, err, nfo, print_header, row, section, warn

# ═══════════════════════════════════════════════════════════════════
#   MENU MODULES
# ═══════════════════════════════════════════════════════════════════

def module_scan() -> None:
    clear()
    banner()
    print_header("Enterprise Scan Setup")
    warn("For authorized security testing and reconnaissance only.")
    print()

    # Input file
    path = os.path.expanduser(ask("Subdomain file path"))
    if not path:
        err("No path entered.")
        return
    if not os.path.isfile(path):
        err(f"File not found: {path}")
        return

    # Workers
    w_raw = ask(f"Workers (1–{MAX_WORKERS_HARD}, 3–6 recommended)", str(DEFAULT_WORKERS))
    try:
        workers = max(1, min(MAX_WORKERS_HARD, int(w_raw)))
    except ValueError:
        workers = DEFAULT_WORKERS

    # Output format (interactive selection)
    output_format = ask_output_format()

    # Output path
    session_default = f"otaker-{int(time.time())}"
    outdir = ask_output_path(session_default)

    print()
    section("Confirmation")
    row("File",    path)
    row("Workers", workers, val_color=C.CYAN)
    row("Format",  output_format, val_color=C.MAGENTA)
    row("Output",  outdir, val_color=C.CYAN)
    print()

    confirm = ask("Start scan? [Y/n]", "y").lower()
    if confirm not in ("y", "yes", ""):
        warn("Scan cancelled.")
        return

    enterprise_scan(path, workers=workers, output_format=output_format, outdir_override=outdir)


def module_compare() -> None:
    clear()
    banner()
    print_header("Compare Two Scans")
    nfo("Enter the folders of two scans that were saved with the format json or all.")
    old, new = (os.path.expanduser(ask(f"{name} scan folder")) for name in ("Older", "Newer"))
    outdir = ask("Folder for the report (leave blank for default)")
    try:
        run_comparison(old, new, outdir or None, VISUAL_THRESHOLD)
    except (ValueError, OSError) as e:
        err(str(e))

def module_developer() -> None:
    clear()
    banner()
    print_header("Developer Information")

    section("Tool Details")
    row("Tool",      f"{APP_NAME} — Subdomain Asset Visualizer")
    row("Version",   VERSION,    val_color=C.MAGENTA)
    row("Developer", DEVELOPER,  val_color=C.CYAN)
    row("Website",   WEBSITE,    val_color=C.CYAN)
    row("Year",      "2026")
    row("Category",  "ORecon / Visual Intelligence")

    section("Enterprise Features")
    features = [
        "Multi-threaded architecture — isolated browser per worker",
        "Full-page headless Chromium screenshots",
        "Metadata overlay bar on PNG outputs (Pillow)",
        "IPv4 + IPv6 DNS resolution",
        "ASN lookup + country via RIPEstat",
        "Wayback Machine history — first/last seen dates",
        "Technology fingerprinting — headers + HTML analysis",
        "CMS detection — WordPress, Drupal, Joomla, Laravel, etc.",
        "WAF detection — Cloudflare, Imperva, Akamai, F5, etc.",
        "HTTP security flags — HSTS, CSP, Cookie detection",
        "Redirect chain tracking",
        "Interactive HTML visual report — filter + sort",
        "JSON export for pipeline integration",
        "CSV export for spreadsheet analysis",
        "Comparison of two scans — also of what the pages look like",
        "User-selectable output format (html/json/csv/all)",
        "User-selectable output path",
        "Partial save on Ctrl+C interrupt",
        "Color-coded terminal output with status icons",
    ]
    for feat in features:
        nfo(feat)

    section("Use Cases")
    use_cases = [
        "Bug Bounty — asset surface enumeration",
        "Red Team — attack surface mapping",
        "OSINT — visual intelligence gathering",
        "Subdomain takeover pre-screening",
        "Tech stack auditing at scale",
        "Historical exposure analysis via Wayback",
    ]
    for uc in use_cases:
        print("  " + c("│", C.YELLOW) + "  " + c("◆  " + uc, C.WHITE))

    section("System Requirements")
    reqs = [
        ("Python",      "3.8+"),
        ("Browser",     "Chromium or Google Chrome"),
        ("pip packages","requests pillow"),
    ]
    for k, v in reqs:
        row(k, v)
