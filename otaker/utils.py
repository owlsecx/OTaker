

from __future__ import annotations
from .deps import Any, Dict, List, Optional, Tuple, datetime, hashlib, ipaddress, requests, socket, time, urlparse
from .constants import HTTP_TIMEOUT, MAX_PAGE_HEIGHT, MAX_PAGE_WIDTH, SCROLL_WAIT, UA

# ═══════════════════════════════════════════════════════════════════
#   UTILITY FUNCTIONS
# ═══════════════════════════════════════════════════════════════════

def clean_slug(text: str, max_len: int = 80) -> str:
    keep = []
    for ch in text:
        keep.append(ch if (ch.isalnum() or ch in (".", "-", "_")) else "_")
    out = "".join(keep)
    while "__" in out:
        out = out.replace("__", "_")
    return out[:max_len].strip("_")

def url_key(url: str) -> str:
    h = hashlib.sha1(url.encode("utf-8", errors="ignore")).hexdigest()[:10]
    p = urlparse(url)
    return f"{clean_slug(p.netloc)}__{h}"

def resolve_ip(host: str) -> Tuple[Optional[str], Optional[str]]:
    """Returns (ipv4, ipv6)."""
    ipv4, ipv6 = None, None
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            addr = info[4][0]
            try:
                obj = ipaddress.ip_address(addr)
                if obj.version == 4 and not ipv4:
                    ipv4 = addr
                elif obj.version == 6 and not ipv6:
                    ipv6 = addr
            except Exception:
                pass
    except Exception:
        pass
    return ipv4, ipv6

def asn_lookup(ip: str) -> Optional[Dict[str, Any]]:
    try:
        r = requests.get(
            f"https://api.bgpview.io/ip/{ip}",
            timeout=HTTP_TIMEOUT, verify=False,
            headers={"User-Agent": UA},
        )
        if r.status_code != 200:
            return None
        data = r.json()
        pfx  = data.get("data", {}).get("prefixes", [])
        if not pfx:
            return None
        first   = pfx[0]
        asn_obj = first.get("asn", {})
        country = data.get("data", {}).get("rir_allocation", {}).get("country_code", "")
        return {
            "asn":     asn_obj.get("asn"),
            "name":    asn_obj.get("name"),
            "desc":    asn_obj.get("description"),
            "country": country,
        }
    except Exception:
        return None

def wayback_check(host: str) -> Optional[Dict[str, str]]:
    """Query Wayback CDX API for first and last snapshot."""
    try:
        url = (
            f"https://web.archive.org/cdx/search/cdx"
            f"?url={host}&output=json&fl=timestamp,statuscode"
            f"&limit=1&fastLatest=true"
        )
        r = requests.get(url, timeout=8, verify=False, headers={"User-Agent": UA})
        if r.status_code != 200:
            return None
        data = r.json()
        if not data or len(data) < 2:
            return None
        first = data[1]

        url_last = (
            f"https://web.archive.org/cdx/search/cdx"
            f"?url={host}&output=json&fl=timestamp,statuscode"
            f"&limit=1&from=20000101&to=99991231"
        )
        rl = requests.get(url_last, timeout=8, verify=False, headers={"User-Agent": UA})
        last_ts = ""
        if rl.status_code == 200:
            dl = rl.json()
            if dl and len(dl) >= 2:
                last_ts = dl[-1][0] if isinstance(dl[-1], list) else ""

        def fmt_ts(ts: str) -> str:
            try:
                return datetime.strptime(ts[:8], "%Y%m%d").strftime("%Y-%m-%d")
            except Exception:
                return ts

        return {
            "first_seen": fmt_ts(first[0]) if first else "",
            "last_seen":  fmt_ts(last_ts)  if last_ts else "",
        }
    except Exception:
        return None

def detect_tech(headers: Dict, html_body: str) -> List[str]:
    """Basic technology fingerprinting from headers and HTML."""
    techs: List[str] = []
    h = {k.lower(): v for k, v in headers.items()}
    body = html_body.lower() if html_body else ""

    server = h.get("server", "")
    if server:
        techs.append(f"Server:{server}")

    xpow = h.get("x-powered-by", "")
    if xpow:
        techs.append(f"X-Powered-By:{xpow}")

    if "cf-ray" in h:
        techs.append("Cloudflare")
    if "x-amz-request-id" in h or "aws" in server.lower():
        techs.append("AWS")
    if "x-azure-" in " ".join(h.keys()):
        techs.append("Azure")
    if "x-goog-" in " ".join(h.keys()):
        techs.append("GCP")

    # CMS detection
    cms_sigs = {
        "WordPress":  ["/wp-content/", "/wp-includes/", "wp-json"],
        "Drupal":     ["drupal", "/sites/default/files/", "drupal.js"],
        "Joomla":     ["/components/com_", "joomla", "/media/jui/"],
        "Laravel":    ["laravel_session", "laravel"],
        "Django":     ["csrfmiddlewaretoken", "django"],
        "Rails":      ["x-powered-by: phusion passenger", "_rails_"],
        "Magento":    ["magento", "mage-cache"],
        "Shopify":    ["shopify", "cdn.shopify.com"],
        "Ghost":      ["ghost-access", "ghost.io"],
        "Wix":        ["wix.com", "_wix_browser_sess"],
        "Squarespace":["squarespace.com", "static.squarespace"],
    }
    for cms, sigs in cms_sigs.items():
        if any(s in body for s in sigs):
            techs.append(f"CMS:{cms}")

    # WAF detection
    waf_sigs = {
        "Sucuri":       "x-sucuri-id",
        "Incapsula":    "x-iinfo",
        "F5 BigIP":     "bigipserver",
        "Akamai":       "x-akamai-transformed",
        "ModSecurity":  "mod_security",
        "Imperva":      "x-cdn: imperva",
    }
    for waf, sig in waf_sigs.items():
        if sig in " ".join(h.keys()).lower() or sig in body:
            techs.append(f"WAF:{waf}")

    return list(dict.fromkeys(techs))  # dedup preserving order

