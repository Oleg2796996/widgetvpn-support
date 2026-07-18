#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import math
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree
from math import cos, sin, radians

BG_DARK = RGBColor(0x1B,0x2A,0x4A)
BG_ACC = RGBColor(0x2C,0x3E,0x6B)
WHITE = RGBColor(0xFF,0xFF,0xFF)
LGRAY = RGBColor(0xCC,0xCC,0xCC)
ACC = RGBColor(0x4A,0x90,0xD9)
ACC2 = RGBColor(0xE8,0x6F,0x51)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
W = prs.slide_width
M = Inches(0.6)

def mkbg(sl):
    f = sl.background.fill
    f.solid()
    f.fore_color.rgb = BG_DARK

def rect(sl, l, t, w, h, c, bc=None):
    s = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, l, t, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = c
    if bc:
        s.line.color.rgb = bc
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    return s

def rnd(sl, l, t, w, h, c, bc=None):
    s = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = c
    if bc:
        s.line.color.rgb = bc
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    return s

def tx(sl, l, t, w, h, txt, sz=18, c=WHITE, b=False, a=PP_ALIGN.LEFT):
    bx = sl.shapes.add_textbox(l, t, w, h)
    tf = bx.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = txt
    p.font.size = Pt(sz)
    p.font.color.rgb = c
    p.font.bold = b
    p.font.name = "Calibri"
    p.alignment = a
    p.space_after = 0
    p.space_before = 0
    p.line_spacing = Pt(sz * 1.15)
    return bx

def bl(sl, l, t, w, h, items, sz=16, c=WHITE, bc=ACC):
    bx = sl.shapes.add_textbox(l, t, w, h)
    tf = bx.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = it
        p.font.size = Pt(sz)
        p.font.color.rgb = c
        p.font.name = "Calibri"
        p.space_after = Pt(5)
        p.space_before = Pt(3)
        pPr = p._pPr
        if pPr is None:
            pPr = etree.SubElement(p._p, qn('a:pPr'))
        bu = etree.SubElement(pPr, qn('a:buChar'))
        bu.set('char', '\u25cf')
        bC = etree.SubElement(pPr, qn('a:buClr'))
        sr = etree.SubElement(bC, qn('a:srgbClr'))
        sr.set('val', '%02X%02X%02X' % bc)
    return bx

def hdr(sl, title, sub=None):
    rect(sl, Inches(0), Inches(0), W, Inches(1.1), BG_ACC)
    bx = tx(sl, M, Inches(0.15), W - M*2, Inches(0.6), title, 28, WHITE, True)
    for p in bx.text_frame.paragraphs:
        p.font.size = Pt(28)
        p.font.color.rgb = WHITE
        p.font.bold = True
        p.font.name = "Calibri Light"
    if sub:
        bx2 = tx(sl, M, Inches(0.65), W - M*2, Inches(0.4), sub, 14, ACC)
        for p in bx2.text_frame.paragraphs:
            p.font.name = "Calibri"

def donut(sl, l, t, size, data, colors, labels, ct=None):
    cx = l + size/2
    cy = t + size/2
    oR = size/2 - Pt(5)
    iR = oR * 0.55
    oc = sl.shapes.add_shape(MSO_SHAPE.OVAL, cx-oR, cy-oR, oR*2, oR*2)
    oc.fill.solid()
    oc.fill.fore_color.rgb = RGBColor(0x2A,0x3A,0x5A)
    oc.line.fill.background()
    ic = sl.shapes.add_shape(MSO_SHAPE.OVAL, cx-iR, cy-iR, iR*2, iR*2)
    ic.fill.solid()
    ic.fill.fore_color.rgb = BG_DARK
    ic.line.fill.background()
    st = -90.0
    for v, col, lbl in zip(data, colors, labels):
        ang = (v / sum(data)) * 360
        ox1 = cx+oR*cos(radians(st))
        oy1 = cy+oR*sin(radians(st))
        ox2 = cx+oR*cos(radians(st+ang))
        oy2 = cy+oR*sin(radians(st+ang))
        ix1 = cx+iR*cos(radians(st))
        iy1 = cy+iR*sin(radians(st))
        ix2 = cx+iR*cos(radians(st+ang))
        iy2 = cy+iR*sin(radians(st+ang))
        la = 1 if ang > 180 else 0
        pd = "M %.0f %.0f L %.0f %.0f A %.0f %.0f 0 %d 1 %.0f %.0f L %.0f %.0f A %.0f %.0f 0 %d 0 Z" % (ox1,oy1,ox2,oy2,oR,oR,la,ix2,iy2,ix1,iy1,iR,iR,la)
        xs = [ox1,ox2,ix1,ix2]
        ys = [oy1,oy2,iy1,iy2]
        sh = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, min(xs)-Pt(2), min(ys)-Pt(2), max(xs)-min(xs)+Pt(4), max(ys)-min(ys)+Pt(4))
        sh.line.fill.background()
        sp = sh._element
        spPr = sp.find(qn('p:spPr'))
        if spPr is None:
            spPr = etree.SubElement(sp, qn('p:spPr'))
        xf = spPr.find(qn('a:xfrm'))
        if xf is not None:
            xf.set('offX', str(int(sh.left)))
            xf.set('offY', str(int(sh.top)))
            xf.set('extX', str(int(sh.width)))
            xf.set('extY', str(int(sh.height)))
        fe = etree.SubElement(spPr, qn('a:solidFill'))
        sr = etree.SubElement(fe, qn('a:srgbClr'))
        sr.set('val', '%02X%02X%02X' % col)
        pe = etree.SubElement(spPr, qn('a:spPath'))
        pe.set('fill','always')
        pe.set('stroke','none')
        ps = etree.SubElement(pe, qn('a:path'))
        ps.set('f', pd)
        st += ang
    if ct:
        tx(sl, cx-Inches(1), cy-Pt(10), Inches(2), Pt(22), ct, 16, WHITE, True, PP_ALIGN.CENTER)
    return cx, cy

