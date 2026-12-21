

from __future__ import annotations
from .deps import Any, Dict, List, os
from .constants import VERSION

# ═══════════════════════════════════════════════════════════════════
#   HTML REPORT
# ═══════════════════════════════════════════════════════════════════

def build_html_report(
    outdir: str,
    results: List[Dict],
    meta: Dict[str, str],
) -> str:
    report_path = os.path.join(outdir, "report.html")

    def esc(s: Any) -> str:
        if s is None: return ""
        return (str(s)
                .replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace('"', "&quot;"))

    results_sorted = sorted(
        results,
        key=lambda x: (x.get("host", ""), x.get("status") or 0),
    )

    def badge_clr(status: Any) -> str:
        if isinstance(status, int):
            if 200 <= status < 300: return "#00ff88"
            if 300 <= status < 400: return "#00d4ff"
            if 400 <= status < 500: return "#ffcc00"
            if status >= 500:       return "#ff4444"
        return "#888"

    cards = []
    for r in results_sorted:
        asn_str = ""
        if r.get("asn") and r["asn"].get("asn"):
            asn_str = (f"AS{r['asn']['asn']} — {esc(r['asn'].get('name',''))}"
                       f" [{esc(r['asn'].get('country',''))}]")

        wb_str = ""
        if r.get("wayback"):
            wb = r["wayback"]
            wb_str = f"{wb.get('first_seen','')} → {wb.get('last_seen','')}"

        techs    = r.get("techs") or []
        tech_str = " &nbsp;·&nbsp; ".join(esc(t) for t in techs[:6])

        status   = r.get("status")
        bc       = badge_clr(status)
        img      = esc(r.get("screenshot"))
        has_shot = bool(r.get("screenshot_ok"))

        flags = []
        if r.get("hsts"):       flags.append("HSTS")
        if r.get("csp"):        flags.append("CSP")
        if r.get("has_cookie"): flags.append("🍪Cookie")

        chains = r.get("redirect_chain") or []
        chain_html = ""
        if chains:
            links = " → ".join(f'<a href="{esc(u)}" target="_blank">{esc(u)[:40]}</a>' for u in chains[:4])
            chain_html = f'<div class="kv redirect"><span>Redirects</span><span>{links}</span></div>'

        thumb_html = (
            f'<a class="thumb" href="{img}" target="_blank"><img src="{img}" alt="screenshot" loading="lazy"/></a>'
            if has_shot and img else
            '<div class="thumb noscreenshot">📷 No Screenshot</div>'
        )

        cards.append(f"""
<div class="card" data-status="{status or '?'}" data-host="{esc(r.get('host',''))}">
  {thumb_html}
  <div class="info">
    <div class="top">
      <div class="title" title="{esc(r.get('title',''))}">{esc(r.get('title','')) or '<em>(no title)</em>'}</div>
      <div class="badge" style="border-color:{bc};color:{bc}">{status}</div>
    </div>
    <div class="kv"><span>Host</span><span>{esc(r.get('host',''))}</span></div>
    <div class="kv"><span>IPv4</span><span>{esc(r.get('ipv4') or '—')}</span></div>
    {'<div class="kv"><span>IPv6</span><span>' + esc(r.get('ipv6')) + '</span></div>' if r.get('ipv6') else ''}
    <div class="kv"><span>ASN</span><span>{asn_str or '—'}</span></div>
    <div class="kv"><span>Server</span><span>{esc(r.get('server') or '—')}</span></div>
    {'<div class="kv"><span>X-Powered-By</span><span>' + esc(r.get('x_powered_by')) + '</span></div>' if r.get('x_powered_by') else ''}
    <div class="kv"><span>Content-Type</span><span>{esc((r.get('content_type') or '').split(';')[0])}</span></div>
    {'<div class="kv"><span>Content-Len</span><span>' + esc(r.get('content_length')) + '</span></div>' if r.get('content_length') else ''}
    {'<div class="kv"><span>Wayback</span><span>' + wb_str + '</span></div>' if wb_str else ''}
    {'<div class="kv"><span>Tech</span><span class="tech">' + tech_str + '</span></div>' if tech_str else ''}
    {'<div class="kv flags"><span>Flags</span><span>' + ' &nbsp; '.join(f'<span class="flag">{f}</span>' for f in flags) + '</span></div>' if flags else ''}
    {chain_html}
    <div class="kv"><span>URL</span><span><a href="{esc(r.get('final_url',''))}" target="_blank">{esc(r.get('final_url',''))}</a></span></div>
    <div class="kv"><span>Scanned</span><span>{esc(r.get('time',''))}</span></div>
  </div>
</div>""")

    # Status pills
    counts: Dict[str, int] = {}
    for r in results_sorted:
        s = str(r.get("status") or "N/A")
        counts[s] = counts.get(s, 0) + 1
    pills = "".join(
        f'<span class="pill" style="border-color:{badge_clr(int(s) if s.isdigit() else None)}">'
        f'{s}: {cnt}</span>'
        for s, cnt in sorted(counts.items())
    )

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Otaker {VERSION} — {esc(meta.get('session',''))}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;background:#060b0f;color:#c8ffd4;min-height:100vh}}
a{{color:#00ff88;text-decoration:none}}a:hover{{text-decoration:underline}}
header{{position:sticky;top:0;z-index:100;background:rgba(4,10,16,.95);backdrop-filter:blur(12px);border-bottom:1px solid #0d2e1a;padding:12px 20px}}
.htitle{{font-size:22px;font-weight:900;color:#00ff88;letter-spacing:2px}}
.hsub{{font-size:11px;opacity:.8;margin-top:4px;line-height:1.8}}
.pills{{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}}
.pill{{font-size:11px;padding:3px 10px;border-radius:999px;border:1px solid #0d2e1a;background:#030609;color:#90ffb8}}
.toolbar{{display:flex;gap:8px;margin-top:10px;align-items:center;flex-wrap:wrap}}
.toolbar input{{background:#040a0d;border:1px solid #0d2e1a;color:#90ffb8;padding:5px 10px;border-radius:6px;font-size:12px;outline:none;width:220px}}
.toolbar input:focus{{border-color:#00ff88}}
.tbtn{{background:#040a0d;border:1px solid #0d2e1a;color:#76ffb8;padding:5px 12px;border-radius:6px;font-size:11px;cursor:pointer}}
.tbtn:hover,.tbtn.active{{background:#00ff8822;border-color:#00ff88;color:#00ff88}}
.grid{{padding:14px;display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:14px}}
.card{{border:1px solid #0d2e1a;border-radius:12px;overflow:hidden;background:#040a0d;box-shadow:0 4px 18px rgba(0,0,0,.5);transition:box-shadow .2s,transform .15s}}
.card:hover{{box-shadow:0 8px 36px rgba(0,255,136,.1);transform:translateY(-1px)}}
.card.hidden{{display:none}}
.thumb{{display:block;border-bottom:1px solid #0d2e1a;background:#000;overflow:hidden;max-height:230px}}
.thumb img{{width:100%;display:block;object-fit:cover;transition:transform .35s}}
.thumb img:hover{{transform:scale(1.03)}}
.noscreenshot{{height:100px;display:flex;align-items:center;justify-content:center;font-size:13px;color:#2a4a35}}
.info{{padding:10px 13px 14px}}
.top{{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:7px}}
.title{{font-size:13px;font-weight:800;color:#a8ffcc;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:280px}}
.badge{{font-size:11px;font-weight:900;padding:3px 9px;border-radius:999px;border:1px solid;white-space:nowrap}}
.kv{{margin-top:5px;font-size:11px;display:grid;grid-template-columns:90px 1fr;gap:4px;line-height:1.5}}
.kv span:first-child{{color:#5ab880;opacity:.85}}
.kv.redirect span:last-child{{word-break:break-all;line-height:1.7}}
.kv.flags span:last-child{{display:flex;gap:5px;flex-wrap:wrap}}
.flag{{font-size:10px;padding:2px 7px;border-radius:999px;border:1px solid #1a6640;color:#76ffb8;background:#030d06}}
.tech{{color:#8af7c0;word-break:break-word;font-size:10px}}
.empty{{padding:40px;color:#2a4a35;font-size:14px;text-align:center}}
.stats-bar{{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;margin-top:8px;opacity:.85}}
.snum{{color:#00ff88;font-weight:bold}}
@media(max-width:500px){{.grid{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<header>
  <div class="htitle">🦉 Otaker {VERSION} — Visual Recon Report</div>
  <div class="hsub">
    Developer: <b>{esc(meta.get('developer',''))}</b> &nbsp;|&nbsp;
    Website: <b>{esc(meta.get('website',''))}</b> &nbsp;|&nbsp;
    Session: <b>{esc(meta.get('session',''))}</b><br/>
    Input: <b>{esc(meta.get('input_file',''))}</b> &nbsp;|&nbsp;
    Workers: <b>{esc(meta.get('workers',''))}</b> &nbsp;|&nbsp;
    Elapsed: <b>{esc(meta.get('elapsed',''))}s</b>
  </div>
  <div class="stats-bar">
    <span>Captured: <span class="snum">{len(results_sorted)}</span></span>
    <span>HTTP timeout: <span class="snum">{esc(meta.get('http_timeout',''))}s</span></span>
    <span>Page timeout: <span class="snum">{esc(meta.get('page_timeout',''))}s</span></span>
  </div>
  <div class="pills">{pills}</div>
  <div class="toolbar">
    <input id="searchBox" placeholder="🔍 Filter by host, title, IP, ASN..." oninput="filterCards()"/>
    <button class="tbtn active" onclick="filterStatus('all', this)">All</button>
    <button class="tbtn" onclick="filterStatus('2', this)">2xx</button>
    <button class="tbtn" onclick="filterStatus('3', this)">3xx</button>
    <button class="tbtn" onclick="filterStatus('4', this)">4xx</button>
    <button class="tbtn" onclick="sortCards('host')">Sort: Host</button>
    <button class="tbtn" onclick="sortCards('status')">Sort: Status</button>
  </div>
</header>
<div class="grid" id="grid">
{''.join(cards) if cards else '<div class="empty">No screenshots captured.</div>'}
</div>
<script>
let currentStatus = 'all';
function filterCards() {{
  const q = document.getElementById('searchBox').value.toLowerCase();
  document.querySelectorAll('.card').forEach(card => {{
    const host   = (card.dataset.host   || '').toLowerCase();
    const text   = card.innerText.toLowerCase();
    const status = (card.dataset.status || '');
    const matchQ = !q || text.includes(q);
    const matchS = currentStatus === 'all' || status.startsWith(currentStatus);
    card.classList.toggle('hidden', !(matchQ && matchS));
  }});
}}
function filterStatus(code, btn) {{
  currentStatus = code;
  document.querySelectorAll('.tbtn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  filterCards();
}}
function sortCards(by) {{
  const grid  = document.getElementById('grid');
  const cards = Array.from(grid.querySelectorAll('.card'));
  cards.sort((a, b) => {{
    const va = (by === 'status' ? a.dataset.status : a.dataset.host) || '';
    const vb = (by === 'status' ? b.dataset.status : b.dataset.host) || '';
    return va.localeCompare(vb, undefined, {{numeric: true}});
  }});
  cards.forEach(c => grid.appendChild(c));
}}
</script>
</body>
</html>"""

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html)
    return report_path
