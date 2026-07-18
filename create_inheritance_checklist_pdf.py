from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas
from reportlab.lib.enums import TA_CENTER

OUT = "/home/oleg/.openclaw/workspace/Наследственное_дело_чеклист.pdf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

pdfmetrics.registerFont(TTFont("DejaVuSans", FONT))
pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", FONT_BOLD))

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleRU", fontName="DejaVuSans-Bold", fontSize=16, leading=20, alignment=TA_CENTER, spaceAfter=8))
styles.add(ParagraphStyle(name="H1RU", fontName="DejaVuSans-Bold", fontSize=11, leading=13, spaceBefore=6, spaceAfter=4))
styles.add(ParagraphStyle(name="TextRU", fontName="DejaVuSans", fontSize=9.2, leading=12))
styles.add(ParagraphStyle(name="SmallRU", fontName="DejaVuSans", fontSize=8.2, leading=10))

story = []
story.append(Paragraph("Чеклист для открытия наследственного дела", styles["TitleRU"]))
story.append(Paragraph("Шаблон для вложения в каждое наследственное дело", styles["SmallRU"]))
story.append(Spacer(1, 4 * mm))

sections = [
    ("1. Первичный прием", [
        "□ Установить личность заявителя",
        "□ Уточнить основание обращения: смерть наследодателя / заявление наследника",
        "□ Проверить дату смерти",
        "□ Определить последнее место жительства наследодателя",
        "□ Проверить нотариальный округ",
    ]),
    ("2. Документы по наследодателю", [
        "□ Свидетельство о смерти / выписка",
        "□ Паспортные данные наследодателя (если есть)",
        "□ Сведения о последнем месте жительства",
        "□ Документы о браке / разводе / смене фамилии",
        "□ Документы о детях / родстве (если имеются)",
    ]),
    ("3. Документы заявителя", [
        "□ Паспорт",
        "□ Документ, подтверждающий родство / право наследования",
        "□ Доверенность, если действует представитель",
        "□ Контакты заявителя",
    ]),
    ("4. Проверки", [
        "□ Проверить наличие завещания / наследственного договора",
        "□ Проверить сведения по ЕИС / реестрам",
        "□ Проверить, открыто ли уже наследственное дело",
        "□ Проверить наличие других наследников",
        "□ Проверить сроки принятия наследства",
    ]),
    ("5. Действия нотариуса", [
        "□ Принять заявление о принятии наследства / о выдаче свидетельства",
        "□ Принять заявление о выдаче постановления / запросов",
        "□ Завести наследственное дело",
        "□ Присвоить номер дела",
        "□ Внести данные в учетные системы",
        "□ Сформировать перечень недостающих документов",
        "□ Выдать памятку наследнику",
    ]),
    ("6. Что запросить при необходимости", [
        "□ Правоустанавливающие документы на имущество",
        "□ Справки о составе имущества",
        "□ Выписки ЕГРН / сведения о счетах / ТС",
        "□ Документы о льготах / инвалидности / иждивении",
        "□ Сведения об отказах других наследников",
    ]),
    ("7. Итог", [
        "□ Дело открыто",
        "□ Заявление принято",
        "□ Сроки разъяснены",
        "□ Следующие шаги зафиксированы",
    ]),
]

for title, items in sections:
    story.append(Paragraph(title, styles["H1RU"]))
    data = [[Paragraph(item, styles["TextRU"])] for item in items]
    tbl = Table(data, colWidths=[180*mm])
    tbl.setStyle(TableStyle([
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 2),
        ("BOTTOMPADDING", (0,0), (-1,-1), 2),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 2 * mm))

story.append(Spacer(1, 2*mm))
story.append(Paragraph("Подпись нотариуса: ____________________    Дата: ____________________", styles["TextRU"]))
story.append(Paragraph("Комментарий: ______________________________________________________________________", styles["SmallRU"]))
story.append(Spacer(1, 2*mm))
story.append(Paragraph("Примечание: шаблон можно печатать и вкладывать в каждое наследственное дело.", styles["SmallRU"]))

doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=14*mm, rightMargin=14*mm, topMargin=12*mm, bottomMargin=12*mm)
doc.build(story)
print(OUT)
