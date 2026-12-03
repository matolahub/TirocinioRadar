#!/usr/bin/env python3
"""Controlla una bozza di email di candidatura: stile, fatti e motivo concreto.

Uso:
  python scripts/check_email.py BOZZA.txt --master dati/cv-master.md --profilo dati/profilo.json
         --scheda candidature/<cartella>/scheda.md --org "Nome organizzazione"
         --motivo "parola chiave del motivo" [--motivo ...] [--allow "Nome referente" ...]
         [--min-parole 80 --max-parole 230]     (per un sollecito: --min-parole 30 --max-parole 120)

BOZZA.txt:
  A: indirizzo@esempio.it        (oppure "A: modulo web" / "A: da verificare")
  Oggetto: ...
  <riga vuota>
  corpo dell'email, firma compresa

fix: manca A o Oggetto, elenchi puntati o numerati, formattazione Markdown, segnaposto, frasi vietate,
     trattini lunghi, caratteri invisibili, emoji, esami universitari ed esperienze passate dal CV (se stile_email.cita_cv è false), lunghezza fuori dai limiti (80-230 parole), organizzazione non
     nominata, motivo concreto assente (nessuna delle parole --motivo nel corpo), firma senza il nome.
review: frasi sospette, frasi oltre 35 parole, punti esclamativi, numeri o termini che non vengono da
        CV master, profilo o scheda dell'organizzazione.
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

# Formule da lettera standard o da testo generato: vietate.
VIETATE = [
    'mi permetto di', 'con la presente', "colgo l'occasione", 'in continua evoluzione', 'realtà dinamica',
    'ambiente dinamico', 'dinamico e stimolante', 'sfida stimolante', 'appassionat', 'proattiv', 'team player',
    'problem solving', 'fortemente motivat', 'forte motivazione', "non vedo l'ora", 'sarei entusiasta',
    'valore aggiunto', 'mettermi in gioco', 'a 360 gradi', 'sinergi', 'leader nel settore', "all'avanguardia",
    'in attesa di un vostro cortese riscontro', 'in attesa di un suo cortese riscontro', 'porgo distinti saluti',
    'spero che questa email', 'spero che questo messaggio', 'vorrei esprimere', 'desidero esprimere',
    'crocevia', 'nel panorama', 'il panorama', 'nel mondo di oggi', 'nell’era', "nell'era", 'al giorno d’oggi',
    "al giorno d'oggi", 'sono una persona', 'curioso e motivato', 'motivato e curioso', 'ho il piacere di',
    'le scrivo per esprimere', 'vi scrivo per esprimere', 'opportunità unica', 'straordinari', 'impareggiabil',
]
# Esperienze passate: nell'email non servono, stanno nel CV allegato (profilo "stile_email.cita_cv": false).
# Le frasi generiche sono qui; ruoli e organizzazioni delle tue voci arrivano dal CV master (vedi passate_dal_cv).
PASSATE_GENERICHE = [r'durante (?:un|il mio|lo) (?:tirocinio|stage)', r'ho lavorato', r'esperienza lavorativa',
                     r'nel mio precedente', r'nella mia precedente']
# Parole spesso gonfiate: da guardare, non sempre sbagliate.
SOSPETTE = [
    'fondamentale', 'cruciale', 'imprescindibile', 'entusiasm', 'eccellenza', 'ponte tra', 'intersezione',
    'a cavallo tra', 'approfondire ulteriormente', 'rimango a disposizione per qualsiasi', 'know-how',
    'arricchente', 'stimolante', 'concreto contributo', 'contribuire attivamente', 'profondamente',
    'una realtà come', 'contesto particolarmente interessante', 'particolarmente interessante',
]
EMOJI = re.compile('[\U0001F300-\U0001FAFF☀-➿]')
INVISIBLE = re.compile('[​‌‍⁠﻿­]')


def parse(text):
    head, _, body = text.partition('\n\n')
    meta = {}
    for line in head.splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            meta[factcheck.fold(k.strip())] = v.strip()
    return meta, body.strip()


def passate_dal_cv(master_text):
    """Ruoli e organizzazioni delle voci di Esperienza del CV master (senza la città)."""
    cv = cvparse.parse(master_text)
    out = []
    for s in cv['sections']:
        if 'esperienz' not in factcheck.fold(s['title']):
            continue
        for e in s['entries']:
            title = re.sub(r'\(.*?\)', '', e['title']).strip()
            org = e['place'].split(',')[0].strip()
            out += [x for x in (title, org) if len(x) >= 4]
    return out


def check(text, known_texts, org, motivi, name, allow=(), min_words=80, max_words=230, passate=None):
    """passate: None = nessun controllo sulle esperienze; una lista = vanno tolte dal corpo."""
    meta, body = parse(text)
    fix, review = [], []
    low = factcheck.fold(body)

    if not meta.get('a'):
        fix.append('Manca la riga "A:" con il destinatario (o "A: modulo web", "A: da verificare").')
    if not meta.get('oggetto'):
        fix.append('Manca la riga "Oggetto:".')
    if re.search(r'^\s*([-*•]|\d+[.)])\s+', body, re.M):
        fix.append('Elenco puntato o numerato nel corpo: scrivilo come testo continuo.')
    if re.search(r'\*\*|__|^#+\s', body, re.M):
        fix.append('Formattazione Markdown nel corpo (** o #): togliila.')
    ph = sorted(set(m.group(0) for m in factcheck.PLACEHOLDER.finditer(text)))
    if ph:
        fix.append('Segnaposto rimasti: ' + ', '.join(ph))
    hit = [p for p in VIETATE if factcheck.fold(p) in low]
    if hit:
        fix.append('Frasi fatte da togliere: ' + ', '.join(hit))
    if passate is not None:
        if re.search(r'\besam[ei]\b', low):
            fix.append('Esami universitari citati nel corpo: toglili (nelle email non interessano, stanno nel CV).')
        pat = re.compile(r'\b(?:' + '|'.join(PASSATE_GENERICHE + [re.escape(factcheck.fold(x)) for x in passate]) + r')\b')
        hit = pat.search(low)
        if hit:
            fix.append('Esperienze passate citate nel corpo (' + hit.group(0) + '): toglile, le leggono nel CV allegato.')
    if '—' in body or re.search(r'\s–\s', body):
        fix.append('Trattino lungo (— o –) nel corpo: usa virgole, punti o parentesi.')
    if INVISIBLE.search(text):
        fix.append('Caratteri invisibili nel testo: toglili.')
    if EMOJI.search(text):
        fix.append('Emoji nel testo: toglile.')
    words = len(re.findall(r'\w+', body))
    if words < min_words or words > max_words:
        fix.append(f'Il corpo ha {words} parole: deve stare tra {min_words} e {max_words}.')
    if org and factcheck.fold(org) not in low:
        fix.append(f'L\'organizzazione ("{org}") non è nominata nel corpo.')
    if motivi and not any(factcheck.fold(m) in low for m in motivi):
        fix.append('Manca il motivo concreto per scrivere proprio a loro: nessuna di queste parole è nel corpo: '
                   + ', '.join(motivi))
    if name:
        last = factcheck.fold(body[-200:])
        if factcheck.fold(name.split()[-1]) not in last:
            fix.append('La firma in fondo non contiene il tuo nome.')

    sus = [p for p in SOSPETTE if factcheck.fold(p) in low]
    if sus:
        review.append('Parole da pesare (spesso suonano gonfiate): ' + ', '.join(sus))
    for s in re.split(r'(?<=[.!?])\s+', body):
        n = len(re.findall(r'\w+', s))
        if n > 35:
            review.append(f'Frase di {n} parole, meglio spezzarla: "{s[:80]}..."')
    if '!' in body:
        review.append('Punto esclamativo nel corpo: di solito in una candidatura è meglio evitarlo.')
    facts = factcheck.compare(body, known_texts, allow)
    if facts['new_numbers']:
        review.append('Numeri che non vengono da CV, profilo o scheda: ' + ', '.join(facts['new_numbers']))
    if facts['new_terms']:
        review.append('Termini che non vengono da CV, profilo o scheda: ' + ', '.join(facts['new_terms'])
                      + '. Un fatto sull\'organizzazione deve stare nella scheda con la sua fonte; una tua competenza deve stare nel CV.')
    return {'ok': not fix and not review, 'words': words, 'fix': fix, 'review': review}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('bozza')
    ap.add_argument('--master', required=True)
    ap.add_argument('--profilo')
    ap.add_argument('--scheda')
    ap.add_argument('--org', required=True)
    ap.add_argument('--motivo', action='append', default=[])
    ap.add_argument('--allow', action='append', default=[])
    ap.add_argument('--min-parole', type=int, default=80)
    ap.add_argument('--max-parole', type=int, default=230)
    a = ap.parse_args()
    files = [a.bozza, a.master] + [p for p in (a.profilo, a.scheda) if p]
    for p in files:
        if not os.path.isfile(p):
            print(json.dumps({'ok': False, 'error': f'file non trovato: {p}'}, ensure_ascii=False))
            return 1
    read = lambda p: open(p, encoding='utf-8').read()
    name, cita_cv = '', False
    if a.profilo:
        prof = json.load(open(a.profilo, encoding='utf-8'))
        name = prof.get('nome', '')
        cita_cv = bool((prof.get('stile_email') or {}).get('cita_cv', False))
    known = [read(p) for p in files[1:]]
    passate = None if cita_cv else passate_dal_cv(read(a.master))
    res = check(read(a.bozza), known, a.org, a.motivo, name, [a.org] + a.allow, a.min_parole, a.max_parole, passate)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0 if res['ok'] else 2


if __name__ == '__main__':
    sys.exit(main())
