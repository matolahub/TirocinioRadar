"""Controlli sul CV adattato e sulle email: niente fatti nuovi, niente frasi fatte."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import check_cv  # noqa: E402
import check_email  # noqa: E402
import factcheck  # noqa: E402

MASTER = """# Mario Rossi
titolo: Studente di Giurisprudenza
email: mario.rossi@example.com
linkedin: linkedin.com/in/mario-rossi

## Profilo
Studente al terzo anno di Giurisprudenza, con un diploma di perito informatico.

## Esperienza
### Sviluppatore web (tirocinio) | mag 2022 – set 2022
Associazione Esempio, Verona
- Progettazione del database MySQL per la gestione dinamica dei contenuti.
- Interfaccia responsive (HTML, CSS, JS, PHP).

## Aree di interesse
- Protezione dei dati personali (GDPR)
- Regolamentazione dell’IA (AI Act)

## Informatica
- HTML, CSS, JavaScript
- PHP, SQL e MySQL

## Nota
Curriculum inviato ai fini di una selezione: art. 111-bis del D.Lgs. 196/2003.
"""


def tailored(**repl):
    t = MASTER
    for a, b in repl.items():
        t = t.replace(a.replace('_', ' '), b)
    return t


def test_master_against_itself_is_clean():
    r = check_cv.check(MASTER, MASTER)
    assert r['ok'], r


def test_reorder_and_drop_is_fine():
    t = MASTER.replace('- Regolamentazione dell’IA (AI Act)\n', '').replace(
        '- Protezione dei dati personali (GDPR)', '- Regolamentazione dell’IA (AI Act)\n- Protezione dei dati personali (GDPR)')
    t = t.replace('- Interfaccia responsive (HTML, CSS, JS, PHP).\n', '')
    assert check_cv.check(t, MASTER)['ok']


def test_new_skill_in_list_is_fix():
    t = MASTER.replace('- PHP, SQL e MySQL', '- PHP, SQL e MySQL\n- Python')
    r = check_cv.check(t, MASTER)
    assert any('Python' in f for f in r['fix'])


def test_new_interest_area_is_fix():
    t = MASTER.replace('- Regolamentazione dell’IA (AI Act)', '- Regolamentazione dell’IA (AI Act)\n- Cybersecurity e NIS2')
    assert any('NIS2' in f for f in check_cv.check(t, MASTER)['fix'])


def test_invented_experience_is_fix():
    t = MASTER.replace('## Aree di interesse', '### Stagista privacy | gen 2025 – mar 2025\nStudio Inventato, Bologna\n'
                                               '- Redazione di DPIA.\n\n## Aree di interesse')
    r = check_cv.check(t, MASTER)
    assert any('Stagista privacy' in f for f in r['fix'])


def test_changed_dates_are_fix():
    t = MASTER.replace('mag 2022 – set 2022', 'gen 2022 – dic 2022')
    assert any('Date cambiate' in f for f in check_cv.check(t, MASTER)['fix'])


def test_invented_bullet_and_terms_are_review():
    t = MASTER.replace('- Interfaccia responsive (HTML, CSS, JS, PHP).',
                       '- Valutazione d’impatto ex art. 35 GDPR con OneTrust per 12 trattamenti.')
    r = check_cv.check(t, MASTER)
    joined = ' '.join(r['review'])
    assert 'OneTrust' in joined and '12' in joined and 'senza fonte' in joined


def test_honest_rewording_passes():
    t = MASTER.replace('- Progettazione del database MySQL per la gestione dinamica dei contenuti.',
                       '- Progettazione del database MySQL per gestire in modo dinamico i contenuti.')
    assert check_cv.check(t, MASTER)['ok']


def test_lost_contact_and_note_and_placeholder_are_fix():
    t = MASTER.replace('email: mario.rossi@example.com', 'email: altro@example.com')
    t = t.replace('Curriculum inviato ai fini di una selezione: art. 111-bis del D.Lgs. 196/2003.', '')
    t = t.replace('con un diploma', 'con un [completare] diploma')
    fix = ' '.join(check_cv.check(t, MASTER)['fix'])
    assert 'email' in fix and 'nota' in fix.lower() and '[completare]' in fix


def test_factcheck_italian_sentence_starts_are_not_terms():
    r = factcheck.compare('Gentile dott.ssa, Le scrivo. Ho letto il vostro sito. Grazie.', ['niente'])
    assert r['new_terms'] == []


SCHEDA = 'Alfa Privacy S.r.l. offre servizi di DPO esterno e supporto alla conformità AI Act (fonte: alfaprivacy.it).'
PROFILO = '{"nome": "Mario Rossi", "ore": 150, "ambiti": ["AI compliance", "Privacy e GDPR"]}'

GOOD = """A: info@alfaprivacy.it
Oggetto: Tirocinio curricolare di 150 ore in privacy e AI Act