def mytbl(sl, l, t, w, h, headers, rows, cws=None):
    ts = sl.shapes.add_table(len(rows)+1, len(headers), l, t, w, h)
    tbl = ts.table
    if cws:
        for i, ww in enumerate(cws):
            tbl.columns[i].width = ww
    for i, hh in enumerate(headers):
        cl = tbl.cell(0,i)
        cl.text = hh
        for p in cl.text_frame.paragraphs:
            p.font.size=Pt(14)
            p.font.bold=True
            p.font.color.rgb=WHITE
            p.font.name="Calibri"
            p.alignment=PP_ALIGN.CENTER
        cl.fill.solid()
        cl.fill.fore_color.rgb=BG_ACC
        cl.vertical_anchor=MSO_ANCHOR.MIDDLE
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cl = tbl.cell(r+1,c)
            cl.text = val
            for p in cl.text_frame.paragraphs:
                p.font.size=Pt(13)
                p.font.color.rgb=WHITE
                p.font.name="Calibri"
                p.alignment = PP_ALIGN.CENTER if c>0 else PP_ALIGN.LEFT
            cl.vertical_anchor = MSO_ANCHOR.MIDDLE
            if r % 2 == 0:
                cl.fill.solid()
                cl.fill.fore_color.rgb = RGBColor(0x22,0x33,0x55)
    return tbl

# SLIDE 1
sl = prs.slides.add_slide(prs.slide_layouts[6])
mkbg(sl)
rect(sl, 0, 0, W, Inches(0.08), ACC)
rect(sl, 0, Inches(7.42), W, Inches(0.08), ACC)
bx = tx(sl, Inches(1), Inches(1.0), W-Inches(2), Inches(1.2), "MEDIOBRAS GORODA ARGUN", 36, WHITE, True, PP_ALIGN.CENTER)
for p in bx.text_frame.paragraphs: p.font.name = "Calibri Light"
bx2 = tx(sl, Inches(1), Inches(2.3), W-Inches(2), Inches(0.6), "v affilirivannix i neaffilirivannix istochnikax", 22, ACC)
for p in bx2.text_frame.paragraphs: p.alignment = PP_ALIGN.CENTER
rect(sl, Inches(4.5), Inches(3.1), Inches(4.3), Inches(0.03), ACC2)
meta = ["Kursovaya rabota",
        "Studenty 2 kursa, napravleniye 42.03.01",
        "Nauchnyy rukovoditel: kand. filol. nauk, dotsent S.B. Golovko",
        "Roskademiya, Moskva",
        "2026"]
bx3 = sl.shapes.add_textbox(Inches(2), Inches(3.5), W-Inches(4), Inches(3.5))
tf = bx3.text_frame
tf.word_wrap = True
for i, line in enumerate(meta):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    p.text = line
    p.font.size = Pt(15 if i > 2 else 17)
    p.font.color.rgb = LGRAY if i > 2 else WHITE
    p.font.name = "Calibri"
    p.alignment = PP_ALIGN.CENTER
    p.space_after = Pt(6)

