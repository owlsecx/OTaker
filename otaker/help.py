

from __future__ import annotations
from .deps import Path, sys, textwrap
from .constants import VERSION
from .ui import C, c

# ═══════════════════════════════════════════════════════════════════
#   HELP  (immersive, box-drawn)
# ═══════════════════════════════════════════════════════════════════

def show_help() -> None:
    W = 70

    def top_bar(title: str) -> None:
        inner = f"  {title}  "
        left  = (W - len(inner)) // 2
        right = W - len(inner) - left
        print(c("╔" + "═" * W + "╗", C.CYAN))
        print(c("║", C.CYAN) +
              c(" " * left + inner + " " * right, C.BOLD + C.WHITE) +
              c("║", C.CYAN))
        print(c("╠" + "═" * W + "╣", C.CYAN))

    def bot_bar() -> None:
        print(c("╚" + "═" * W + "╝", C.CYAN))

    def blank() -> None:
        print(c("║", C.CYAN) + " " * W + c("║", C.CYAN))

    def section_hdr(title: str) -> None:
        inner = f"  ◈  {title}  ◈"
        pad   = W - len(inner) - 1
        print(c("╠", C.CYAN) + c("─" * W, C.YELLOW) + c("╣", C.CYAN))
        print(c("║", C.CYAN) +
              c(f"  ◈  {title}  ◈", C.BOLD + C.YELLOW) +
              " " * max(pad, 0) +
              c("║", C.CYAN))
        print(c("╠", C.CYAN) + c("─" * W, C.YELLOW) + c("╣", C.CYAN))

    def line(text: str, clr=C.WHITE, indent: int = 4) -> None:
        prefix  = " " * indent
        wrapped = textwrap.wrap(text, width=W - indent - 1)
        if not wrapped:
            blank()
            return
        for ln in wrapped:
            raw = prefix + ln
            pad = W - len(raw)
            print(c("║", C.CYAN) +
                  c(raw, clr) +
                  " " * max(pad, 0) +
                  c("║", C.CYAN))

    def kv(key: str, val: str, kclr=C.CYAN, vclr=C.WHITE) -> None:
        raw = f"    {key:<20} {val}"
        pad = W - len(raw)
        if pad < 0:
            raw = raw[:W]
            pad = 0
        print(c("║", C.CYAN) +
              c(f"    {key:<20} ", kclr) +
              c(val, vclr) +
              " " * max(pad, 0) +
              c("║", C.CYAN))

    print()
    top_bar(f"🦉  Otaker {VERSION}  —  Help & Usage")
    blank()

    # ── DESCRIPTION ──────────────────────────────────────────────
    section_hdr("DESCRIPTION")
    blank()
    line("Otaker is a professional subdomain asset visualizer designed for")
    line("security recon, bug bounty, and red-team surface mapping.")
    line("It probes HTTP/HTTPS, captures full-page screenshots with metadata")
    line("overlays, resolves IPs, queries ASN data, checks Wayback Machine")
    line("history, fingerprints tech stacks, detects CMS, and generates")
    line("rich output reports in HTML, JSON, and CSV formats.")
    blank()

    # ── INPUT FORMAT ─────────────────────────────────────────────
    section_hdr("INPUT FORMAT")
    blank()
    line("One subdomain per line in a .txt file:")
    line("  admin.example.com", C.DIM)
    line("  api.example.com", C.DIM)
    line("  dev.example.com", C.DIM)
    line("Lines starting with # are treated as comments and skipped.")
    line("Otaker auto-probes both http:// and https:// for each entry.")
    blank()

    # ── SCAN PIPELINE ─────────────────────────────────────────────
    section_hdr("SCAN PIPELINE")
    blank()
    steps = [
        ("1. HTTP Probe",       "Status, Server, Content-Type, X-Powered-By, cookies"),
        ("2. HTTPS Redirect",   "Detects forced HTTPS and redirect chains"),
        ("3. DNS Resolution",   "IPv4/IPv6 via socket"),
        ("4. ASN / GeoIP",      "BGPView API — AS number, org, country"),
        ("5. Tech Detection",   "Fingerprint via response headers & HTML"),
        ("6. CMS Detection",    "WordPress / Drupal / Joomla / Laravel etc."),
        ("7. Wayback Check",    "CDX API — first/last snapshot dates"),
        ("8. Screenshot",       "Full-page headless Chromium PNG"),
        ("9. Overlay",          "Metadata bar rendered onto PNG (Pillow)"),
        ("10. Report",          "HTML visual grid · JSON raw · CSV spreadsheet"),
    ]
    for k, v in steps:
        kv(k, v, C.CYAN, C.WHITE)
    blank()

    # ── OUTPUT FORMATS ────────────────────────────────────────────
    section_hdr("OUTPUT FORMATS")
    blank()
    line("You choose the output format during scan configuration:")
    blank()
    fmts = [
        ("html",  "Interactive visual grid report with screenshots"),
        ("json",  "Machine-readable raw JSON for pipeline use"),
        ("csv",   "Spreadsheet-compatible — Excel / LibreOffice"),
        ("all",   "Generates HTML + JSON + CSV simultaneously"),
    ]
    for f, d in fmts:
        kv(f"[{f}]", d, C.YELLOW, C.WHITE)
    blank()
    line("Output folder structure:")
    line("  otaker-<timestamp>/", C.DIM)
    line("    screenshots/     PNG files with metadata overlay", C.DIM)
    line("    report.html      Interactive HTML visual report", C.DIM)
    line("    results.json     Raw JSON for pipeline integration", C.DIM)
    line("    results.csv      CSV spreadsheet export", C.DIM)
    blank()

    # ── CONFIGURATION ─────────────────────────────────────────────
    section_hdr("SCAN CONFIGURATION")
    blank()
    opts = [
        ("Workers",        "1–16 threads (3–6 recommended per CPU core)"),
        ("HTTP Timeout",   "Seconds before aborting HTTP probe"),
        ("Page Timeout",   "Seconds to wait for browser page load"),
        ("Output Format",  "html / json / csv / all"),
        ("Output Path",    "Custom directory or press Enter for default"),
        ("Probe Mode",     "https-first / http-first / both (default: both)"),
    ]
    for k, v in opts:
        kv(k, v, C.CYAN, C.WHITE)
    blank()

    # ── REQUIREMENTS ─────────────────────────────────────────────
    section_hdr("REQUIREMENTS")
    blank()
    line("System packages:")
    line("  sudo apt install chromium chromium-driver python3-pip -y", C.DIM)
    blank()
    line("Python packages:")
    line("  pip install requests pillow selenium", C.DIM)
    blank()
    line("Optional (improves tech detection):")
    line("  pip install builtwith", C.DIM)
    blank()

    # ── CLI MODE ─────────────────────────────────────────────────
    _bin = Path(sys.argv[0]).stem if getattr(sys, "frozen", False) else f"python3 {Path(sys.argv[0]).name}"
    section_hdr("CLI / NON-INTERACTIVE MODE")
    blank()
    line("Usage:")
    line(f"  {_bin} <subdomains.txt> [workers] [format] [outdir]", C.DIM)
    blank()
    line("Examples:")
    line(f"  {_bin} subs.txt", C.DIM)
    line(f"  {_bin} subs.txt 6 html /opt/recon/results", C.DIM)
    line(f"  {_bin} subs.txt 4 all", C.DIM)
    blank()

    # ── TIPS ─────────────────────────────────────────────────────
    section_hdr("TIPS & BEST PRACTICES")
    blank()
    tips = [
        "Use 3–6 workers for balanced performance vs resource usage.",
        "Press Ctrl+C at any time — partial results are saved.",
        "Choose 'all' format to get HTML + JSON + CSV in one run.",
        "Use a custom output path on a large drive for bulk scans.",
        "Combine with subfinder/amass for full subdomain enumeration.",
        "Wayback data helps identify forgotten or resurrected assets.",
        "CMS detection aids in targeting known CVE patterns.",
    ]
    for tip in tips:
        line(f"  •  {tip}", C.DIM + C.WHITE)
    blank()

    bot_bar()
    print()