Gentili,

sono Mario Rossi, studente al terzo anno di Giurisprudenza. Vi scrivo perché sul vostro sito ho visto che Alfa Privacy affianca le aziende come DPO esterno e sulla conformità all'AI Act. Sono proprio i temi su cui vorrei fare il tirocinio curricolare di 150 ore.

Vengo da un diploma di perito informatico, quindi so come sono fatti i sistemi di cui poi si valuta la conformità. Mi piacerebbe imparare da chi questo lavoro lo fa ogni giorno con i clienti.

Vi allego il curriculum. Se c'è spazio per un tirocinante nei prossimi mesi, sarei contento di parlarne.

Grazie,
Mario Rossi
"""


def email(text, motivi=('DPO esterno',)):
    return check_email.check(text, [MASTER, PROFILO, SCHEDA], 'Alfa Privacy', list(motivi), 'Mario Rossi',
                             ['Alfa Privacy'], passate=check_email.passate_dal_cv(MASTER))


def test_good_email_passes():
    r = email(GOOD)
    assert r['ok'], r


def test_bullets_and_cliches_and_dashes_are_fix():
    bad = GOOD.replace('Vi allego il curriculum.', 'Mi permetto di allegare il curriculum — sono una persona proattiva:\n'
                                                     '- precisa\n- curiosa')
    fix = ' '.join(email(bad)['fix'])
    assert 'Elenco' in fix and 'mi permetto di' in fix and 'proattiv' in fix and 'Trattino' in fix


def test_missing_reason_and_org_are_fix():
    generic = GOOD.replace('sul vostro sito ho visto che Alfa Privacy affianca le aziende come DPO esterno e sulla '
                           "conformità all'AI Act. Sono", 'mi interessano. Sono')
    fix = ' '.join(email(generic)['fix'])
    assert 'motivo concreto' in fix and 'Alfa Privacy' in fix


def test_invented_fact_in_email_is_review():
    bad = GOOD.replace('Vengo da un diploma', 'Ho gestito audit ISO 27001 e vengo da un diploma')
    assert any('ISO' in x for x in email(bad)['review'])


def test_length_and_headers():
    short = 'Oggetto: x\n\nCiao Alfa Privacy, DPO esterno.\nMario Rossi'
    fix = ' '.join(email(short)['fix'])
    assert '"A:"' in fix and 'parole' in fix


def test_invisible_chars_and_emoji_are_fix():
    bad = GOOD.replace('Grazie,', 'Grazie​, 🙂')
    fix = ' '.join(email(bad)['fix'])
    assert 'invisibili' in fix and 'Emoji' in fix


def test_exams_are_fix():
    bad = GOOD.replace('Vi allego il curriculum.', 'Ho sostenuto l\'esame di Etica e informatica giuridica. '
                       'Vi allego il curriculum.')
    assert any('Esami' in f for f in email(bad)['fix'])


def test_past_experience_is_fix():
    bad = GOOD.replace('Vi allego il curriculum.', 'Durante un tirocinio di sviluppo web ho progettato un database '
                       'MySQL. Vi allego il curriculum.')
    assert any('Esperienze' in f for f in email(bad)['fix'])


def test_past_experience_from_cv_entries_is_fix():
    assert check_email.passate_dal_cv(MASTER) == ['Sviluppatore web', 'Associazione Esempio']
    bad = GOOD.replace('Vi allego il curriculum.', 'Alla Associazione Esempio ho imparato molto. Vi allego il curriculum.')
    assert any('associazione esempio' in f for f in email(bad)['fix'])


def test_past_experience_allowed_when_cita_cv():
    bad = GOOD.replace('Vi allego il curriculum.', 'Ho lavorato alla Associazione Esempio. Vi allego il curriculum.')
    r = check_email.check(bad, [MASTER, PROFILO, SCHEDA], 'Alfa Privacy', ['DPO esterno'], 'Mario Rossi',
                          ['Alfa Privacy'], passate=None)
    assert not any('Esperienze' in f for f in r['fix'])


import check_master  # noqa: E402
import estrai_cv  # noqa: E402

ORIGINALE = """Mario Rossi - mario.rossi@example.com - linkedin.com/in/mario-rossi
Studente di Giurisprudenza, terzo anno, diploma di perito informatico.
ESPERIENZA: Sviluppatore web (tirocinio), Associazione Esempio, Verona, mag 2022 – set 2022.
Progettazione del database MySQL per la gestione dinamica dei contenuti. Interfaccia responsive (HTML, CSS, JS, PHP).
Interessi: protezione dei dati personali (GDPR), regolamentazione dell’IA (AI Act).
Informatica: HTML, CSS, JavaScript, PHP, SQL e MySQL.
Curriculum inviato ai fini di una selezione: art. 111-bis del D.Lgs. 196/2003.
"""


def test_master_built_from_original_is_clean():
    r = check_master.check(MASTER, [ORIGINALE])
    assert r['ok'], r


def test_master_with_invented_skill_is_review():
    t = MASTER.replace('- PHP, SQL e MySQL', '- PHP, SQL e MySQL\n- Python e Docker')
    r = check_master.check(t, [ORIGINALE])
    assert any('Python' in x and 'Docker' in x for x in r['review'])


def test_master_missing_name_and_dates_is_fix():
    t = MASTER.replace('# Mario Rossi\n', '').replace(' | mag 2022 – set 2022', '')
    fix = ' '.join(check_master.check(t, [ORIGINALE])['fix'])
    assert 'Nome' in fix and 'date' in fix


def test_extract_docx(tmp_path):
    import zipfile
    doc = ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
           '<w:p><w:r><w:t>Mario Rossi</w:t></w:r></w:p><w:p><w:r><w:t>Esperienza</w:t></w:r></w:p>'
           '</w:body></w:document>')
    p = tmp_path / 'cv.docx'
    with zipfile.ZipFile(p, 'w') as z:
        z.writestr('word/document.xml', doc)
    assert estrai_cv.extract(str(p)).splitlines() == ['Mario Rossi', 'Esperienza']


def test_example_files_are_consistent():
    import json
    root = os.path.join(ROOT, 'esempio')
    master = open(os.path.join(root, 'cv-master.md'), encoding='utf-8').read()
    prof = json.load(open(os.path.join(root, 'profilo.json'), encoding='utf-8'))
    assert check_master.check(master, [master])['ok']
    for k in ('nome', 'email', 'tirocinio', 'zone', 'ambiti', 'stile_email', 'soglia_in_coda'):
        assert k in prof
    email = open(os.path.join(root, 'esempio-email.md'), encoding='utf-8').read().split('-->', 1)[1].strip()
    r = check_email.check(email, [master, json.dumps(prof, ensure_ascii=False)], '', [], prof['nome'],
                          passate=check_email.passate_dal_cv(master))
    assert not r['fix'], r
