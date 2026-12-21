

from __future__ import annotations
from .deps import Dict, List, os, threading, time, urlparse
from .constants import SCREEN_WAIT, VERSION
from .driver import get_driver
from .stats import ScanStats
from .ui import C, c
from .ui_helpers import now_str, safe_print, status_color
from .utils import asn_lookup, fullpage_prepare, http_probe, overlay_image, resolve_ip, url_key, wayback_check

# ═══════════════════════════════════════════════════════════════════
#   WORKER FUNCTION
# ═══════════════════════════════════════════════════════════════════

def process_targets(
    urls: List[str],
    outdir: str,
    results_list: List[Dict],
    stats: ScanStats,
    lock: threading.Lock,
    stop_event: threading.Event,
) -> None:
    driver = None
    try:
        driver = get_driver()
        for url in urls:
            if stop_event.is_set():
                break

            p    = urlparse(url)
            host = p.netloc.split("@")[-1].split(":")[0].strip()

            probe = http_probe(url)

            if not probe.get("ok") or probe.get("status") is None:
                stats.record_fail()
                safe_print(
                    "  " + c("[✘]", C.RED) + "  " +
                    c("DEAD".ljust(6), C.RED) + "  " +
                    c(host, C.DIM),
                    lock,
                )
                continue

            status  = probe.get("status")
            # Skip 5xx by default but still record them
            if isinstance(status, int) and status >= 500:
                stats.record_fail()
                safe_print(
                    "  " + c("[!]", C.ORANGE) + "  " +
                    c(str(status).ljust(6), C.RED) + "  " +
                    c(host, C.DIM),
                    lock,
                )
                continue

            sclr     = status_color(status)
            ipv4, ipv6 = resolve_ip(host)
            asn      = asn_lookup(ipv4) if ipv4 else None
            wayback  = wayback_check(host)

            shot_dir  = os.path.join(outdir, "screenshots")
            shot_path = os.path.join(shot_dir, f"{url_key(url)}.png")

            title = ""
            screenshot_ok = False
            try:
                driver.get(url)
                time.sleep(SCREEN_WAIT)
                title = (driver.title or "").strip()
                fullpage_prepare(driver)
                driver.save_screenshot(shot_path)
                screenshot_ok = True
            except Exception as e:
                safe_print(
                    "  " + c("[!]", C.ORANGE) + "  " +
                    c(str(status or "?").ljust(6), sclr) + "  " +
                    c(host.ljust(38), C.YELLOW) +
                    c(f"  screenshot failed: {str(e)[:40]}", C.DIM),
                    lock,
                )

            # Build overlay even if no screenshot (skip quietly)
            if screenshot_ok:
                asn_str = (
                    f"AS{asn.get('asn')} {asn.get('name') or ''} [{asn.get('country','')}]"
                    if asn and asn.get("asn") else "ASN: N/A"
                )
                wb_str = ""
                if wayback:
                    wb_str = f"Wayback: {wayback.get('first_seen','')} → {wayback.get('last_seen','')}"

                srv  = probe.get("server") or ""
                ct   = (probe.get("content_type") or "").split(";")[0].strip()
                techs_str = " | ".join((probe.get("techs") or [])[:4])

                overlay_lines = [
                    f"🦉 Otaker {VERSION}  |  owlsec.org  |  {now_str()}",
                    f"URL: {probe.get('final_url') or url}",
                    f"Status: {status}  |  Title: {title[:60]}",
                    f"IP: {ipv4 or 'N/A'}  |  {asn_str}",
                ]
                if srv:
                    overlay_lines.append(f"Server: {srv}  |  Content-Type: {ct}")
                if techs_str:
                    overlay_lines.append(f"Tech: {techs_str}")
                if wb_str:
                    overlay_lines.append(wb_str)
                flags = []
                if probe.get("hsts"):   flags.append("HSTS")
                if probe.get("csp"):    flags.append("CSP")
                if probe.get("set_cookie"): flags.append("Cookie")
                if flags:
                    overlay_lines.append("Flags: " + " · ".join(flags))

                overlay_image(shot_path, overlay_lines)

            item = {
                "input_url":      url,
                "final_url":      probe.get("final_url") or url,
                "status":         status,
                "title":          title,
                "server":         probe.get("server"),
                "x_powered_by":   probe.get("x_powered_by"),
                "content_type":   probe.get("content_type"),
                "content_length": probe.get("content_length"),
                "host":           host,
                "ipv4":           ipv4,
                "ipv6":           ipv6,
                "asn":            asn,
                "wayback":        wayback,
                "techs":          probe.get("techs"),
                "hsts":           probe.get("hsts"),
                "csp":            probe.get("csp"),
                "has_cookie":     probe.get("set_cookie"),
                "redirect_chain": probe.get("redirect_chain"),
                "screenshot":     os.path.relpath(shot_path, outdir) if screenshot_ok else None,
                "screenshot_ok":  screenshot_ok,
                "time":           now_str(),
            }

            with lock:
                results_list.append(item)

            safe_print(
                "  " + c("[✔]", C.GREEN) + "  " +
                c(str(status).ljust(6), sclr) + "  " +
                c(host.ljust(38), C.CYAN) +
                c(f"  {title[:28]}", C.DIM),
                lock,
            )
            stats.record_save(status)

    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass
