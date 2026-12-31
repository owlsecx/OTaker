

from __future__ import annotations
from .deps import Any, Dict, List, Optional, Tuple, hashlib, ipaddress, re, requests, socket, threading, time, urlparse
from .constants import HTTP_TIMEOUT, MAX_BODY, UA, VERSION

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

_cache: Dict[Tuple[str, str], Any] = {}
_cache_lock = threading.Lock()


def _once(kind: str, key: str, work) -> Any:
    """Several addresses belong to one host or network: ask only once."""
    with _cache_lock:
        lock = _cache.setdefault((kind, key), threading.Lock())
    if isinstance(lock, type(_cache_lock)):
        with lock:
            if _cache[kind, key] is lock:
                _cache[kind, key] = work(key)
    return _cache[kind, key]


def _service_json(url: str, params: Dict[str, str]) -> Any:
    """JSON answer of a public service, None when there is none."""
    try:
        r = requests.get(url, params=params, timeout=HTTP_TIMEOUT, headers={"User-Agent": f"OTaker/{VERSION}"})
        return r.json() if r.status_code == 200 else None
    except (requests.RequestException, ValueError):
        return None


def _ask_asn(ip: str) -> Optional[Dict[str, Any]]:
    base = "https://stat.ripe.net/data/"
    try:
        info = (_service_json(base + "network-info/data.json", {"resource": ip}) or {})["data"]
        number = str(info["asns"][0])
        asn: Dict[str, Any] = {"asn": int(number), "name": "", "desc": "", "country": "", "prefix": info.get("prefix")}
        holder = str(((_service_json(base + "as-overview/data.json", {"resource": "AS" + number}) or {})
                      .get("data") or {}).get("holder") or "")
        asn["name"], _, asn["desc"] = holder.partition(" - ")
        place = ((_service_json(base + "maxmind-geo-lite/data.json", {"resource": ip}) or {}).get("data") or {})
        asn["country"] = place["located_resources"][0]["locations"][0]["country"]
        return asn
    except (KeyError, IndexError, TypeError, ValueError):
        return locals().get("asn")


def asn_lookup(ip: str) -> Optional[Dict[str, Any]]:
    """Network of an address, from RIPEstat."""
    return _once("asn", ip, _ask_asn)


def _ask_wayback(host: str) -> Optional[Dict[str, str]]:
    def moment(limit: str) -> str:
        data = _service_json("https://web.archive.org/cdx/search/cdx",
                             {"url": host, "output": "json", "fl": "timestamp", "limit": limit})
        try:
            stamp = data[1][0]
            return f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}"
        except (TypeError, IndexError, KeyError):
            return ""
    first = moment("1")
    return {"first_seen": first, "last_seen": moment("-1")} if first else None


def wayback_check(host: str) -> Optional[Dict[str, str]]:
    """First and last snapshot in the Wayback Machine."""
    return _once("wayback", host, _ask_wayback)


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
    if "x-amz-request-id" in h or "x-amz-cf-id" in h or "awselb" in server.lower():
        techs.append("AWS")
    if "x-azure-" in " ".join(h.keys()):
        techs.append("Azure")
    if "x-goog-" in " ".join(h.keys()):
        techs.append("GCP")

    # Traces that the software itself leaves; its bare name in a text is none
    cookies = h.get("set-cookie", "").lower()
    generator = " ".join(re.findall(r"<meta[^>]+generator[^>]*>", body))
    cms_sigs = {
        "WordPress":  ["/wp-content/", "/wp-includes/", "/wp-json/"],
        "Drupal":     ["/sites/default/files/", "drupal-settings-json", "drupal.js"],
        "Joomla":     ["/components/com_", "/media/jui/", "/media/system/js/"],
        "Django":     ["csrfmiddlewaretoken"],
        "Magento":    ["mage-cache", "/static/version", "mage/cookies"],
        "Shopify":    ["cdn.shopify.com", "shopify.theme"],
        "Ghost":      ["/ghost/api/", "ghost-search"],
        "Wix":        ["static.wixstatic.com", "static.parastorage.com"],
        "Squarespace":["static1.squarespace.com", "squarespace_context"],
    }
    for cms, sigs in cms_sigs.items():
        if any(s in body for s in sigs) or cms.lower() in generator:
            techs.append(f"CMS:{cms}")
    if "laravel_session" in cookies:
        techs.append("CMS:Laravel")
    if "phusion passenger" in (server + xpow).lower() or "_rails" in cookies:
        techs.append("CMS:Rails")

    # WAF / CDN traces in the headers
    for waf, found in (
        ("Sucuri",      "x-sucuri-id" in h or "sucuri" in server.lower()),
        ("Imperva",     "x-iinfo" in h or "imperva" in h.get("x-cdn", "").lower() or "incap_ses" in cookies),
        ("F5 BigIP",    "bigipserver" in cookies),
        ("Akamai",      "x-akamai-transformed" in h or "akamaighost" in server.lower()),
        ("ModSecurity", "mod_security" in server.lower()),
    ):
        if found:
            techs.append(f"WAF:{waf}")

    return list(dict.fromkeys(techs))  # dedup preserving order

def http_probe(url: str) -> Dict[str, Any]:
    """What the web server says. The certificate is not checked: a host with a
    bad one belongs in the report all the same."""
    try:
        with requests.get(url, headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT,
                          allow_redirects=True, verify=False, stream=True) as r:
            body = ""
            if re.search("text|html", r.headers.get("Content-Type", ""), re.IGNORECASE):
                data, end = b"", time.monotonic() + HTTP_TIMEOUT
                for chunk in r.iter_content(65536):
                    data += chunk
                    if len(data) >= MAX_BODY or time.monotonic() > end:
                        break
                body = data.decode(r.encoding or "utf-8", errors="replace")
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
                "techs":        detect_tech(dict(r.headers), body),
            }
    except (requests.RequestException, UnicodeError, LookupError, ValueError):
        return {"ok": False, "status": None}


def overlay_image(png_path: str, overlay_lines: List[str]) -> int:
    """Put the information above the picture; returns the height of the bar."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return 0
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
            except OSError:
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
        return bar_h
    except (OSError, ValueError):
        return 0
