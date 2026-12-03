#!/usr/bin/env python3
"""Dice se robots.txt di un sito consente di leggere una pagina, prima di aprirla.

Uso:
  python scripts/robots.py URL [URL ...]

Per ogni URL legge https://<sito>/robots.txt e controlla le regole per "*" e per "ClaudeBot".
Se robots.txt non esiste (404) la lettura è consentita; se non si riesce a leggerlo (errore di rete,
401/403) la risposta è "incerto": in quel caso non aprire la pagina e usa altre fonti.
Stampa JSON con allowed: true, false o null (incerto).
"""
import json
import ssl
import sys
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urlparse

AGENTS = ('ClaudeBot', '*')


def ssl_context():
    try:  # Python di python.org su macOS non vede i certificati di sistema: certifi li fornisce
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def check(url, timeout=10):
    if '://' not in url:
        url = 'https://' + url
    p = urlparse(url)
    robots = f'{p.scheme}://{p.netloc}/robots.txt'
    req = urllib.request.Request(robots, headers={'User-Agent': 'TirocinioRadar/1.0 (uso personale)'})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl_context()) as r:
            lines = r.read().decode('utf-8', 'replace').splitlines()
    except urllib.error.HTTPError as e:
        if 400 <= e.code < 500 and e.code not in (401, 403):
            return {'url': url, 'allowed': True, 'perche': f'robots.txt assente ({e.code})'}
        return {'url': url, 'allowed': None, 'perche': f'robots.txt non leggibile ({e.code})'}
    except Exception as e:  # rete, certificati, timeout
        return {'url': url, 'allowed': None, 'perche': f'robots.txt non raggiungibile: {e.__class__.__name__}'}
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(lines)
    ok = all(rp.can_fetch(a, url) for a in AGENTS)
    return {'url': url, 'allowed': ok, 'perche': 'consentito da robots.txt' if ok else 'vietato da robots.txt'}


def main():
    urls = sys.argv[1:]
    if not urls:
        print(json.dumps({'ok': False, 'error': 'uso: robots.py URL [URL ...]'}))
        return 1
    print(json.dumps({'ok': True, 'risultati': [check(u) for u in urls]}, indent=1, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