def http_probe(url: str) -> Dict[str, Any]:
    try:
        r = requests.get(
            url,
            headers={"User-Agent": UA},
            timeout=HTTP_TIMEOUT,
            allow_redirects=True,
            verify=False,
            stream=False,
        )
        body = ""
        try:
            ct = r.headers.get("Content-Type", "")
            if "text" in ct or "html" in ct:
                body = r.text[:8000]
        except Exception:
            pass

        techs = detect_tech(dict(r.headers), body)

        return {
            "ok":           True,
            "status":       r.status_code,
            "final_url":    r.url,
            "server":       r.headers.get("Server"),
            "content_type": r.headers.get("Content-Type"),
            "x_powered_by": r.headers.get("X-Powered-By"),
            "content_length": r.headers.get("Content-Length"),
            "set_cookie":   bool(r.headers.get("Set-Cookie")),
            "hsts":         bool(r.headers.get("Strict-Transport-Security")),
            "csp":          bool(r.headers.get("Content-Security-Policy")),
            "redirect_chain": [resp.url for resp in r.history],
            "techs":        techs,
            "body_snippet": body[:300],
        }
    except requests.exceptions.SSLError:
        return {"ok": False, "status": None, "ssl_error": True,
                "final_url": None, "server": None, "content_type": None,
                "x_powered_by": None, "content_length": None,
                "set_cookie": False, "hsts": False, "csp": False,
                "redirect_chain": [], "techs": [], "body_snippet": ""}
    except Exception:
        return {"ok": False, "status": None, "ssl_error": False,
                "final_url": None, "server": None, "content_type": None,
                "x_powered_by": None, "content_length": None,
                "set_cookie": False, "hsts": False, "csp": False,
                "redirect_chain": [], "techs": [], "body_snippet": ""}

def fullpage_prepare(driver) -> None:
    try:
        h = driver.execute_script(
            "return Math.max(document.body.scrollHeight,"
            "document.documentElement.scrollHeight);"
        )
        w = driver.execute_script(
            "return Math.max(document.body.scrollWidth,"
            "document.documentElement.scrollWidth);"
        )
        h = min(max(int(h) if isinstance(h, (int, float)) else 2000, 600), MAX_PAGE_HEIGHT)
        w = min(max(int(w) if isinstance(w, (int, float)) else 1920, 800), MAX_PAGE_WIDTH)
        driver.set_window_size(w, h)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_WAIT)
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.2)
    except Exception:
        pass

def overlay_image(png_path: str, overlay_lines: List[str]) -> None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return
    try:
        img   = Image.open(png_path).convert("RGBA")
        w, h  = img.size
        bar_h = min(24 + max(len(overlay_lines), 2) * 22, 260)

        overlay = Image.new("RGBA", (w, bar_h), (5, 10, 20, 210))
        draw    = ImageDraw.Draw(overlay)

        # Try to load a nice font; fall back to default
        font = None
        for fpath in [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
            "DejaVuSansMono.ttf",
        ]:
            try:
                font = ImageFont.truetype(fpath, 15)
                break
            except Exception:
                continue
        if font is None:
            font = ImageFont.load_default()

        # Header line in brighter green
        draw.text((10, 6), overlay_lines[0] if overlay_lines else "",
                  font=font, fill=(0, 255, 140, 255))

        y = 28
        for line in overlay_lines[1:9]:
            draw.text((10, y), line, font=font, fill=(160, 240, 200, 230))
            y += 22

        # Assemble: overlay on top, screenshot below
        out = Image.new("RGBA", (w, h + bar_h), (0, 0, 0, 255))
        out.paste(overlay, (0, 0), overlay)
        out.paste(img,     (0, bar_h))
        out.convert("RGB").save(png_path, optimize=True)
    except Exception:
        pass
