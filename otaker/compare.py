from __future__ import annotations

from .deps import Any, Dict, List, Optional, Path, html, json, os
from .constants import DEVELOPER, VERSION, WEBSITE
from .htmlkit import html_chip, html_page, html_search, html_table, html_tiles
from .ui import C, c
from .ui_helpers import nfo, now_str, ok, print_header, section, warn
from .utils import url_key

# ══════════════════════════════════════════════════════════════════
#   COMPARISON OF TWO SCANS
# ══════════════════════════════════════════════════════════════════

FIELDS = (("status", "Status"), ("title", "Title"), ("final_url", "Final URL"), ("server", "Server"),
          ("ipv4", "IPv4"), ("ipv6", "IPv6"))


def load_scan(folder: str) -> Dict[str, Any]:
    """Results of a scan folder; raises ValueError with the reason."""
    path = Path(folder).expanduser()
    if path.is_dir():
        path = path / "results.json"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise ValueError(f"cannot read {path}: {e.strerror or e} (scan with the format json or all)") from e
    except ValueError as e:
        raise ValueError(f"{path}: not valid JSON") from e
    if not isinstance(doc, dict) or not isinstance(doc.get("results"), list) or "session" not in (doc.get("meta") or {}):
        raise ValueError(f"{path}: not a scan of OTaker")
    doc["folder"] = path.parent
    return doc


def page_picture(folder: Path, item: Dict[str, Any]):
    """Screenshot of a result without its information bar, or None."""
    from PIL import Image
    if not item.get("screenshot"):
        return None
    try:
        with Image.open(folder / item["screenshot"]) as img:
            return img.convert("RGB").crop((0, int(item.get("bar_height") or 0), *img.size))
    except (OSError, ValueError):
        return None


