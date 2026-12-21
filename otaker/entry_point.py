

from __future__ import annotations
from .deps import Path, argparse, hashlib, ipaddress, os, signal, sys, urlparse
from .constants import DEFAULT_WORKERS, FORMAT_ALL, FORMAT_CSV, FORMAT_HTML, FORMAT_JSON, MAX_WORKERS_HARD
from .menu import main_menu
from .scan import enterprise_scan
from .ui import C, c

# ═══════════════════════════════════════════════════════════════════
#   ENTRY POINT
# ═══════════════════════════════════════════════════════════════════

def main() -> None:
    _ap = argparse.ArgumentParser(prog='OTaker')
    _ap.add_argument('--self-test', action='store_true')
    _args, _unknown = _ap.parse_known_args()
    if _args.self_test:
        raise SystemExit(run_self_test())

    if len(sys.argv) > 1:
        # CLI non-interactive mode
        # Usage: OTaker.py <file> [workers] [format] [outdir]
        subfile = sys.argv[1]
        workers = DEFAULT_WORKERS
        fmt     = FORMAT_ALL
        outdir  = None

        if len(sys.argv) > 2:
            try:
                workers = max(1, min(MAX_WORKERS_HARD, int(sys.argv[2])))
            except ValueError:
                pass
        if len(sys.argv) > 3:
            arg3 = sys.argv[3].lower()
            if arg3 in (FORMAT_HTML, FORMAT_JSON, FORMAT_CSV, FORMAT_ALL):
                fmt = arg3
        if len(sys.argv) > 4:
            outdir = os.path.abspath(sys.argv[4])

        enterprise_scan(subfile, workers=workers, output_format=fmt, outdir_override=outdir)
    else:
        main_menu()

# === OWL TRACK-D SELF-TEST HOOK ===
def run_self_test() -> int:
    print("OTaker Self-Test (offline)")
    passed = failed = 0
    def check(name, cond):
        nonlocal passed, failed
        print(("  [ OK ] " if cond else "  [FAIL] ") + name)
        if cond: passed += 1
        else: failed += 1
    try:
        check("ipaddress private", ipaddress.ip_address("192.168.1.1").is_private)
        check("urlparse works", urlparse("https://example.com/a").netloc == "example.com")
        check("hashlib sha256", len(hashlib.sha256(b"owl").hexdigest()) == 64)
        check("Path home", Path.home().exists())
    except Exception as e:
        print("  [FAIL]", e); failed += 1
    print(("ALL PASS" if failed==0 else "FAILED") + ": %d ok, %d fail" % (passed, failed))
    return 0 if failed == 0 else 1


def main_guard():
    signal.signal(
        signal.SIGINT,
        lambda s, f: (
            print(c("\n\n  [!] Interrupted — owlsec.org  🦉\n", C.ORANGE)),
            sys.exit(0),
        )
    )
    try:
        main()
    except KeyboardInterrupt:
        print(c("\n\n  [✔] Terminated — owlsec.org  🦉\n", C.YELLOW))
    except Exception as e:
        print(c(f"\n  [✘] Fatal error: {e}", C.RED))
        import traceback
        traceback.print_exc()
        sys.exit(1)
