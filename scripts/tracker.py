#!/usr/bin/env python3
"""Tracker di TirocinioRadar: dati/tracker.xlsx con due fogli, Organizzazioni e Candidature.

Uso:
  python scripts/tracker.py org-add    FILE --set nome="..." --set citta="..." --set sito="..." [--set k=v ...]
  python scripts/tracker.py org-update FILE --id O0003 --set punteggio=72 [--set k=v ...]
  python scripts/tracker.py org-list   FILE [--stato "In coda"] [--min N] [--top N]
  python scripts/tracker.py app-add    FILE --org O0003 [--set k=v ...]
  python scripts/tracker.py app-update FILE --id C0002 --set stato=Inviata --set data_contatto=2026-12-03
  python scripts/tracker.py find       FILE --nome "..." [--sito "..."]
  python scripts/tracker.py followup   FILE [--oggi AAAA-MM-GG]
  python scripts/tracker.py summary    FILE
  python scripts/tracker.py vista      FILE      (aggiorna lo stile e rigenera tracker.html accanto al file)

Duplicati: org-add rifiuta una organizzazione con lo stesso nome normalizzato (senza forme societarie
come S.p.A., S.r.l., STP, "Studio legale"), lo stesso dominio del sito, o un nome quasi identico nella
stessa città, e restituisce la riga esistente. app-add rifiuta una seconda candidatura aperta per la
stessa organizzazione. Nulla viene mai cancellato: le righe si chiudono con uno stato.
Quando una candidatura diventa Inviata (o Sollecitata) con una data di contatto, followup_il viene
calcolato da solo (profilo.json "followup_giorni", altrimenti 14 giorni), se non lo imposti tu.
Ogni modifica rigenera anche tracker.html (vista da aprire nel browser) nella stessa cartella.
Stampa un oggetto JSON.
Exit: 0 ok, 1 input errato o non trovato, 4 file aperto in Excel (chiudilo e riprova), 5 manca openpyxl,
      6 un'altra chiamata ha tenuto il file troppo a lungo (riprova).

Il blocco del file, lo stile dei fogli e la gestione degli errori sono adattati da tracker.py di
AutoInternshipClaude (https://github.com/pqthangv/AutoInternshipClaude).
Copyright (c) 2026 Thang Phung. Licenza MIT: il testo completo è in THIRD_PARTY_NOTICES.md.
"""
import argparse
import datetime as dt
import difflib
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import unicodedata
from urllib.parse import urlparse


def out(obj, code=0):
    print(json.dumps(obj, indent=1, default=str, ensure_ascii=False))
    sys.exit(code)


try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.formatting.rule import CellIsRule, DataBarRule, FormulaRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:  # pragma: no cover
    out({'ok': False, 'code': 'NO_OPENPYXL', 'error': 'openpyxl non è installato: pip install openpyxl'}, 5)

