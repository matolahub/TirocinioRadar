#!/usr/bin/env python3
"""Impagina un CV in formato TirocinioRadar (Markdown) in un PDF di una pagina.

Uso:
  python scripts/build_cv.py CV.md --out Nome_Cognome_CV_Organizzazione.pdf

Usa Arial di sistema (macOS) per avere accenti e apostrofi tipografici; se non c'è, ripiega su Helvetica.
Se il testo non sta in una pagina, riduce un poco il corpo del testo (fino a 8,5 pt); se ancora non basta,
esce con codice 2 e dice quante righe tagliare. Stampa JSON. Exit: 0 ok, 2 troppo lungo, 1 errore.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cvparse  # noqa: E402

FONT_DIRS = ['/System/Library/Fonts/Supplemental', '/Library/Fonts', 'C:/Windows/Fonts']
SIDE = ('Aree di interesse', 'Competenze', 'Informatica', 'Lingue', 'Disponibilità')
ACCENT = (23, 33, 58)


def find_font():
    for d in FONT_DIRS:
        reg, bold, it = (os.path.join(d, f) for f in ('Arial.ttf', 'Arial Bold.ttf', 'Arial Italic.ttf'))
        if all(os.path.exists(p) for p in (reg, bold, it)):
            return reg, bold, it
    return None


def latin(s):
    return (s.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')
            .replace('–', '-').replace('—', '-').encode('latin-1', 'replace').decode('latin-1'))


def render(cv, size):
    from fpdf import FPDF
    pdf = FPDF(format='A4')
    pdf.set_auto_page_break(False)
    pdf.set_margins(16, 14, 16)
    fonts = find_font()
    fam, tx = 'Helvetica', latin
    if fonts:
        pdf.add_font('CV', '', fonts[0])
        pdf.add_font('CV', 'B', fonts[1])
        pdf.add_font('CV', 'I', fonts[2])
        fam, tx = 'CV', (lambda s: s)
    pdf.add_page()
    W = pdf.w - pdf.l_margin - pdf.r_margin
    lh = size * 0.48
    main_w = W * 0.66
    side_x = pdf.l_margin + main_w + 6
    side_w = W - main_w - 6

    pdf.set_font(fam, 'B', size + 9)
    pdf.set_text_color(*ACCENT)
    pdf.cell(W, 9, tx(cv['name']), new_x='LMARGIN', new_y='NEXT')
    pdf.set_text_color(0, 0, 0)
    m = cv['meta']
    pdf.set_font(fam, '', size + 1.5)
    for k in ('titolo', 'sottotitolo'):
        if m.get(k):
            pdf.cell(W, lh + 1, tx(m[k]), new_x='LMARGIN', new_y='NEXT')
    pdf.set_font(fam, '', size)
    contacts = [m[k] for k in ('email', 'telefono', 'linkedin') if m.get(k)]
    if contacts:
        pdf.ln(0.5)
        for i, c in enumerate(contacts):
            link = ('mailto:' + c) if '@' in c else ('https://www.' + c if c.startswith('linkedin') else '')
            pdf.cell(pdf.get_string_width(tx(c)) + 2, lh, tx(c), link=link)
            if i < len(contacts) - 1:
                pdf.cell(4, lh, tx('·'))
        pdf.ln(lh + 1)
    pdf.set_draw_color(*ACCENT)
    pdf.line(pdf.l_margin, pdf.get_y() + 1, pdf.l_margin + W, pdf.get_y() + 1)
    top = pdf.get_y() + 4

    def heading(x, w, title):
        pdf.set_x(x)
        pdf.set_font(fam, 'B', size + 1.5)
        pdf.set_text_color(*ACCENT)
        pdf.cell(w, lh + 2, tx(title.upper()), new_x='LMARGIN', new_y='NEXT')
        pdf.set_text_color(0, 0, 0)
        pdf.set_font(fam, '', size)

    pdf.set_y(top)
    nota = None
    for s in cv['sections']:
        if s['title'] in SIDE:
            continue
        if s['title'] == 'Nota':
            nota = ' '.join(s['text'])
            continue
        heading(pdf.l_margin, main_w, s['title'])
        if s['text']:
            pdf.multi_cell(main_w, lh, tx(' '.join(s['text'])), new_x='LMARGIN', new_y='NEXT', align='L')
        for e in s['entries']:
            pdf.set_font(fam, 'B', size)
            dw = pdf.get_string_width(tx(e['dates'])) + 1
            pdf.cell(main_w - dw, lh + 0.5, tx(e['title']))
            pdf.set_font(fam, '', size)
            pdf.cell(dw, lh + 0.5, tx(e['dates']), align='R', new_x='LMARGIN', new_y='NEXT')
            if e['place']:
                pdf.set_font(fam, 'I', size)
                pdf.cell(main_w, lh, tx(e['place']), new_x='LMARGIN', new_y='NEXT')
                pdf.set_font(fam, '', size)
            for b in e['bullets']:
                pdf.set_x(pdf.l_margin + 0.5)
                pdf.cell(3, lh, tx('•') if fonts else '-')
                pdf.multi_cell(main_w - 3.5, lh, tx(b), new_x='LMARGIN', new_y='NEXT', align='L')
            pdf.ln(1.2)
        pdf.ln(1)
    main_end = pdf.get_y()

    pdf.set_y(top)
    for s in cv['sections']:
        if s['title'] not in SIDE:
            continue
        heading(side_x, side_w, s['title'])
        for it in s['items'] + s['text']:
            pdf.set_x(side_x)
            pdf.multi_cell(side_w, lh, tx(it), new_x='LMARGIN', new_y='NEXT', align='L')
            pdf.ln(0.6)
        pdf.ln(1.5)
    side_end = pdf.get_y()

    if nota:
        pdf.set_font(fam, 'I', size - 2)
        pdf.set_y(max(main_end, side_end) + 2)
        pdf.multi_cell(W, (size - 2) * 0.45, tx(nota), new_x='LMARGIN', new_y='NEXT', align='L')
    end = pdf.get_y()
    limit = pdf.h - 12
    return pdf, end, limit, lh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cv')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    if not os.path.isfile(a.cv):
        print(json.dumps({'ok': False, 'error': f'file non trovato: {a.cv}'}, ensure_ascii=False))
        return 1
    try:
        import fpdf  # noqa: F401
    except ImportError:
        print(json.dumps({'ok': False, 'error': 'fpdf2 non è installato: pip install fpdf2'}, ensure_ascii=False))
        return 1
    cv = cvparse.read(a.cv)
    for size in (10, 9.5, 9, 8.5):
        pdf, end, limit, lh = render(cv, size)
        if end <= limit:
            pdf.output(a.out)
            print(json.dumps({'ok': True, 'pdf': os.path.abspath(a.out), 'corpo_pt': size,
                              'spazio_libero_mm': round(limit - end)}, ensure_ascii=False))
            return 0
    over = round((end - limit) / lh) + 1
    print(json.dumps({'ok': False, 'code': 'TROPPO_LUNGO', 'righe_da_tagliare': over,
                      'error': f'Non sta in una pagina nemmeno a 8,5 pt: taglia circa {over} righe.'}, ensure_ascii=False))
    return 2


if __name__ == '__main__':
    sys.exit(main())
