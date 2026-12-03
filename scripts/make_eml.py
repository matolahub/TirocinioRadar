#!/usr/bin/env python3
"""Trasforma una bozza controllata (email.txt) in un file .eml con il CV allegato, da aprire in Outlook.

Uso:
  python scripts/make_eml.py email.txt --profilo dati/profilo.json --allegato CV.pdf --out bozza.eml

Il file ha l'intestazione X-Unsent: 1, che chiede al programma di posta di aprirlo come messaggio
da inviare. Non invia niente: nessuna connessione di rete.
Se "A:" non è un indirizzo email (modulo web, da verificare), il destinatario resta vuoto.
"""
import argparse
import json
import os
import re
import sys
from email.message import EmailMessage
from email.utils import formataddr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_email  # noqa: E402


def build(text, nome, mittente, allegato=None):
    meta, body = check_email.parse(text)
    msg = EmailMessage()
    msg['X-Unsent'] = '1'
    msg['From'] = formataddr((nome, mittente)) if mittente else nome
    dest = meta.get('a', '')
    if re.fullmatch(r'[\w.+-]+@[\w-]+(\.[\w-]+)+', dest):
        msg['To'] = dest
    msg['Subject'] = meta.get('oggetto', '')
    msg.set_content(body + '\n')
    if allegato:
        with open(allegato, 'rb') as f:
            msg.add_attachment(f.read(), maintype='application', subtype='pdf', filename=os.path.basename(allegato))
    return msg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('bozza')
    ap.add_argument('--profilo', required=True)
    ap.add_argument('--allegato')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    for p in [a.bozza, a.profilo] + ([a.allegato] if a.allegato else []):
        if not os.path.isfile(p):
            print(json.dumps({'ok': False, 'error': f'file non trovato: {p}'}, ensure_ascii=False))
            return 1
    prof = json.load(open(a.profilo, encoding='utf-8'))
    msg = build(open(a.bozza, encoding='utf-8').read(), prof.get('nome', ''), prof.get('email', ''), a.allegato)
    with open(a.out, 'wb') as f:
        f.write(bytes(msg))
    print(json.dumps({'ok': True, 'eml': os.path.abspath(a.out), 'a': msg.get('To', ''),
                      'oggetto': msg['Subject'], 'allegato': bool(a.allegato)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
