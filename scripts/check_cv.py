#!/usr/bin/env python3
"""Controlla un CV adattato contro il CV master: nessuna competenza o esperienza nuova.

Uso:
  python scripts/check_cv.py ADATTATO.md --master dati/cv-master.md [--allow "Nome organizzazione" ...] [--pdf CV.pdf]

Solo il master conta come fonte: profilo.json contiene preferenze (per esempio gli ambiti di ricerca),
non competenze, quindi non può giustificare niente nel CV.

Controlli:
  fix (da correggere prima di usare il CV)
    - una voce (### Titolo | Date) che nel master non c'è, o con date cambiate
    - un elemento di Aree di interesse, Competenze, Informatica o Lingue che nel master non c'è
    - contatti persi (email, LinkedIn) o cambiati
    - segnaposto rimasti ([...], TODO, XXX)
    - nota sul trattamento dei dati tolta
    - il PDF (con --pdf) supera una pagina o non ha testo leggibile
  review (da guardare: va bene solo se è una riformulazione onesta del master)
    - numeri o termini che il master non contiene
    - un punto elenco che non somiglia a nessun punto della stessa voce nel master
Stampa un oggetto JSON. Exit: 0 tutto a posto, 2 qualcosa da correggere o rivedere, 1 errore di input.
"""
import argparse
import difflib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cvparse  # noqa: E402
import factcheck  # noqa: E402

LIST_SECTIONS = ('Aree di interesse', 'Competenze', 'Informatica', 'Lingue', 'Disponibilità')


def key(s):
    return ' '.join(factcheck.fold(s).replace('–', '-').replace('—', '-').split())


def check(tailored_text, master_text, allow=(), pdf=None):
    t = cvparse.parse(tailored_text)
    m = cvparse.parse(master_text)
    fix, review = [], []

    m_entries = {}
    for s in m['sections']:
        for e in s['entries']:
            m_entries[key(e['title'])] = e
    for s in t['sections']:
        for e in s['entries']:
            me = m_entries.get(key(e['title']))
            if me is None:
                fix.append(f'Voce non presente nel master: "{e["title"]}". Si possono solo togliere o riordinare le voci.')
                continue
            if key(e['dates']) != key(me['dates']):
                fix.append(f'Date cambiate per "{e["title"]}": "{e["dates"]}" (master: "{me["dates"]}").')
            if e['place'] and key(e['place']) != key(me['place']):
                fix.append(f'Luogo cambiato per "{e["title"]}": "{e["place"]}" (master: "{me["place"]}").')
            for b in e['bullets']:
                best = max((difflib.SequenceMatcher(None, key(b), key(x)).ratio() for x in me['bullets']), default=0)
                if best < 0.45:
                    review.append(f'Punto senza fonte evidente in "{e["title"]}": "{b}". Deve dire la stessa cosa di un punto del master.')

    for name in LIST_SECTIONS:
        ts, ms = cvparse.section(t, name), cvparse.section(m, name)
        if not ts:
            continue
        allowed = {key(x) for x in (ms['items'] if ms else [])}
        for item in ts['items']:
            if key(item) not in allowed:
                fix.append(f'"{item}" in {name} non è nel master. Qui si possono solo scegliere e riordinare gli elementi.')

    for k in ('email', 'linkedin'):
        if m['meta'].get(k) and key(t['meta'].get(k, '')) != key(m['meta'][k]):
            fix.append(f'Contatto {k} perso o cambiato: deve restare "{m["meta"][k]}".')

    ms, ts = cvparse.section(m, 'Nota'), cvparse.section(t, 'Nota')
    if ms and (not ts or key(' '.join(ts['text'])) != key(' '.join(ms['text']))):
        fix.append('La nota sul trattamento dei dati personali manca o è cambiata: copiala identica dal master.')

    facts = factcheck.compare(cvparse.plain_text(t), [cvparse.plain_text(m)], allow)
    if facts['placeholders']:
        fix.append('Segnaposto rimasti: ' + ', '.join(facts['placeholders']))
    if facts['new_numbers']:
        review.append('Numeri non presenti nel master: ' + ', '.join(facts['new_numbers']))
    if facts['new_terms']:
        review.append('Termini non presenti nel master: ' + ', '.join(facts['new_terms'])
                      + '. Restano solo se riformulano qualcosa che c\'è già; una competenza nuova va tolta.')

    pages = None
    if pdf:
        try:
            from pypdf import PdfReader
            reader = PdfReader(pdf)
            pages = len(reader.pages)
            text = '\n'.join(p.extract_text() or '' for p in reader.pages)
            if pages != 1:
                fix.append(f'Il PDF ha {pages} pagine: deve stare in una.')
            if t['name'] and key(t['name']) not in key(text):
                fix.append('Il nome non si legge nel testo del PDF: il file non sarebbe leggibile dai sistemi di selezione.')
        except Exception as exc:  # pypdf assente o file illeggibile
            review.append(f'PDF non controllato: {exc}')

    return {'ok': not fix and not review, 'fix': fix, 'review': review, 'pages': pages}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('tailored')
    ap.add_argument('--master', required=True)
    ap.add_argument('--allow', action='append', default=[])
    ap.add_argument('--pdf')
    a = ap.parse_args()
    for p in [a.tailored, a.master] + ([a.pdf] if a.pdf else []):
        if not os.path.isfile(p):
            print(json.dumps({'ok': False, 'error': f'file non trovato: {p}'}, ensure_ascii=False))
            return 1
    read = lambda p: open(p, encoding='utf-8').read()
    res = check(read(a.tailored), read(a.master), a.allow, a.pdf)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0 if res['ok'] else 2


if __name__ == '__main__':
    sys.exit(main())
