

from __future__ import annotations
from .deps import Dict, List, csv, json, os

# ═══════════════════════════════════════════════════════════════════
#   JSON EXPORT
# ═══════════════════════════════════════════════════════════════════

def export_json(outdir: str, results: List[Dict], meta: Dict, dead: List[str]) -> str:
    out_path = os.path.join(outdir, "results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "results": results, "unreachable": dead}, f, indent=2, ensure_ascii=False)
    return out_path

# ═══════════════════════════════════════════════════════════════════
#   CSV EXPORT
# ═══════════════════════════════════════════════════════════════════

def export_csv(outdir: str, results: List[Dict], meta: Dict) -> str:
    out_path = os.path.join(outdir, "results.csv")
    fields = [
        "host", "input_url", "final_url", "status",
        "title", "server", "x_powered_by", "content_type",
        "content_length", "ipv4", "ipv6",
        "asn_number", "asn_name", "asn_country",
        "wayback_first", "wayback_last",
        "techs", "hsts", "csp", "has_cookie",
        "screenshot_ok", "time",
    ]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for r in results:
            asn = r.get("asn") or {}
            wb  = r.get("wayback") or {}
            row = {
                "host":           r.get("host", ""),
                "input_url":      r.get("input_url", ""),
                "final_url":      r.get("final_url", ""),
                "status":         r.get("status", ""),
                "title":          r.get("title", ""),
                "server":         r.get("server", ""),
                "x_powered_by":   r.get("x_powered_by", ""),
                "content_type":   r.get("content_type", ""),
                "content_length": r.get("content_length", ""),
                "ipv4":           r.get("ipv4", ""),
                "ipv6":           r.get("ipv6", ""),
                "asn_number":     asn.get("asn", ""),
                "asn_name":       asn.get("name", ""),
                "asn_country":    asn.get("country", ""),
                "wayback_first":  wb.get("first_seen", ""),
                "wayback_last":   wb.get("last_seen", ""),
                "techs":          " | ".join(r.get("techs") or []),
                "hsts":           r.get("hsts", ""),
                "csp":            r.get("csp", ""),
                "has_cookie":     r.get("has_cookie", ""),
                "screenshot_ok":  r.get("screenshot_ok", ""),
                "time":           r.get("time", ""),
            }
            # a spreadsheet must not run a page title as a formula
            writer.writerow({k: "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v
                             for k, v in row.items()})
    return out_path
