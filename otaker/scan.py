

from __future__ import annotations
from .deps import Dict, List, Optional, ThreadPoolExecutor, as_completed, os, threading, time, urlparse
from .banner import banner
from .constants import DEFAULT_WORKERS, DEVELOPER, FORMAT_ALL, FORMAT_CSV, FORMAT_HTML, FORMAT_JSON, HTTP_TIMEOUT, PAGE_LOAD_TIMEOUT, VERSION, WEBSITE
from .export import export_csv, export_json
from .report_html import build_html_report
from .stats import ScanStats
from .ui import C, c
from .ui_helpers import clear, err, nfo, now_str, ok, print_header, row, section, status_color, warn
from .worker import process_targets

# ═══════════════════════════════════════════════════════════════════
#   ENTERPRISE SCAN
# ═══════════════════════════════════════════════════════════════════

def enterprise_scan(
    subdomains_file: str,
    workers: int = DEFAULT_WORKERS,
    output_format: str = FORMAT_ALL,
    outdir_override: Optional[str] = None,
) -> None:
    clear()
    banner()

    if not os.path.isfile(subdomains_file):
        err(f"File not found: {subdomains_file}")
        return

    session = f"otaker-{int(time.time())}"
    outdir  = outdir_override or os.path.abspath(session)
    os.makedirs(os.path.join(outdir, "screenshots"), exist_ok=True)

    print_header("Scan Configuration")
    section("Settings")
    row("Input file",     subdomains_file)
    row("Output dir",     outdir,             val_color=C.CYAN)
    row("Output format",  output_format,      val_color=C.MAGENTA)
    row("Workers",        workers,            val_color=C.CYAN)
    row("HTTP timeout",   f"{HTTP_TIMEOUT}s")
    row("Page timeout",   f"{PAGE_LOAD_TIMEOUT}s")
    row("Session ID",     session,            val_color=C.DIM)
    row("Start time",     now_str(),          val_color=C.DIM)

    # ── Build target list ─────────────────────────────────────────
    targets: List[str] = []
    with open(subdomains_file, "r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            sub = line.strip()
            if not sub or sub.startswith("#"):
                continue
            # Remove any leading protocol if user included it
            sub = sub.replace("https://", "").replace("http://", "").rstrip("/")
            for proto in ("https://", "http://"):
                targets.append(proto + sub)

    # Dedup preserving order
    seen: set = set()
    uniq: List[str] = []
    for u in targets:
        if u not in seen:
            seen.add(u)
            uniq.append(u)
    targets = uniq

    section("Targets")
    row("Unique subdomains", len(set(urlparse(t).netloc for t in targets)))
    row("Total URLs",        len(targets), val_color=C.CYAN)

    if not targets:
        err("No targets found in file.")
        return

    print()
    nfo("Starting threaded scan...  " + c("Press Ctrl+C to stop and save partial results.", C.DIM))
    print(c("─" * 66, C.CYAN))
    print()

    # Column header
    print("  " + c("[STATUS]", C.DIM) + "  " +
          c("STATUS".ljust(6), C.DIM) + "  " +
          c("Host".ljust(38), C.DIM) +
          c("  Title", C.DIM))
    print(c("  " + "─" * 62, C.DIM))

    lock       = threading.Lock()
    results:   List[Dict] = []
    stats      = ScanStats(total=len(targets))
    stop_event = threading.Event()

    # Distribute URLs across workers
    chunks: List[List[str]] = [[] for _ in range(max(1, workers))]
    for i, url in enumerate(targets):
        chunks[i % len(chunks)].append(url)

    start = time.time()
    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [
                ex.submit(process_targets, chunk, outdir, results, stats, lock, stop_event)
                for chunk in chunks if chunk
            ]
            for _ in as_completed(futs):
                pass
    except KeyboardInterrupt:
        warn("Scan interrupted by user — saving partial results...")
        stop_event.set()

    elapsed = time.time() - start

    # ── Summary ───────────────────────────────────────────────────
    print()
    print(c("─" * 66, C.CYAN))
    print_header("Scan Complete")

    section("Results")
    row("Captured",  stats.saved,  val_color=C.GREEN)
    row("Failed",    stats.failed, val_color=C.RED if stats.failed else C.DIM)
    row("Total",     len(targets))
    row("Elapsed",   f"{elapsed:.2f}s", val_color=C.YELLOW)

    if stats.by_status:
        section("Status Codes")
        for code, cnt in sorted(stats.by_status.items()):
            row(str(code), cnt, val_color=status_color(code))

    # ── Meta block ────────────────────────────────────────────────
    meta = {
        "developer":    DEVELOPER,
        "website":      WEBSITE,
        "year":         "2026",
        "version":      VERSION,
        "session":      session,
        "input_file":   os.path.abspath(subdomains_file),
        "workers":      str(workers),
        "http_timeout": str(HTTP_TIMEOUT),
        "page_timeout": str(PAGE_LOAD_TIMEOUT),
        "elapsed":      f"{elapsed:.2f}",
        "output_format":output_format,
        "scanned_at":   now_str(),
    }

    # ── Write outputs ─────────────────────────────────────────────
    section("Output Files")

    if output_format in (FORMAT_HTML, FORMAT_ALL):
        rp = build_html_report(outdir, results, meta)
        ok(f"HTML report  →  {rp}")

    if output_format in (FORMAT_JSON, FORMAT_ALL):
        jp = export_json(outdir, results, meta)
        ok(f"JSON export  →  {jp}")

    if output_format in (FORMAT_CSV, FORMAT_ALL):
        cp = export_csv(outdir, results, meta)
        ok(f"CSV export   →  {cp}")

    ok(f"Screenshots  →  {os.path.join(outdir, 'screenshots')}/")
    print()