def difference(a, b):
    """(percent of the page that differs, picture b with those places marked)."""
    from PIL import Image, ImageChops
    size = (max(a.width, b.width), max(a.height, b.height))
    sheets = []
    for img in (a, b):
        sheet = Image.new("RGB", size, (255, 255, 255))
        sheet.paste(img, (0, 0))
        sheets.append(sheet)
    # small differences of rendering vanish when 8 x 8 points become one
    small = (max(1, size[0] // 8), max(1, size[1] // 8))
    red, green, blue = ImageChops.difference(*(s.resize(small, Image.BOX) for s in sheets)).split()
    mask = ImageChops.lighter(ImageChops.lighter(red, green), blue).point(lambda v: 255 if v > 16 else 0)
    percent = 100.0 * mask.histogram()[255] / (small[0] * small[1])
    marked = Image.composite(Image.blend(sheets[1], Image.new("RGB", size, (255, 0, 60)), 0.45),
                             sheets[1], mask.resize(size, Image.NEAREST))
    return round(percent, 1), marked


def compare_scans(old: Dict[str, Any], new: Dict[str, Any], outdir: str, threshold: float) -> List[Dict[str, Any]]:
    """Changed addresses. Pictures of changed pages go to <outdir>/images."""
    a, b = ({r["input_url"]: r for r in d["results"]} for d in (old, new))
    looked = [set(x) | set(d.get("unreachable") or []) for x, d in ((a, old), (b, new))]
    images = Path(outdir) / "images"
    rows = []
    for url in sorted(a.keys() | b.keys()):
        # an address that only one scan tried says nothing
        if url not in looked[0] or url not in looked[1]:
            continue
        row: Dict[str, Any] = {"url": url, "change": "", "details": [], "percent": None, "images": {}}
        if url not in a:
            row["change"] = "new"
        elif url not in b:
            row["change"] = "gone"
        else:
            for key, label in FIELDS:
                was, now = a[url].get(key), b[url].get(key)
                # a title is known only from a browser
                if was != now and not (key == "title" and not (a[url].get("screenshot_ok") and b[url].get("screenshot_ok"))):
                    row["details"].append(f"{label}: {was if was not in (None, '') else '-'} → {now if now not in (None, '') else '-'}")
            row["change"] = "changed" if row["details"] else ""
        pictures = {name: page_picture(d["folder"], side[url]) if url in side else None
                    for name, d, side in (("old", old, a), ("new", new, b))}
        if pictures["old"] and pictures["new"]:
            row["percent"], pictures["marked"] = difference(pictures["old"], pictures["new"])
            if row["percent"] >= threshold:
                row["change"] = row["change"] or "changed"
                row["details"].append(f"Page looks different: {row['percent']:g}%")
            else:
                pictures.pop("marked")
        if not row["change"]:
            continue
        for name, picture in pictures.items():
            if picture:
                images.mkdir(parents=True, exist_ok=True)
                file = f"{url_key(url)}_{name}.jpg"
                picture.save(images / file, quality=80)
                row["images"][name] = f"images/{file}"
        rows.append(row)
    return rows


_COLORS   = {"new": C.GREEN, "gone": C.RED, "changed": C.YELLOW}
_SEVERITY = {"new": "medium", "gone": "info", "changed": "low"}


def _page(rows: List[Dict[str, Any]], old: Dict, new: Dict, threshold: float) -> str:
    count = {k: sum(r["change"] == k for r in rows) for k in _COLORS}
    body = html_tiles([("New", count["new"], "addresses answer now"), ("Gone", count["gone"], "no answer any more"),
                       ("Changed", count["changed"], ""),
                       ("Look different", sum((r["percent"] or 0) >= threshold for r in rows), f"{threshold:g}% or more")])
    if not rows:
        body += "<h2>No differences</h2>"
    else:
        body += "<h2>Changes</h2>" + html_search("Filter…") + html_table(["Address", "Change", "Details"], [
            [(html.escape(r["url"]), "n"), (html_chip(r["change"], _SEVERITY[r["change"]]), "n"), " · ".join(r["details"])]
            for r in rows], find=True)
    for r in rows:
        if r["images"]:
            shots = "".join(
                f'<figure style="margin:0;flex:1 1 240px;min-width:0"><figcaption>{name}</figcaption>'
                f'<a href="{html.escape(path)}"><img src="{html.escape(path)}" alt="{name}" loading="lazy" '
                'style="width:100%;max-height:420px;object-fit:cover;object-position:top;border:1px solid var(--line)"></a></figure>'
                for name, path in r["images"].items())
            body += (f'<details class="find" open><summary>{html.escape(r["url"])}</summary>'
                     f'<div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:10px">{shots}</div></details>')
    return html_page("OTaker", VERSION, f"{DEVELOPER} · {WEBSITE}", "comparison of two scans", [
        ("Older scan", old["meta"].get("scanned_at", "")), ("Newer scan", new["meta"].get("scanned_at", ""))], body)


def run_comparison(old_dir: str, new_dir: str, outdir: Optional[str], threshold: float) -> int:
    """Compare two scan folders and write a report; returns the exit status."""
    old, new = load_scan(old_dir), load_scan(new_dir)
    outdir = os.path.abspath(os.path.expanduser(outdir or f"otaker-compare-{new['meta']['session']}"))
    os.makedirs(outdir, exist_ok=True)
    rows = compare_scans(old, new, outdir, threshold)
    print_header("Comparison of Two Scans")
    section(f"Changes — {len(rows)}")
    for r in rows:
        print("  " + c("│", C.YELLOW) + "  " + c(r["change"].ljust(9), _COLORS[r["change"]]) + c(r["url"], C.CYAN))
        for text in r["details"]:
            print("  " + c("│", C.YELLOW) + "      " + c("".join(ch if ch.isprintable() else " " for ch in text), C.DIM))
    if not rows:
        ok("No differences.")
    for name, doc in (("older", old), ("newer", new)):
        if doc["meta"].get("interrupted"):
            warn(f"The {name} scan was interrupted; addresses it did not reach are left out.")
    if any(r.get("screenshot_ok") and "bar_height" not in r for d in (old, new) for r in d["results"]):
        nfo("A scan of version 1 keeps its information bar in the pictures; it counts as a difference.")
    with open(os.path.join(outdir, "compare.html"), "w", encoding="utf-8") as f:
        f.write(_page(rows, old, new, threshold))
    with open(os.path.join(outdir, "compare.json"), "w", encoding="utf-8") as f:
        json.dump({"tool": "OTaker", "version": VERSION, "generated": now_str(), "threshold": threshold,
                   "changes": rows}, f, indent=2, ensure_ascii=False)
    ok(f"Report  →  {os.path.join(outdir, 'compare.html')}")
    return 3 if rows else 0
