from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle
from reportlab.lib.utils import simpleSplit
from pathlib import Path

out = Path('/home/oleg/.openclaw/workspace/chat_activity_may_2026.pdf')

participants = [
    {'name': 'Олег', 'color': colors.HexColor('#2F6FED'), 'count': 14, 'last': '10:31'},
    {'name': 'Christophe Madelon', 'color': colors.HexColor('#2DB36A'), 'count': 9, 'last': '23:21'},
    {'name': 'D J', 'color': colors.HexColor('#F39C38'), 'count': 4, 'last': '23:48'},
    {'name': 'Ирина Коновалова', 'color': colors.HexColor('#9B59B6'), 'count': 4, 'last': '10:15'},
]

by_day = [
    ('22 мая', {'Олег': 6, 'Christophe Madelon': 9, 'D J': 4, 'Ирина Коновалова': 0}),
    ('23 мая', {'Олег': 8, 'Christophe Madelon': 0, 'D J': 0, 'Ирина Коновалова': 4}),
]

day_totals = [sum(v.values()) for _, v in by_day]
max_total = max(day_totals) if day_totals else 1

c = canvas.Canvas(str(out), pagesize=landscape(A4))
width, height = landscape(A4)

c.setFillColor(colors.white)
c.rect(0, 0, width, height, fill=1, stroke=0)

c.setFont('Helvetica-Bold', 20)
c.setFillColor(colors.HexColor('#1f2937'))
c.drawString(18*mm, height - 18*mm, 'Активность чата за май 2026')
c.setFont('Helvetica', 10.5)
c.setFillColor(colors.HexColor('#4b5563'))
c.drawString(18*mm, height - 24*mm, 'По видимым сообщениям в текущей переписке · 22–23 мая 2026')

x = 18*mm
y = height - 38*mm
chips = [('Всего сообщений', str(sum(day_totals))), ('Участников', str(len(participants))), ('Пик за день', str(max_total))]
for label, value in chips:
    w = 52*mm
    h = 16*mm
    c.setFillColor(colors.HexColor('#f3f4f6'))
    c.roundRect(x, y, w, h, 5*mm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor('#111827'))
    c.setFont('Helvetica-Bold', 11)
    c.drawString(x + 4*mm, y + 10.5*mm, value)
    c.setFont('Helvetica', 8.5)
    c.setFillColor(colors.HexColor('#6b7280'))
    c.drawString(x + 4*mm, y + 4.7*mm, label)
    x += w + 6*mm

chart_left = 18*mm
chart_bottom = 82*mm
chart_width = width * 0.56
chart_height = 72*mm

c.setStrokeColor(colors.HexColor('#d1d5db'))
c.setLineWidth(1)
c.line(chart_left, chart_bottom, chart_left, chart_bottom + chart_height)
c.line(chart_left, chart_bottom, chart_left + chart_width, chart_bottom)

c.setFont('Helvetica', 8)
for i in range(0, max_total + 1, 5):
    yy = chart_bottom + (i / max_total) * chart_height if max_total else chart_bottom
    c.setStrokeColor(colors.HexColor('#edf0f3'))
    c.line(chart_left, yy, chart_left + chart_width, yy)
    c.setFillColor(colors.HexColor('#6b7280'))
    c.drawRightString(chart_left - 4*mm, yy - 2, str(i))

bar_xs = [chart_left + 26*mm, chart_left + 86*mm]
bar_w = 18*mm
legend_x = chart_left + chart_width - 65*mm
legend_y = chart_bottom + chart_height - 5*mm
for idx, (label, data) in enumerate(by_day):
    x0 = bar_xs[idx]
    total = sum(data.values())
    y0 = chart_bottom
    for p in participants:
        v = data[p['name']]
        if not v:
            continue
        h = (v / max_total) * chart_height if max_total else 0
        c.setFillColor(p['color'])
        c.roundRect(x0, y0, bar_w, h, 2*mm, fill=1, stroke=0)
        c.setFillColor(colors.white)
        if h > 9:
            c.setFont('Helvetica-Bold', 8)
            c.drawCentredString(x0 + bar_w/2, y0 + h/2 - 3, str(v))
        y0 += h
    c.setFillColor(colors.HexColor('#111827'))
    c.setFont('Helvetica-Bold', 10)
    c.drawCentredString(x0 + bar_w/2, chart_bottom - 8*mm, label)
    c.setFont('Helvetica', 9)
    c.setFillColor(colors.HexColor('#6b7280'))
    c.drawCentredString(x0 + bar_w/2, chart_bottom - 12*mm, f'{total} сообщений')

c.setFont('Helvetica-Bold', 11)
c.setFillColor(colors.HexColor('#111827'))
c.drawString(legend_x, legend_y, 'Легенда')
ly = legend_y - 7*mm
c.setFont('Helvetica', 9)
for p in participants:
    c.setFillColor(p['color'])
    c.roundRect(legend_x, ly - 2, 6*mm, 4*mm, 1*mm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor('#111827'))
    c.drawString(legend_x + 8*mm, ly - 1, f"{p['name']} — {p['count']}")
    ly -= 7*mm

rows = [['Участник', 'Сообщений', 'Последняя активность']]
for p in participants:
    rows.append([p['name'], str(p['count']), p['last']])
rows.append(['Итого', str(sum(p['count'] for p in participants)), '22–23 мая'])

table = Table(rows, colWidths=[70*mm, 28*mm, 45*mm])
table.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1f2937')),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
    ('FONTSIZE', (0,0), (-1,-1), 9.5),
    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f9fafb'), colors.white]),
    ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#d1d5db')),
    ('ALIGN', (1,1), (1,-1), 'CENTER'),
    ('ALIGN', (2,1), (2,-1), 'CENTER'),
    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ('LEFTPADDING', (0,0), (-1,-1), 6),
    ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ('TOPPADDING', (0,0), (-1,-1), 5),
    ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#eef2ff')),
    ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
]))

table.wrapOn(c, width - 36*mm, 100*mm)
table.drawOn(c, 18*mm, 26*mm)

foot = 'Примечание: график построен по видимым сообщениям в этой переписке, а не по полному архиву за месяц.'
c.setFont('Helvetica-Oblique', 8)
c.setFillColor(colors.HexColor('#6b7280'))
for i, line in enumerate(simpleSplit(foot, 'Helvetica-Oblique', 8, width - 36*mm)):
    c.drawString(18*mm, 18*mm - i*3.5*mm, line)

c.showPage()
c.save()
print(out)