# SLIDE 2
sl = prs.slides.add_slide(prs.slide_layouts[6])
mkbg(sl)
hdr(sl, "AKTUALNOST ISSLEDOVANIYA", "Pochyemu mediabraz goroda vazhen")
bl(sl, Inches(0.8), Inches(1.4), Inches(5.5), Inches(4.5), [
    "Media formiruyut vospriyatie goroda zhitelyami i gostyami",
    "Obraz territorii vliyaet na reputatsiyu i investitsionnuyu privlekatelnost'",
    "SSM i sotsseti sotsiyayut obshestvennoe mneniye",
    "Argun — primer razlichiya ofitsialnogo i nezavisimogo mediabrazha",
], sz=16)

# SLIDE 3
sl = prs.slides.add_slide(prs.slide_layouts[6])
mkbg(sl)
hdr(sl, "TSELI I ZADACHI")
add_rounded(sl, Inches(0.8), Inches(1.4), Inches(5.5), Inches(2.2), ACC)
tx(sl, Inches(1.1), Inches(1.5), Inches(5), Inches(0.4), "TSEL", 20, WHITE, True)
tx(sl, Inches(1.1), Inches(1.95), Inches(5), Inches(1.5), "Vyayavit klyuchevyye kharakteristiki mediabrazha goroda Arguna v razlichnykh tipakh istochnikov", 15, WHITE)
add_rounded(sl, Inches(6.8), Inches(1.4), Inches(5.5), Inches(2.2), BG_ACC, ACC)
tx(sl, Inches(7.1), Inches(1.5), Inches(5), Inches(0.35), "OBYEKT | PREDMET", 15, ACC, True)
tx(sl, Inches(7.1), Inches(1.9), Inches(5), Inches(0.35), "Mediabrazh goroda Arguna", 16, WHITE, True)
tx(sl, Inches(7.1), Inches(2.3), Inches(5), Inches(0.35), "Mediateksty, sSMi, sotsseti", 16, WHITE, True)
add_rounded(sl, Inches(0.8), Inches(4.0), Inches(11.5), Inches(3.0), BG_ACC, ACC)
tx(sl, Inches(1.1), Inches(4.1), Inches(11), Inches(0.35), "ZADACHI", 16, ACC, True)
tasks = [
    "1. Opredelit strukturu mediabrazha Arguna",
    "2. Vyayavit klyuchevyye temy i narrativy",
    "3. Sravnit tonalnost affilirivannikh i neaffilirivannikh materialov",
    "4. Yustanovit mekhanizmy konstruirovaniya obrazha",
]
bl(sl, Inches(1.1), Inches(4.5), Inches(10.5), Inches(2.3), tasks, sz=14)

# SLIDE 4
sl = prs.slides.add_slide(prs.slide_layouts[6])
mkbg(sl)
hdr(sl, "METODOLOGIYA", "Kontent-analiz 40 materialov 2023-2026 gg.")
add_rounded(sl, Inches(0.8), Inches(1.4), Inches(5.5), Inches(2.5), BG_ACC, ACC)
tx(sl, Inches(1.1), Inches(1.5), Inches(5), Inches(0.35), "METOD", 16, ACC, True)
bl(sl, Inches(1.1), Inches(1.9), Inches(5), Inches(2.0), [
    "Kontent-analiz 40 materialov",
    "5 tematicheskikh klastery",
    "Ruchnoye kodirovaniye",
    "Yedinitsa analiza: tematika, tonalnost",
], sz=14)
add_rounded(sl, Inches(6.8), Inches(1.4), Inches(5.5), Inches(2.5), BG_ACC, ACC2)
tx(sl, Inches(7.1), Inches(1.5), Inches(5), Inches(0.35), "ISTOCHNIKI", 16, ACC2, True)
bl(sl, Inches(7.1), Inches(1.9), Inches(5), Inches(2.0), [
    "Affilirivannyye: portali administratsii, respublikanskiye SSM",
    "Neaffilirivannyye: RIA Novosti, TASS, Kommersant, sotsseti",
    "Khronologiya: 2023-2026 gg.",
], sz=14)
add_rounded(sl, Inches(0.8), Inches(4.3), Inches(11.5), Inches(2.8), BG_ACC, ACC)
tx(sl, Inches(1.1), Inches(4.4), Inches(11), Inches(0.35), "PARAMETRY ANALIZA", 16, ACC, True)
bl(sl, Inches(1.1), Inches(4.8), Inches(10.5), Inches(2.0), [
    "Tematika — osnovnyye temy materialov",
