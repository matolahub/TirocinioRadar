#!/usr/bin/env python3
"""Controlla dati/cv-master.md appena costruito dal tuo CV: formato giusto e nessun fatto aggiunto.

Uso:
  python3 scripts/check_master.py dati/cv-master.md --originale dati/cv-originale.txt [--risposte dati/risposte.md]

--risposte: le risposte che hai dato a voce durante la configurazione (salvate in un file), anche loro fonte valida.

fix:    manca il nome (# Nome) o l'email; nessuna voce di Esperienza o Istruzione; voci senza date; segnaposto rimasti.
review: numeri o termini che non compaiono nel CV originale né nelle risposte (da confermare con la persona).
Stampa JSON. Exit: 0 tutto a posto, 2 qualcosa da correggere o rivedere, 1 errore di input.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cvparse  # noqa: E402
import factcheck  # noqa: E402


def check(master_text, sources):
    cv = cvparse.parse(master_text)
    fix, review = [], []
    if not cv['name']:
        fix.append('Manca la riga "# Nome Cognome" in cima.')
    if not cv['meta'].get('email'):
        fix.append('Manca la riga "email: ..." sotto il nome.')
    entries = [e for s in cv['sections'] for e in s['entries']]
    if not entries:
        fix.append('Nessuna voce "### Titolo | Date": Esperienza e Istruzione vanno scritte come voci.')
    for e in entries:
        if not e['dates']:
            fix.append(f'La voce "{e["title"]}" non ha date: scrivi "### Titolo | date" (o "| da verificare").')
    facts = factcheck.compare(cvparse.plain_text(cv), sources)
    if facts['placeholders']:
        fix.append('Segnaposto rimasti: ' + ', '.join(facts['placeholders']))
    if facts['new_numbers']:
        review.append('Numeri che non sono nel CV originale: ' + ', '.join(facts['new_numbers']))
    if facts['new_terms']:
        review.append('Termini che non sono nel CV originale: ' + ', '.join(facts['new_terms'])
                      + '. Restano solo se la persona li conferma (allora vanno nelle risposte).')
    # Liste e voci: ogni parola (anche a inizio riga, che factcheck non considera) deve venire dalle fonti.
    src = factcheck.fold('\n'.join(sources))
    missing = []
    for s in cv['sections']:
        lines = s['items'] + [x for e in s['entries'] for x in (e['title'], e['place'])]
        for line in lines:
            for w in re.findall(r'[A-Za-zÀ-ÿ][\w+#.-]*[\w+#]', line):
                if len(w) >= 4 and factcheck.fold(w) not in src and w not in missing:
                    missing.append(w)
    if missing:
        review.append('Parole di liste o voci che non sono nel CV originale: ' + ', '.join(missing))
    return {'ok': not fix and not review, 'fix': fix, 'review': review,
            'voci': len(entries), 'sezioni': [s['title'] for s in cv['sections']]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('master')
    ap.add_argument('--originale', required=True)
    ap.add_argument('--risposte')
    a = ap.parse_args()
    files = [a.master, a.originale] + ([a.risposte] if a.risposte else [])
    for p in files:
        if not os.path.isfile(p):
            print(json.dumps({'ok': False, 'error': f'file non trovato: {p}'}, ensure_ascii=False))
            return 1
    read = lambda p: open(p, encoding='utf-8').read()
    res = check(read(a.master), [read(p) for p in files[1:]])
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0 if res['ok'] else 2


if __name__ == '__main__':
    sys.exit(main())