ORG_COLS = [
    ('id', 'ID', 8), ('nome', 'Organizzazione', 30), ('citta', 'Città', 16), ('provincia', 'Prov.', 6),
    ('zona', 'Zona', 11), ('tipo_org', 'Tipo di organizzazione', 24), ('sito', 'Sito', 26),
    ('pertinenza', 'Perché è pertinente', 50), ('opportunita', 'Opportunità', 13), ('link_offerta', 'Link offerta', 26),
    ('canale', 'Canale di candidatura', 16), ('contatto', 'Contatto per candidarsi', 30),
    ('convenzione', 'Convenzione con l\'università', 14), ('punteggio', 'Punteggio', 10),
    ('punteggio_perche', 'Punteggio in una riga', 50), ('fonti', 'Fonti', 40), ('verificato_il', 'Verificato il', 12),
    ('stato', 'Stato', 12), ('note', 'Note', 40),
]
APP_COLS = [
    ('id', 'ID', 8), ('org_id', 'Org.', 8), ('organizzazione', 'Organizzazione', 28), ('stato', 'Stato', 16),
    ('data_preparazione', 'Preparata il', 12), ('data_contatto', 'Contattata il', 12), ('canale', 'Canale', 14),
    ('referente', 'Referente (nome e ruolo)', 26), ('referente_fonte', 'Fonte referente', 30),
    ('referente_data', 'Referente verificato il', 14), ('followup_il', 'Follow-up il', 12),
    ('cartella', 'Cartella', 14), ('note', 'Note', 45), ('stato_aggiornato', 'Stato aggiornato', 13),
]
ORG_STATI = ['Da verificare', 'In coda', 'Riserva', 'Scelta', 'Candidata', 'Scartata']
APP_STATI = ['Pronta', 'Inviata', 'Sollecitata', 'Colloquio', 'Accettata', 'Rifiutata', 'Nessuna risposta', 'Ritirata']
APERTI = {'Pronta', 'Inviata', 'Sollecitata', 'Colloquio'}
OPPORTUNITA = ['Offerta', 'Spontanea']
CANALI = ['Email', 'Modulo web', 'Portale', 'Da verificare']
CONVENZIONE = ['Sì', 'No', 'Da verificare']
ZONE = ['Primaria', 'Secondaria', 'Fuori zona']
COLORS = {
    'Da verificare': 'F3F3F3', 'In coda': 'FFF4CC', 'Riserva': 'F7F1E3', 'Scelta': 'DCE9FB', 'Candidata': 'D5F0E1', 'Scartata': 'EDEDED',
    'Pronta': 'FFF4CC', 'Inviata': 'DCE9FB', 'Sollecitata': 'E8DDF7', 'Colloquio': 'D5F0E1', 'Accettata': 'B9E6C9',
    'Rifiutata': 'EDEDED', 'Nessuna risposta': 'EDEDED', 'Ritirata': 'EDEDED',
}
SHEETS = {'Organizzazioni': ORG_COLS, 'Candidature': APP_COLS}
DATE_KEYS = {'verificato_il', 'data_preparazione', 'data_contatto', 'referente_data', 'followup_il', 'stato_aggiornato'}

# Parole che non distinguono un'organizzazione da un'altra.
GENERIC = set(('spa s p a srl s r l srls snc sas stp sb scarl scpa coop cooperativa societa benefit soc '
               'studio legale associato associati avvocati tributario group gruppo holding italia italy '
               'the di e & and').split())


def fold(s):
    s = unicodedata.normalize('NFKD', str(s or ''))
    return ''.join(c for c in s if not unicodedata.combining(c)).lower()


def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', fold(s)).strip()


def norm_name(s):
    s = re.sub(r'\b([a-z])\.(?=[a-z]\.)', r'\1', fold(s))  # s.p.a. -> spa, s.r.l. -> srl
    s = s.replace('.', '')
    words = [w for w in norm(s).split() if w not in GENERIC]
    return ' '.join(words)


def domain(url):
    url = str(url or '').strip()
    if not url or norm(url) in ('da verificare', ''):
        return ''
    if '://' not in url:
        url = 'http://' + url
    host = urlparse(url).netloc.lower().split(':')[0]
    return host[4:] if host.startswith('www.') else host


def same_org(a, b):
    """Motivo del duplicato, o None."""
    na, nb = norm_name(a.get('nome')), norm_name(b.get('nome'))
    if na and na == nb:
        return 'stesso nome'
    da, db = domain(a.get('sito')), domain(b.get('sito'))
    if da and da == db:
        return 'stesso sito'
    if na and nb and norm(a.get('citta')) == norm(b.get('citta')) \
            and difflib.SequenceMatcher(None, na, nb).ratio() >= 0.88:
        return 'nome quasi identico nella stessa città'
    return None


def canonical(value, options):
    v = norm(value)
    for o in options:
        if norm(o) == v:
            return o
    return None


VIEW_TITLE = 'TirocinioRadar'
GREEN = '1D6B45'
FONT = 'Calibri'
CHIP_TEXT = {'In coda': '7A5B00', 'Riserva': '6B5A35', 'Scelta': '1F4F8F', 'Candidata': '1D6B45', 'Pronta': '7A5B00',
             'Inviata': '1F4F8F', 'Sollecitata': '5B3C8C', 'Colloquio': '1D6B45', 'Accettata': '14532D'}
WRAP = ('pertinenza', 'punteggio_perche', 'fonti', 'note', 'referente_fonte', 'contatto')
LINE = Border(bottom=Side(style='thin', color='E4E2DC'))


