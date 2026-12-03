"""Deduplicazione e follow-up del tracker."""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import tracker  # noqa: E402

SCRIPT = os.path.join(ROOT, 'scripts', 'tracker.py')


def run(path, *args):
    r = subprocess.run([sys.executable, SCRIPT, args[0], str(path), *args[1:]], capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


@pytest.fixture
def xlsx(tmp_path):
    return tmp_path / 'tracker.xlsx'


@pytest.mark.parametrize('a,b', [
    ('Rossi & Partners S.r.l.', 'Rossi & Partners srl'),
    ('Studio Legale Bianchi', 'Bianchi Studio Legale Associato'),
    ('ACME S.p.A.', 'Acme SpA'),
    ('Società Benefit Verdi', 'Verdi'),
    ('Città Digitale', 'Citta digitale'),
])
def test_norm_name_same(a, b):
    assert tracker.norm_name(a) == tracker.norm_name(b)


def test_norm_name_different():
    assert tracker.norm_name('Rossi Consulting') != tracker.norm_name('Rossi Engineering')


@pytest.mark.parametrize('url,dom', [
    ('https://www.esempio.it/lavora-con-noi', 'esempio.it'),
    ('esempio.it', 'esempio.it'),
    ('http://WWW.Esempio.IT:8080/', 'esempio.it'),
    ('da verificare', ''),
    ('', ''),
])
def test_domain(url, dom):
    assert tracker.domain(url) == dom


def test_same_org_rules():
    a = {'nome': 'Alfa Privacy', 'sito': 'https://alfaprivacy.it', 'citta': 'Bologna'}
    assert tracker.same_org(a, {'nome': 'Alfa Privacy S.r.l.', 'sito': '', 'citta': ''}) == 'stesso nome'
    assert tracker.same_org(a, {'nome': 'Altro nome', 'sito': 'www.alfaprivacy.it/chi-siamo', 'citta': ''}) == 'stesso sito'
    assert tracker.same_org(a, {'nome': 'Alfa Privacyy', 'sito': '', 'citta': 'Bologna'}) == 'nome quasi identico nella stessa città'
    assert tracker.same_org(a, {'nome': 'Alfa Privacyy', 'sito': '', 'citta': 'Padova'}) is None
    assert tracker.same_org(a, {'nome': 'Beta Cyber', 'sito': 'betacyber.it', 'citta': 'Bologna'}) is None
    # "da verificare" come sito non deve rendere uguali due organizzazioni diverse
    x = {'nome': 'Uno', 'sito': 'da verificare', 'citta': ''}
    y = {'nome': 'Due', 'sito': 'da verificare', 'citta': ''}
    assert tracker.same_org(x, y) is None


def test_org_add_refuses_duplicates(xlsx):
    code, r = run(xlsx, 'org-add', '--set', 'nome=Alfa Privacy S.r.l.', '--set', 'sito=https://www.alfaprivacy.it',
                  '--set', 'citta=Bologna')
    assert code == 0 and r['created'] and r['row']['id'] == 'O0001'
    code, r = run(xlsx, 'org-add', '--set', 'nome=ALFA PRIVACY', '--set', 'citta=Modena')
    assert r['duplicate'] and r['row']['id'] == 'O0001' and r['perche'] == 'stesso nome'
    code, r = run(xlsx, 'org-add', '--set', 'nome=Gruppo Alfa', '--set', 'sito=alfaprivacy.it/contatti')
    assert r['duplicate'] and r['perche'] == 'stesso sito'
    code, r = run(xlsx, 'org-add', '--set', 'nome=Beta Cyber', '--set', 'sito=betacyber.it')
    assert r['created'] and r['row']['id'] == 'O0002'
    code, r = run(xlsx, 'summary')
    assert r['organizzazioni'] == 2


def test_org_update_cannot_create_duplicate(xlsx):
    run(xlsx, 'org-add', '--set', 'nome=Alfa', '--set', 'sito=alfa.it')
    run(xlsx, 'org-add', '--set', 'nome=Beta', '--set', 'sito=beta.it')
    code, r = run(xlsx, 'org-update', '--id', 'O0002', '--set', 'sito=https://alfa.it')
    assert code == 1 and 'duplicato' in r['error']


def test_invalid_values_rejected(xlsx):
    code, r = run(xlsx, 'org-add', '--set', 'nome=Alfa', '--set', 'punteggio=140')
    assert code == 1
    code, r = run(xlsx, 'org-add', '--set', 'nome=Alfa', '--set', 'stato=Boh')
    assert code == 1
    code, r = run(xlsx, 'org-add', '--set', 'nome=Alfa', '--set', 'canale=email')
    assert code == 0 and r['row']['canale'] == 'Email'


def test_one_open_application_per_org_and_followup(xlsx):
    run(xlsx, 'org-add', '--set', 'nome=Alfa', '--set', 'sito=alfa.it')
    code, r = run(xlsx, 'app-add', '--org', 'O0001')
    assert r['created'] and r['row']['id'] == 'C0001'
    code, r = run(xlsx, 'app-add', '--org', 'O0001')
    assert r['duplicate']
    code, r = run(xlsx, 'org-list')
    assert r['rows'][0]['stato'] == 'Candidata'

    code, r = run(xlsx, 'app-update', '--id', 'C0001', '--set', 'stato=Inviata', '--set', 'data_contatto=2026-11-01')
    assert r['row']['followup_il'] == '2026-11-15'
    code, r = run(xlsx, 'followup', '--oggi', '2026-11-14')
    assert r['scaduti'] == [] and len(r['entro_7_giorni']) == 1
    code, r = run(xlsx, 'followup', '--oggi', '2026-11-20')
    assert [x['id'] for x in r['scaduti']] == ['C0001']

    code, r = run(xlsx, 'app-update', '--id', 'C0001', '--set', 'stato=Rifiutata')
    assert r['row']['followup_il'] == ''
    code, r = run(xlsx, 'app-add', '--org', 'O0001')  # chiusa la prima, se ne può aprire un'altra
    assert r['created']


def test_org_list_sorted_by_score(xlsx):
    for n, p in (('A', 40), ('B', 90), ('C', 65)):
        run(xlsx, 'org-add', '--set', f'nome={n}', '--set', f'sito={n}.it', '--set', f'punteggio={p}', '--set', 'stato=In coda')
    code, r = run(xlsx, 'org-list', '--stato', 'In coda', '--top', '2')
    assert [x['nome'] for x in r['rows']] == ['B', 'C']
    code, r = run(xlsx, 'org-list', '--min', '60')
    assert r['count'] == 2
