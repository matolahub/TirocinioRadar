"""Lettura del formato Markdown dei CV di TirocinioRadar (dati/cv-master.md e i CV adattati).

Formato:
  # Nome
  chiave: valore            (titolo, sottotitolo, email, linkedin, ...)
  ## Sezione
  testo libero              (Profilo, Nota)
  ### Titolo | Date         (una voce di Esperienza o Istruzione)
  Luogo                     (prima riga di testo sotto la voce)
  - punto elenco
I commenti HTML <!-- ... --> vengono ignorati.
"""
import re


def parse(text):
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    cv = {'name': '', 'meta': {}, 'sections': []}
    sec = None
    entry = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith('### '):
            if sec is None:
                sec = {'title': '', 'text': [], 'items': [], 'entries': []}
                cv['sections'].append(sec)
            head = line[4:].strip()
            title, _, dates = head.partition('|')
            entry = {'title': title.strip(), 'dates': dates.strip(), 'place': '', 'bullets': []}
            sec['entries'].append(entry)
        elif line.startswith('## '):
            sec = {'title': line[3:].strip(), 'text': [], 'items': [], 'entries': []}
            cv['sections'].append(sec)
            entry = None
        elif line.startswith('# '):
            cv['name'] = line[2:].strip()
        elif re.match(r'\s*[-*•]\s+', line):
            item = re.sub(r'^\s*[-*•]\s+', '', line).strip()
            if entry is not None:
                entry['bullets'].append(item)
            elif sec is not None:
                sec['items'].append(item)
        elif sec is None and re.match(r'^[a-z_]+:\s', line):
            k, v = line.split(':', 1)
            cv['meta'][k.strip()] = v.strip()
        elif entry is not None and not entry['place'] and not entry['bullets']:
            entry['place'] = line.strip()
        elif sec is not None:
            sec['text'].append(line.strip())
    return cv


def read(path):
    with open(path, encoding='utf-8') as f:
        return parse(f.read())


def plain_text(cv):
    """Tutto il testo del CV, come lo leggerebbe un selezionatore."""
    out = [cv['name']] + list(cv['meta'].values())
    for s in cv['sections']:
        out.append(s['title'])
        out += s['text'] + s['items']
        for e in s['entries']:
            out += [e['title'], e['dates'], e['place']] + e['bullets']
    return '\n'.join(x for x in out if x)


def section(cv, title):
    for s in cv['sections']:
        if s['title'].lower() == title.lower():
            return s
    return None