def style_sheet(ws, cols, choices):
    """Stile come la vista HTML: intestazione verde, niente griglia, stato colorato come un'etichetta,
    punteggio con barra e colore per fascia."""
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = GREEN
    ws.row_dimensions[1].height = 30
    for i, (_, header, width) in enumerate(cols, start=1):
        c = ws.cell(row=1, column=i, value=header)
        c.font = Font(name=FONT, bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor=GREEN)
        c.alignment = Alignment(vertical='center', wrap_text=True)
        ws.column_dimensions[c.column_letter].width = width
    ws.freeze_panes = 'C2'
    last = ws.cell(row=1, column=len(cols)).column_letter
    ws.auto_filter.ref = f'A1:{last}1'
    keys = [c[0] for c in cols]
    for k, opts in choices.items():
        col = ws.cell(row=1, column=keys.index(k) + 1).column_letter
        dv = DataValidation(type='list', formula1='"' + ','.join(opts) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f'{col}2:{col}2000')
    col = ws.cell(row=1, column=keys.index('stato') + 1).column_letter
    for stato, color in COLORS.items():
        ws.conditional_formatting.add(f'{col}2:{col}2000', FormulaRule(
            formula=[f'${col}2="{stato}"'], fill=PatternFill('solid', fgColor=color),
            font=Font(bold=True, color=CHIP_TEXT.get(stato, '666666'))))
    # Righe chiuse in grigio, come nella vista.
    chiusi = ','.join(f'${col}2="{s}"' for s in ('Scartata', 'Rifiutata', 'Nessuna risposta', 'Ritirata'))
    ws.conditional_formatting.add(f'A2:{last}2000', FormulaRule(formula=[f'OR({chiusi})'], font=Font(color='9A9A9A')))
    if 'punteggio' in keys:
        pc = ws.cell(row=1, column=keys.index('punteggio') + 1).column_letter
        rng = f'{pc}2:{pc}2000'
        ws.conditional_formatting.add(rng, DataBarRule(start_type='num', start_value=0, end_type='num',
                                                       end_value=100, color='7DB892', showValue=True))
        ws.conditional_formatting.add(rng, CellIsRule(operator='greaterThanOrEqual', formula=['70'],
                                                      font=Font(bold=True, color='2F7D4F')))
        ws.conditional_formatting.add(rng, CellIsRule(operator='between', formula=['50', '69'],
                                                      font=Font(bold=True, color='B08A2E')))
        ws.conditional_formatting.add(rng, CellIsRule(operator='lessThan', formula=['50'],
                                                      font=Font(bold=True, color='9A9A9A')))


def style_cell(c, k):
    c.border = LINE
    if c.hyperlink is not None:
        c.alignment = Alignment(vertical='center')
        return
    c.alignment = Alignment(vertical='center', wrap_text=k in WRAP)
    if k in ('nome', 'organizzazione'):
        c.font = Font(name=FONT, bold=True)
    elif k in ('tipo_org', 'fonti', 'verificato_il', 'stato_aggiornato'):
        c.font = Font(name=FONT, color='777777')
    else:
        c.font = Font(name=FONT)


ORG_CHOICES = {'stato': ORG_STATI, 'opportunita': OPPORTUNITA, 'canale': CANALI, 'convenzione': CONVENZIONE,
               'zona': ZONE}


def refresh_sheet(ws, cols, choices):
    """Rifà menu a tendina e colori: un tracker creato con una versione precedente prende i nuovi valori."""
    ws.data_validations.dataValidation = []
    ws.conditional_formatting = type(ws.conditional_formatting)()
    style_sheet(ws, cols, choices)
    keys = [c[0] for c in cols]
    for r in range(2, ws.max_row + 1):
        for i, k in enumerate(keys, start=1):
            style_cell(ws.cell(row=r, column=i), k)


def create():
    wb = Workbook()
    ws = wb.active
    ws.title = 'Organizzazioni'
    style_sheet(ws, ORG_COLS, ORG_CHOICES)
    ws2 = wb.create_sheet('Candidature')
    style_sheet(ws2, APP_COLS, {'stato': APP_STATI})
    return wb


def keys_of(name):
    return [c[0] for c in SHEETS[name]]


