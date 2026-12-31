from __future__ import annotations

from .deps import Path, argparse, atexit, os, signal, sys, tempfile, threading, time
from .compare import difference, load_scan, run_comparison
from .constants import DEFAULT_WORKERS, FORMAT_ALL, FORMAT_CSV, FORMAT_HTML, FORMAT_JSON, MAX_WORKERS_HARD, VERSION, VISUAL_THRESHOLD
from .menu import main_menu
from .scan import enterprise_scan
from .ui import C, c
from .ui_helpers import err
from .utils import detect_tech, overlay_image, url_key

# ══════════════════════════════════════════════════════════════════
#   COMMAND LINE
# ══════════════════════════════════════════════════════════════════

FORMATS = (FORMAT_HTML, FORMAT_JSON, FORMAT_CSV, FORMAT_ALL)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="OTaker", description=f"Otaker {VERSION} — Subdomain Asset Visualizer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""examples:
  OTaker subs.txt
  OTaker subs.txt 6 html ./results
  OTaker subs.txt -o friday --baseline monday
  OTaker --compare monday friday -o changes

Without arguments the menu opens. Scan only hosts you are allowed to test.
Exit status: 0 = done, 1 = error, 2 = wrong use, 3 = a comparison found changes.""")
    p.add_argument("file", nargs="?", help="text file with one host per line")
    p.add_argument("workers", nargs="?", type=int, help=f"browsers at the same time, 1-{MAX_WORKERS_HARD} ({DEFAULT_WORKERS})")
    p.add_argument("format", nargs="?", choices=FORMATS, help="report format (all)")
    p.add_argument("outdir", nargs="?", help="folder for the results")
    p.add_argument("-w", "--workers", dest="workers_option", type=int, metavar="N", help="the same as an option")
    p.add_argument("-f", "--format", dest="format_option", choices=FORMATS, help="the same as an option")
    p.add_argument("-o", "--output", metavar="DIR", help="the same as an option")
    p.add_argument("--no-screenshots", action="store_true", help="only headers, addresses, network and history")
    p.add_argument("--browser", default="", metavar="PATH", help="Chromium or Chrome to use")
    p.add_argument("--baseline", metavar="DIR", help="scan, then compare with this earlier scan")
    p.add_argument("--compare", nargs=2, metavar=("OLD", "NEW"), help="compare the folders of two scans")
    p.add_argument("--threshold", type=float, default=VISUAL_THRESHOLD, metavar="PERCENT",
                   help=f"how much of a page must look different ({VISUAL_THRESHOLD:g})")
    p.add_argument("--self-test", action="store_true", help="check the tool offline")
    p.add_argument("--version", action="version", version=f"OTaker {VERSION}")
    return p


def main() -> int:
    if len(sys.argv) < 2:
        main_menu()
        return 0
    parser = build_parser()
    args = parser.parse_args()
    if not 0 <= args.threshold <= 100:
        parser.error("--threshold is a percentage")
    if args.self_test:
        return run_self_test()
    outdir = args.output or args.outdir
    try:
        if args.compare:
            return run_comparison(*args.compare, outdir, args.threshold)
        if not args.file:
            parser.error("give a file with hosts, or --compare")
        workers = args.workers_option or args.workers or DEFAULT_WORKERS
        fmt     = args.format_option or args.format or FORMAT_ALL
        if not 1 <= workers <= MAX_WORKERS_HARD:
            parser.error(f"workers: 1 to {MAX_WORKERS_HARD}")
        if args.baseline:
            load_scan(args.baseline)            # know it before the long scan
            if fmt not in (FORMAT_JSON, FORMAT_ALL):
                parser.error("--baseline needs the format json or all")
        outdir = os.path.abspath(os.path.expanduser(outdir or f"otaker-{int(time.time())}"))
        status = enterprise_scan(args.file, workers=workers, output_format=fmt, outdir_override=outdir,
                                 browser=args.browser, screenshots=not args.no_screenshots)
        if status or not args.baseline:
            return status
        return run_comparison(args.baseline, outdir, os.path.join(outdir, "compare"), args.threshold)
    except (ValueError, OSError) as e:
        err(str(e))
        return 1


# ══════════════════════════════════════════════════════════════════
#   SELF-TEST
# ══════════════════════════════════════════════════════════════════

def run_self_test() -> int:
    """Everything that works without a network and a browser."""
    print("OTaker Self-Test (offline)")
    failed = 0

    def check(name, cond):
        nonlocal failed
        print(("  [ OK ] " if cond else "  [FAIL] ") + name)
        failed += not cond

    check("names of picture files", url_key("https://a.example.com/x") != url_key("http://a.example.com/x")
          and url_key("https://a.example.com/x").startswith("a.example.com__"))
    check("software by its traces", detect_tech({"Server": "nginx"}, '<link href="/wp-content/x.css">')
          == ["Server:nginx", "CMS:WordPress"])
    check("no software by its bare name", detect_tech({}, "<p>We compared Django and Drupal</p>") == [])
    try:
        from PIL import Image
        with tempfile.TemporaryDirectory(prefix="otaker-") as folder:
            path = Path(folder) / "x.png"
            Image.new("RGB", (800, 600), (255, 255, 255)).save(path)
            bar = overlay_image(str(path), ["Otaker", "URL: x"])
            with Image.open(path) as img:
                check("information bar on a picture", bar > 0 and img.size == (800, 600 + bar))
        white, half = Image.new("RGB", (800, 800), (255, 255, 255)), Image.new("RGB", (800, 800), (255, 255, 255))
        half.paste((0, 0, 0), (0, 0, 800, 400))
        check("comparison of pictures", difference(white, white)[0] == 0 and difference(white, half)[0] == 50)
    except ImportError:
        check("Pillow is installed", False)
    print("ALL PASS" if not failed else f"{failed} FAILED")
    return 1 if failed else 0


# ══════════════════════════════════════════════════════════════════
#   ENTRY POINT
# ══════════════════════════════════════════════════════════════════

def single_interrupt() -> None:
    """Make one Ctrl+C count once.

    A packaged program receives it twice, and the second one would break off
    the clean-up that the first one started."""
    armed = True

    def rearm():
        nonlocal armed
        armed = True

    def handler(signum, frame):
        nonlocal armed
        if not armed:           # the second one arrives while the first is raised
            return
        armed = False
        timer = threading.Timer(0.7, rearm)
        timer.daemon = True
        timer.start()
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, handler)
    atexit.register(signal.signal, signal.SIGINT, signal.SIG_IGN)


def main_guard():
    single_interrupt()
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(c("\n\n  [✔] Terminated — owlsec.org  🦉\n", C.YELLOW))
        sys.exit(130)
