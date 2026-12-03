"""Controllo dei fatti: cosa compare in un testo che non c'è nelle fonti (CV master, profilo, scheda).

Adattato da check_resume.py di AutoInternshipClaude
(https://github.com/pqthangv/AutoInternshipClaude), con le euristiche portate all'italiano
(mesi, maiuscole a inizio frase, telefoni con prefisso +39, citazioni normative).

Copyright (c) 2026 Thang Phung
Licenza MIT: il testo completo è in THIRD_PARTY_NOTICES.md.
"""
import re
import unicodedata

NUM = re.compile(r'(?<![\w.,/])[€$£]?\d[\d.,]*(?:\s?%|\+)?(?![\w])')
TERM = re.compile(r'[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9’\']*(?:[.+#/\-][A-Za-zÀ-ÿ0-9+#]+)*[+#]*')
MONTHS = set(('gen feb mar apr mag giu lug ago set ott nov dic gennaio febbraio marzo aprile maggio giugno '
              'luglio agosto settembre ottobre novembre dicembre').split())
# Parole con la maiuscola che non sono fatti nuovi: saluti, formule, pronomi di cortesia.
COMMON = set(('gentile gentili spettabile buongiorno buonasera cordiali saluti distinti grazie oggetto egregio '
              'egregia dott dott.ssa avv ing prof lei la le sua suo suoi sue vostra vostro voi '
              'cv curriculum allegato in').split())
PLACEHOLDER = re.compile(r'\[(?:[^\]]{0,40})\]|\bTODO\b|\bTBD\b|\bXXX+\b|lorem ipsum|<[a-z _]+>|\{[a-z_]+\}', re.I)


def fold(s):
    s = unicodedata.normalize('NFKD', s.replace('’', "'"))
    return ''.join(c for c in s if not unicodedata.combining(c)).lower()


def norm_num(s):
    s = s.strip().rstrip('.,').lstrip('€$£')
    return re.sub(r'\s', '', s).lower()


def numbers(text):
    return {norm_num(m.group(0)) for m in NUM.finditer(text)} - {''}


def is_termlike(tok, prev):
    low = fold(tok)
    if len(tok) < 2 or low in MONTHS or low in COMMON:
        return False
    if re.search(r'[0-9+#.]', tok[1:]) and re.search(r'[A-Za-z]', tok):  # NIS2, ISO/IEC, Node.js
        return True
    if re.search(r'[a-z][A-Z]', tok) or (tok.isupper() and len(tok) >= 2):  # JavaScript, GDPR, DPO
        return True
    return tok[0].isupper() and prev is not None and prev[:1].islower()  # nome proprio a metà frase


def terms(text):
    found = {}
    for line in text.splitlines():
        prev, prev_end = None, 0
        for m in TERM.finditer(line):
            tok = m.group(0).rstrip('.-/’\'')
            gap = line[prev_end:m.start()]
            starts = prev is None or re.search(r'[.!?:;(\[\n«"]', gap)
            if is_termlike(tok, None if starts else prev):
                found.setdefault(fold(tok), tok)
            prev, prev_end = tok, m.start() + len(tok)
    return found


def contacts(text):
    found = set(re.findall(r'[\w.+-]+@[\w-]+\.[\w.]+', text))
    found |= set(re.findall(r'(?:https?://)?(?:www\.)?linkedin\.com/in/[\w-]+', text))
    found |= set(re.findall(r'(?:\+39[\s.]?)?3\d{2}[\s.]?\d{3}[\s.]?\d{3,4}', text))
    return {re.sub(r'^(https?://)?(www\.)?', '', c.lower()).rstrip('/') for c in found}


def compare(candidate, known_texts, allow=()):
    """new_numbers, new_terms, placeholders: tutto ciò che va guardato prima di usare il testo."""
    known = '\n'.join(known_texts) + '\n' + '\n'.join(allow)
    known_flat = fold(re.sub(r'\s+', ' ', known))
    known_nums = numbers(known)
    # Indirizzi web ed email non sono affermazioni: i contatti si controllano a parte.
    candidate = re.sub(r'(?:https?://|www\.)\S+|[\w.+-]+@[\w-]+\.[\w.]+|\b[\w-]+\.(?:com|it|eu|org|net)/\S*', ' ', candidate)

    def known_word(k):
        return re.search(r'(?<![a-z])' + re.escape(k) + r'(?![a-z0-9])', known_flat) is not None

    new_numbers = sorted(n for n in numbers(candidate) - known_nums
                         if not re.fullmatch(r'\d', n) and not known_word(n))
    new_terms = sorted(t for k, t in terms(candidate).items() if not known_word(k))
    placeholders = sorted(set(m.group(0) for m in PLACEHOLDER.finditer(candidate)))
    return {'new_numbers': new_numbers, 'new_terms': new_terms, 'placeholders': placeholders}
