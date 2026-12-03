"""Vista del tracker in HTML: dati/tracker.html, rigenerata da tracker.py a ogni modifica.

Si apre con un doppio clic nel browser. Non usa la rete e non contiene script esterni: solo i dati del tracker,
con tutto il testo protetto (i dati possono venire da pagine web).

Uso diretto:  python3 scripts/tracker.py vista dati/tracker.xlsx
"""
import datetime as dt
import html
import os

STATO_COLORI = {
    'Da verificare': ('#F1F1EF', '#666'), 'In coda': ('#FFF4CC', '#7a5b00'), 'Riserva': ('#F1EADB', '#6b5a35'),
    'Scelta': ('#DCE9FB', '#1f4f8f'), 'Candidata': ('#D5F0E1', '#1d6b45'), 'Scartata': ('#EDEDED', '#777'),
    'Pronta': ('#FFF4CC', '#7a5b00'), 'Inviata': ('#DCE9FB', '#1f4f8f'), 'Sollecitata': ('#E8DDF7', '#5b3c8c'),
    'Colloquio': ('#D5F0E1', '#1d6b45'), 'Accettata': ('#B9E6C9', '#14532d'), 'Rifiutata': ('#EDEDED', '#777'),
    'Nessuna risposta': ('#EDEDED', '#777'), 'Ritirata': ('#EDEDED', '#777'),
}
CHIUSE = {'Scartata', 'Rifiutata', 'Nessuna risposta', 'Ritirata'}

CSS = """
*{box-sizing:border-box} body{margin:0;background:#f4f1ea;font-family:-apple-system,"Segoe UI","Helvetica Neue",Arial,sans-serif;color:#1f2430}
.win{max-width:1500px;margin:32px auto;background:#fff;border-radius:14px;box-shadow:0 18px 50px rgba(30,30,40,.12);overflow:hidden}
.top{background:#1d6b45;color:#fff;padding:16px 26px;display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}
.top b{font-size:21px} .top small{opacity:.8;font-size:15px} .top .kpi{margin-left:auto;display:flex;gap:18px;font-size:15px}
.top .kpi span b{font-size:17px;margin-right:4px}
.tabs{display:flex;gap:4px;padding:12px 22px 0;background:#f6f6f4;border-bottom:1px solid #ddd}
.tabs label{padding:9px 18px;font-size:16px;color:#666;border-radius:8px 8px 0 0;cursor:pointer}
input[name=t]{display:none}
#t1:checked~.tabs label[for=t1],#t2:checked~.tabs label[for=t2]{background:#fff;color:#1d6b45;font-weight:600;border:1px solid #ddd;border-bottom:none}
.pane{display:none} #t1:checked~.p1,#t2:checked~.p2{display:block}
.filt{padding:12px 22px;font-size:14px;color:#777} .filt label{margin-right:16px;cursor:pointer}
table{width:100%;border-collapse:collapse;font-size:15px}
th{text-align:left;font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:#7b7f88;font-weight:600;padding:14px 14px 10px;border-bottom:2px solid #e4e2dc;white-space:nowrap}
td{padding:14px;border-bottom:1px solid #eeece6;vertical-align:middle}
tr.chiusa td{opacity:.55}
.org{font-weight:600;min-width:220px} .org span{display:block;font-weight:400;font-size:13px;color:#888;margin-top:2px}
a{color:#1d6b45;text-decoration:none} a:hover{text-decoration:underline}
.sc{display:flex;align-items:center;gap:9px;min-width:130px} .sc b{font-size:20px;width:30px}
.bar{flex:1;height:7px;background:#eee;border-radius:4px;overflow:hidden} .bar i{display:block;height:100%}
.why{font-size:13.5px;color:#4b505b;max-width:460px;line-height:1.35}
.chip{display:inline-block;padding:5px 12px;border-radius:20px;font-size:13.5px;font-weight:600;white-space:nowrap}
.nw{white-space:nowrap} .late{color:#b3261e;font-weight:600}
.empty{padding:40px;text-align:center;color:#888}
.foot{padding:14px 26px;font-size:13px;color:#888;display:flex;justify-content:space-between}
#solo:checked~.p1 tr.chiusa{display:none}
.filt label::before{content:"☐ "} #solo:checked~.p1 .filt label::before{content:"☑ "}
#solo{display:none}
"""


def e(v):
    return html.escape('' if v is None else str(v))


def chip(stato):
    bg, fg = STATO_COLORI.get(stato, ('#eee', '#555'))
    return f'<span class="chip" style="background:{bg};color:{fg}">{e(stato)}</span>'


def score(p):
    try:
        p = int(p)
    except (TypeError, ValueError):
        return '<span class="nw">—</span>'
    c = '#2f7d4f' if p >= 70 else ('#b08a2e' if p >= 50 else '#9a9a9a')
    return (f'<div class="sc"><b style="color:{c}">{p}</b><div class="bar">'
            f'<i style="width:{max(0, min(p, 100))}%;background:{c}"></i></div></div>')


def link(url, text):
    url = str(url or '')
    if url.startswith(('http://', 'https://')):
        return f'<a href="{e(url)}" target="_blank" rel="noopener">{e(text)}</a>'
    return e(text)