def rows(ws, name):
    keys = keys_of(name)
    data = []
    for r in range(2, ws.max_row + 1):
        vals = [ws.cell(row=r, column=i + 1).value for i in range(len(keys))]
        if any(v not in (None, '') for v in vals):
            row = {k: ('' if v is None else v) for k, v in zip(keys, vals)}
            for k in DATE_KEYS & set(row):
                if isinstance(row[k], (dt.date, dt.datetime)):
                    row[k] = (row[k].date() if isinstance(row[k], dt.datetime) else row[k]).isoformat()
            for k in ('sito', 'link_offerta', 'cartella'):
                c = ws.cell(row=r, column=keys.index(k) + 1) if k in keys else None
                if c is not None and c.hyperlink is not None and c.hyperlink.target:
                    row[k] = c.hyperlink.target
            row['_row'] = r
            data.append(row)
    return data


def write_row(ws, name, r, row):
    for i, k in enumerate(keys_of(name), start=1):
        v = row.get(k, '')
        if k == 'punteggio' and v not in ('', None):
            try:
                v = int(float(v))
            except ValueError:
                pass
        c = ws.cell(row=r, column=i, value=v if v != '' else None)
        c.hyperlink = None
        c.style = 'Normal'
        if k in ('sito', 'link_offerta') and v and str(v).startswith('http'):
            c.hyperlink = str(v)
            c.style = 'Hyperlink'
        elif k == 'cartella' and v:
            c.hyperlink = str(v).replace('\\', '/')
            c.value = 'Apri cartella'
            c.style = 'Hyperlink'
        style_cell(c, k)


def next_id(existing, prefix):
    nums = [int(m.group(1)) for r in existing for m in [re.match(prefix + r'(\d+)$', str(r.get('id', '')))] if m]
    return f'{prefix}{(max(nums) + 1) if nums else 1:04d}'


LOCK_WAIT = 60
_lock_fd = None


def lock_tracker(path):
    """Un solo processo alla volta sul tracker: i subagent di un lotto scrivono in parallelo.
    Blocco del sistema operativo su un file nella cartella temporanea: si libera da solo se il processo termina."""
    global _lock_fd
    key = hashlib.sha1(os.path.normcase(os.path.realpath(path)).encode('utf-8')).hexdigest()[:16]
    fd = os.open(os.path.join(tempfile.gettempdir(), f'tirocinioradar-{key}.lock'), os.O_RDWR | os.O_CREAT, 0o666)
    deadline = time.monotonic() + LOCK_WAIT
    while True:
        try:
            if os.name == 'nt':  # pragma: no cover
                import msvcrt
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            _lock_fd = fd
            return
        except OSError:
            if time.monotonic() > deadline:
                out({'ok': False, 'code': 'BUSY', 'error': 'Un\'altra chiamata usa il tracker da oltre 60 secondi. Riprova.'}, 6)
            time.sleep(0.1)


def save(wb, path):
    try:
        wb.save(path)
    except PermissionError:
        out({'ok': False, 'code': 'FILE_IN_USE', 'error': f'{os.path.basename(path)} è aperto in un altro programma. '
                                                         'Chiudilo in Excel e riprova.'}, 4)
    write_view(wb, path)


