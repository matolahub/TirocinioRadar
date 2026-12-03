#!/usr/bin/env python3
"""Estrae il testo dal tuo CV (PDF, DOCX, Markdown o testo) per costruire dati/cv-master.md.

Uso:
  python3 scripts/estrai_cv.py CV.pdf --out dati/cv-originale.txt

Il testo estratto è la fonte da cui nasce il CV master: check_master.py lo usa per segnalare ogni fatto
del master che non compare qui. Non usa la rete. Stampa JSON.
Exit: 0 ok, 1 file mancante o formato non letto, 2 testo vuoto (per esempio un PDF scansionato).
"""
import argparse
import json
import os
import re
import sys
import zipfile
from xml.etree import ElementTree

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def from_pdf(path):
    from pypdf import PdfReader
    reader = PdfReader(path)
    return '\n'.join(p.extract_text() or '' for p in reader.pages)


def from_docx(path):
    with zipfile.ZipFile(path) as z:
        root = ElementTree.fromstring(z.read('word/document.xml'))
    lines = []
    for p in root.iter(W + 'p'):
        parts = []
        for node in p.iter():
            if node.tag == W + 't' and node.text:
                parts.append(node.text)
            elif node.tag == W + 'tab':
                parts.append('\t')
            elif node.tag == W + 'br':
                parts.append('\n')
        lines.append(''.join(parts))
    return '\n'.join(lines)


def extract(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == '.pdf':
        return from_pdf(path)
    if ext == '.docx':
        return from_docx(path)
    if ext in ('.md', '.txt', '.markdown'):
        return open(path, encoding='utf-8').read()
    raise ValueError(f'formato non supportato: {ext} (usa PDF, DOCX, MD o TXT; un .doc va salvato come .docx)')


def tidy(text):
    text = text.replace('\r\n', '\n').replace('\xa0', ' ')
    text = re.sub(r'[ \t]+\n', '\n', text)
    return re.sub(r'\n{3,}', '\n\n', text).strip() + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cv')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    if not os.path.isfile(a.cv):
        print(json.dumps({'ok': False, 'error': f'file non trovato: {a.cv}'}, ensure_ascii=False))
        return 1
    try:
        text = tidy(extract(a.cv))
    except Exception as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}, ensure_ascii=False))
        return 1
    words = len(re.findall(r'\w+', text))
    if words < 30:
        print(json.dumps({'ok': False, 'words': words, 'error': 'testo quasi vuoto: il PDF è forse una scansione. '
                          'Esporta il CV da Word o Google Docs, oppure incollalo in un file .txt.'}, ensure_ascii=False))
        return 2
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as f:
        f.write(text)
    print(json.dumps({'ok': True, 'out': os.path.abspath(a.out), 'words': words}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