def org_table(orgs):
    if not orgs:
        return '<div class="empty">Nessuna organizzazione: scrivi "cerca organizzazioni" in Claude Code.</div>'
    def key(r):
        try:
            return -int(r.get('punteggio') or 0)
        except ValueError:
            return 0
    rows = ''
    for r in sorted(orgs, key=key):
        why = str(r.get('punteggio_perche') or '')
        why = why.split('=', 1)[1].strip() if '=' in why[:6] else why
        contatto = r.get('contatto') or ''
        canale = e(r.get('canale'))
        if contatto and contatto != 'da verificare':
            c = link(contatto, contatto) if str(contatto).startswith('http') else e(contatto)
            canale += f'<span style="display:block;font-size:12.5px;color:#888">{c}</span>'
        rows += (f'<tr class="{"chiusa" if r.get("stato") in CHIUSE else ""}">'
                 f'<td class="org">{link(r.get("sito"), r.get("nome"))}<span>{e(r.get("tipo_org"))}</span></td>'
                 f'<td class="nw">{e(r.get("citta"))}</td><td>{e(r.get("opportunita"))}'
                 + (f'<span style="display:block;font-size:12.5px">{link(r.get("link_offerta"), "annuncio")}</span>'
                    if str(r.get('link_offerta') or '').startswith('http') else '')
                 + f'</td><td>{canale}</td><td>{score(r.get("punteggio"))}</td>'
                 f'<td class="why">{e(why)}</td><td>{chip(r.get("stato"))}</td></tr>')
    return ('<table><tr><th>Organizzazione</th><th>Città</th><th>Opportunità</th><th>Canale</th><th>Punteggio</th>'
            f'<th>Perché questo punteggio</th><th>Stato</th></tr>{rows}</table>')


def app_table(apps, today):
    if not apps:
        return '<div class="empty">Nessuna candidatura: scrivi "prepara 5 candidature" in Claude Code.</div>'
    rows = ''
    for r in sorted(apps, key=lambda r: str(r.get('data_preparazione') or ''), reverse=True):
        fu = str(r.get('followup_il') or '')
        late = fu and r.get('stato') in ('Inviata', 'Sollecitata') and fu <= today
        cart = str(r.get('cartella') or '')
        cart_html = f'<a href="{e(cart)}">Apri</a>' if cart and not cart.startswith(('javascript:', 'data:')) else ''
        ref = e(r.get('referente'))
        rows += (f'<tr class="{"chiusa" if r.get("stato") in CHIUSE else ""}">'
                 f'<td class="org">{e(r.get("organizzazione"))}<span>{e(r.get("id"))} · {e(r.get("canale"))}</span></td>'
                 f'<td>{chip(r.get("stato"))}</td><td class="nw">{e(r.get("data_preparazione"))}</td>'
                 f'<td class="nw">{e(r.get("data_contatto"))}</td>'
                 f'<td class="nw{" late" if late else ""}">{e(fu)}{" · scaduto" if late else ""}</td>'
                 f'<td class="why">{ref}</td><td class="why">{e(r.get("note"))}</td><td>{cart_html}</td></tr>')
    return ('<table><tr><th>Organizzazione</th><th>Stato</th><th>Preparata</th><th>Contattata</th><th>Follow-up</th>'
            f'<th>Referente</th><th>Note</th><th>Cartella</th></tr>{rows}</table>')


def render(orgs, apps, title='TirocinioRadar', today=None):
    today = (today or dt.date.today()).isoformat()
    n_coda = sum(1 for r in orgs if r.get('stato') == 'In coda')
    n_inv = sum(1 for r in apps if r.get('stato') in ('Inviata', 'Sollecitata'))
    n_late = sum(1 for r in apps if r.get('stato') in ('Inviata', 'Sollecitata')
                 and str(r.get('followup_il') or '') and str(r.get('followup_il')) <= today)
    n_coll = sum(1 for r in apps if r.get('stato') == 'Colloquio')
    kpi = (f'<span><b>{n_coda}</b>in coda</span><span><b>{n_inv}</b>in attesa di risposta</span>'
           f'<span><b>{n_late}</b>follow-up scaduti</span><span><b>{n_coll}</b>colloqui</span>')
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} · tracker</title>
<style>{CSS}</style></head><body><div class="win">
<div class="top"><b>{e(title)}</b><small>· tracker.xlsx · aggiornato il {e(today)}</small><div class="kpi">{kpi}</div></div>
<input type="radio" name="t" id="t1" checked><input type="radio" name="t" id="t2">
<input type="checkbox" id="solo">
<div class="tabs"><label for="t1">Organizzazioni ({len(orgs)})</label><label for="t2">Candidature ({len(apps)})</label></div>
<div class="pane p1"><div class="filt"><label for="solo">Nascondi scartate</label></div>{org_table(orgs)}</div>
<div class="pane p2">{app_table(apps, today)}</div>
<div class="foot"><span>Vista di sola lettura: i dati si cambiano da Claude Code o nel file Excel.</span><span>{e(title)}</span></div>
</div></body></html>"""


def write(orgs, apps, xlsx_path, title='TirocinioRadar'):
    out = os.path.join(os.path.dirname(os.path.abspath(xlsx_path)), 'tracker.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(render(orgs, apps, title))
    return out