def write_view(wb, path):
    """Rigenera dati/tracker.html. Un errore qui non deve mai bloccare il tracker."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import vista
        return vista.write([clean(r) for r in rows(wb['Organizzazioni'], 'Organizzazioni')],
                           [clean(r) for r in rows(wb['Candidature'], 'Candidature')], path, VIEW_TITLE)
    except Exception:
        return None


def parse_sets(pairs, name):
    keys = keys_of(name)
    data = {}
    for p in pairs or []:
        if '=' not in p:
            out({'ok': False, 'error': f'--set vuole chiave=valore, ricevuto: {p}'}, 1)
        k, v = p.split('=', 1)
        k = k.strip().lower()
        if k not in keys or k == 'id':
            out({'ok': False, 'error': f'chiave sconosciuta: {k}', 'chiavi': keys}, 1)
        data[k] = v.strip()
    checks = {'stato': ORG_STATI if name == 'Organizzazioni' else APP_STATI}
    if name == 'Organizzazioni':
        checks.update({'opportunita': OPPORTUNITA, 'canale': CANALI, 'convenzione': CONVENZIONE, 'zona': ZONE})
    for k, opts in checks.items():
        if data.get(k):
            c = canonical(data[k], opts)
            if not c:
                out({'ok': False, 'error': f'valore non valido per {k}: {data[k]}', 'valori': opts}, 1)
            data[k] = c
    for k in DATE_KEYS & set(data):
        if data[k] and not re.fullmatch(r'\d{4}-\d{2}-\d{2}', data[k]):
            out({'ok': False, 'error': f'{k} deve essere una data AAAA-MM-GG, ricevuto: {data[k]}'}, 1)
    if 'punteggio' in data and data['punteggio']:
        try:
            p = int(float(data['punteggio']))
        except ValueError:
            out({'ok': False, 'error': 'punteggio deve essere un numero da 0 a 100'}, 1)
        if not 0 <= p <= 100:
            out({'ok': False, 'error': 'punteggio deve essere un numero da 0 a 100'}, 1)
        data['punteggio'] = p
    return data


def followup_days(path):
    prof = os.path.join(os.path.dirname(path), 'profilo.json')
    try:
        return int(json.load(open(prof, encoding='utf-8')).get('followup_giorni', 14))
    except Exception:
        return 14


def clean(row):
    return {k: v for k, v in row.items() if not k.startswith('_')}


def as_date(v):
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('command', choices=['org-add', 'org-update', 'org-list', 'app-add', 'app-update', 'find',
                                        'followup', 'summary', 'vista'])
    ap.add_argument('file')
    ap.add_argument('--set', action='append')
    ap.add_argument('--id')
    ap.add_argument('--org')
    ap.add_argument('--nome')
    ap.add_argument('--sito')
    ap.add_argument('--stato')
    ap.add_argument('--min', type=int)
    ap.add_argument('--top', type=int)
    ap.add_argument('--oggi')
    a = ap.parse_args(argv)

    path = os.path.abspath(a.file)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lock_tracker(path)
    wb = load_workbook(path) if os.path.exists(path) else create()
    wo, wa = wb['Organizzazioni'], wb['Candidature']
    refresh_sheet(wo, ORG_COLS, ORG_CHOICES)
    refresh_sheet(wa, APP_COLS, {'stato': APP_STATI})
    orgs, apps = rows(wo, 'Organizzazioni'), rows(wa, 'Candidature')
    today = dt.date.fromisoformat(a.oggi) if a.oggi else dt.date.today()

    if a.command == 'org-add':
        data = parse_sets(a.set, 'Organizzazioni')
        if not data.get('nome'):
            out({'ok': False, 'error': 'org-add vuole almeno nome'}, 1)
        for r in orgs:
            why = same_org(data, r)
            if why:
                out({'ok': True, 'created': False, 'duplicate': True, 'perche': why, 'row': clean(r)})
        for k in ('citta', 'sito', 'canale', 'contatto', 'convenzione'):
            data.setdefault(k, 'Da verificare' if k in ('canale', 'convenzione') else 'da verificare')
        data.setdefault('stato', 'Da verificare')
        data.setdefault('verificato_il', today.isoformat())
        data['id'] = next_id(orgs, 'O')
        write_row(wo, 'Organizzazioni', (max([x['_row'] for x in orgs]) + 1) if orgs else 2, data)
        save(wb, path)
        out({'ok': True, 'created': True, 'row': {k: data.get(k, '') for k in keys_of('Organizzazioni')}})

    if a.command == 'org-update':
        match = [r for r in orgs if str(r['id']).upper() == str(a.id or '').upper()]
        if not match:
            out({'ok': False, 'error': f'nessuna organizzazione con id {a.id}'}, 1)
        row = match[0]
        data = parse_sets(a.set, 'Organizzazioni')
        merged = dict(row, **data)
        for r in orgs:
            if r is not row and ('nome' in data or 'sito' in data):
                why = same_org(merged, r)
                if why:
                    out({'ok': False, 'error': f'diventerebbe un duplicato di {r["id"]} ({why})', 'row': clean(r)}, 1)
        row.update(data)
        write_row(wo, 'Organizzazioni', row['_row'], row)
        save(wb, path)
        out({'ok': True, 'row': clean(row)})

    if a.command == 'org-list':
        res = orgs
        if a.stato:
            s = canonical(a.stato, ORG_STATI) or a.stato
            res = [r for r in res if r.get('stato') == s]
        if a.min is not None:
            res = [r for r in res if isinstance(r.get('punteggio'), (int, float)) and r['punteggio'] >= a.min]
        res = sorted(res, key=lambda r: -(r['punteggio'] if isinstance(r.get('punteggio'), (int, float)) else -1))
        if a.top:
            res = res[:a.top]
        out({'ok': True, 'count': len(res), 'rows': [clean(r) for r in res]})

    if a.command == 'app-add':
        org = [r for r in orgs if str(r['id']).upper() == str(a.org or '').upper()]
        if not org:
            out({'ok': False, 'error': f'nessuna organizzazione con id {a.org}'}, 1)
        org = org[0]
        for r in apps:
            if str(r['org_id']).upper() == org['id'].upper() and r.get('stato') in APERTI:
                out({'ok': True, 'created': False, 'duplicate': True,
                     'perche': 'c\'è già una candidatura aperta per questa organizzazione', 'row': clean(r)})
        data = parse_sets(a.set, 'Candidature')
        data.update({'org_id': org['id'], 'organizzazione': org['nome']})
        data.setdefault('stato', 'Pronta')
        data.setdefault('data_preparazione', today.isoformat())
        data.setdefault('stato_aggiornato', today.isoformat())
        data['id'] = next_id(apps, 'C')
        write_row(wa, 'Candidature', (max([x['_row'] for x in apps]) + 1) if apps else 2, data)
        org['stato'] = 'Candidata'
        write_row(wo, 'Organizzazioni', org['_row'], org)
        save(wb, path)
        out({'ok': True, 'created': True, 'row': {k: data.get(k, '') for k in keys_of('Candidature')}})

    if a.command == 'app-update':
        match = [r for r in apps if str(r['id']).upper() == str(a.id or '').upper()]
        if not match:
            out({'ok': False, 'error': f'nessuna candidatura con id {a.id}'}, 1)
        row = match[0]
        data = parse_sets(a.set, 'Candidature')
        if 'stato' in data and data['stato'] != row.get('stato'):
            data.setdefault('stato_aggiornato', today.isoformat())
        row.update(data)
        if row.get('stato') in ('Inviata', 'Sollecitata') and 'followup_il' not in data \
                and ('stato' in data or 'data_contatto' in data):
            # il sollecito fa ripartire il conto da oggi; l'invio dalla data di contatto
            if row['stato'] == 'Sollecitata' and 'stato' in data:
                base = today
            else:
                base = as_date(row.get('data_contatto')) or today
                row['data_contatto'] = base.isoformat()
            row['followup_il'] = (base + dt.timedelta(days=followup_days(path))).isoformat()
        if row.get('stato') not in APERTI and 'stato' in data:
            row['followup_il'] = ''
        write_row(wa, 'Candidature', row['_row'], row)
        save(wb, path)
        out({'ok': True, 'row': clean(row)})

    if a.command == 'find':
        probe = {'nome': a.nome or '', 'sito': a.sito or '', 'citta': ''}
        res = [dict(clean(r), perche=same_org(probe, r) or 'nome simile') for r in orgs
               if same_org(probe, r) or (a.nome and norm_name(a.nome) and norm_name(a.nome) in norm_name(r['nome']))]
        out({'ok': True, 'count': len(res), 'rows': res})

    if a.command == 'followup':
        due = [clean(r) for r in apps if r.get('stato') in ('Inviata', 'Sollecitata')
               and as_date(r.get('followup_il')) and as_date(r['followup_il']) <= today]
        soon = [clean(r) for r in apps if r.get('stato') in ('Inviata', 'Sollecitata')
                and as_date(r.get('followup_il')) and today < as_date(r['followup_il']) <= today + dt.timedelta(days=7)]
        out({'ok': True, 'oggi': today.isoformat(), 'scaduti': sorted(due, key=lambda r: r['followup_il']),
             'entro_7_giorni': sorted(soon, key=lambda r: r['followup_il'])})

    if a.command == 'summary':
        by = lambda rs, opts: {s: n for s in opts for n in [sum(1 for r in rs if r.get('stato') == s)] if n}
        out({'ok': True, 'organizzazioni': len(orgs), 'organizzazioni_per_stato': by(orgs, ORG_STATI),
             'in_coda': len([r for r in orgs if r.get('stato') == 'In coda']),
             'candidature': len(apps), 'candidature_per_stato': by(apps, APP_STATI)})

    if a.command == 'vista':
        save(wb, path)  # applica anche lo stile nuovo alle righe già presenti
        out({'ok': True, 'vista': write_view(wb, path)})


if __name__ == '__main__':
    main()
