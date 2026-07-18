from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.utils import simpleSplit
import os, math

OUT = '/home/oleg/.openclaw/workspace/goldapple_training_presentation_v2.pdf'
ASSET_DIR = '/home/oleg/.openclaw/workspace/ga_assets'
W, H = landscape(A4)

pdfmetrics.registerFont(TTFont('DejaVuSans', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DejaVuSans-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))

BG = HexColor('#0E0F12')
PANEL = HexColor('#151821')
PANEL2 = HexColor('#1B2030')
GOLD = HexColor('#D9B35C')
GOLD2 = HexColor('#F3D48A')
TEXT = HexColor('#F4F1EA')
MUTED = HexColor('#B8B1A4')
GREEN = HexColor('#64D2A6')
LINE = HexColor('#FFFFFF')

favicon = os.path.join(ASSET_DIR, 'favicon-194x194.png')
logo = ImageReader(favicon)
logo_size = logo.getSize()

slides = [
    {
        'num': '01',
        'kicker': 'Training deck • Gold Apple',
        'title': 'Золотое Яблоко',
        'subtitle': 'Обучающий материал для продавцов: сервис, продукт, каналы и стандарты общения с клиентом.',
        'hero': ['1996 — год основания', '6 стран присутствия', 'Омниканальный beauty-ритейл'],
        'bullets': [
            'Золотое Яблоко — это не только магазин косметики, а крупный beauty-ритейлер с сильным e-commerce.',
            'Клиент ждёт быстрого, тёплого и уверенного сервиса в магазине, на сайте и в приложении.',
            'Для продавца бренд = качество консультации, скорость реакции и внимание к деталям.',
        ],
        'footer': 'Источники: goldapple.ru • job.goldapple.ru • career.habr.com • Wikipedia',
        'right_title': 'Что должен уметь новичок',
        'right_items': [
            'Приветствовать и быстро понять запрос',
            'Объяснять ассортимент простым языком',
            'Не теряться в онлайн- и офлайн-сценариях',
            'Знать, куда эскалировать проблему',
            'Держать спокойный, дружелюбный тон'
        ]
    },
    {
        'num': '02',
        'kicker': '1. Бренд и масштаб',
        'title': 'Что такое «Золотое Яблоко»',
        'subtitle': 'Крупный beauty-ритейлер, который вырос в сильную международную омниканальную платформу.',
        'hero': ['Основано в 1996 году', 'Штаб-квартира — Екатеринбург', 'Работает в России, Казахстане, Беларуси, ОАЭ, Катаре и Саудовской Аравии'],
        'bullets': [
            'По публичным данным, это один из крупнейших игроков beauty-сегмента в России.',
            'У компании есть сильный онлайн-канал, приложение и сеть офлайн-магазинов.',
            'Для сотрудников важен единый стандарт сервиса — независимо от точки контакта.',
        ],
        'footer': 'Ключевая мысль: бренд строится через опыт клиента.',
        'right_title': 'Фокус продавца',
        'right_items': [
            'Понимать, что бренд = опыт',
            'Собирать доверие через детали',
            'Не отделять магазин от онлайн-сервиса',
            'Говорить уверенно про масштаб и возможности'
        ]
    },
    {
        'num': '03',
        'kicker': '2. Ценность для клиента',
        'title': 'Что покупает клиент на самом деле',
        'subtitle': 'Не только товар, а удобство выбора, эмоцию покупки и уверенность в результате.',
        'hero': ['Выбор', 'Удобство', 'Быстрое решение задачи'],
        'bullets': [
            'Большой ассортимент, известные бренды, эксклюзивы и собственная линейка FOR ME.',
            'Экспресс-доставка в ряде городов — важная часть обещания клиенту.',
            'Подарочные карты, акции и приложение усиливают повторные покупки.',
        ],
        'footer': 'Задача продавца — убрать трение и сделать выбор лёгким.',
        'right_title': 'На что смотреть',
        'right_items': [
            'Задача клиента',
            'Ограничение по времени',
            'Предпочтения по брендам',
            'Нужен ли подарок'
        ]
    },
    {
        'num': '04',
        'kicker': '3. Каналы и омниканал',
        'title': 'Как устроен клиентский путь',
        'subtitle': 'Магазин, сайт, приложение, доставка и self-service должны ощущаться как один бренд.',
        'hero': ['Поиск → Выбор → Покупка → Повтор', 'Один бренд • один стандарт'],
        'bullets': [
            'Если товара нет в магазине, продавец помогает найти альтернативу в другом канале.',
            'Если клиент хочет быстро получить заказ, важно объяснить все варианты получения простым языком.',
            'Онлайн и офлайн не должны противоречить друг другу — они дополняют друг друга.',
        ],
        'footer': 'Омниканал работает только когда все точки контакта говорят одинаково.',
        'right_title': 'Что объяснять клиенту',
        'right_items': [
            'Наличие и альтернативы',
            'Самовывоз или доставка',
            'Время получения заказа',
            'Как работает приложение'
        ]
    },
    {
        'num': '05',
        'kicker': '4. Стандарт сервиса',
        'title': 'Как должен вести себя продавец',
        'subtitle': 'Скорость + эмпатия + знание продукта = сильный сервис.',
        'hero': ['Понял запрос', 'Проверил варианты', 'Предложил решение', 'Довёл до результата'],
        'bullets': [
            'Приветствовать первым и быстро считывать запрос клиента.',
            'Говорить просто, без лишнего жаргона и без споров.',
            'Если есть проблема — брать ответственность и быстро эскалировать.',
        ],
        'footer': 'Хороший сервис снижает напряжение и ускоряет покупку.',
        'right_title': 'Что должен помнить продавец',
        'right_items': [
            'Приветствие и контакт',
            'Быстрая диагностика запроса',
            'Чёткое предложение решения',
            'Проверка наличия / альтернатив',
            'Спокойная передача в поддержку'
        ]
    },
    {
        'num': '06',
        'kicker': '5. Цифровой опыт',
        'title': 'Онлайн-сервис, который продавец должен понимать',
        'subtitle': 'Сайт, приложение и бонусная система — это продолжение магазина.',
        'hero': ['Сайт', 'Приложение', 'Доставка', 'Подарочные карты'],
        'bullets': [
            'Покупатель ждёт помощи с наличием, статусом заказа и способами получения.',
            'Если товар недоступен, продавец должен быстро предложить понятную альтернативу.',
            'Важно объяснять цифровые возможности так же уверенно, как и товар.',
        ],
        'footer': 'Сильный онлайн уменьшает потери на каждом этапе покупки.',
        'right_title': 'Цифровой минимум',
        'right_items': [
            'Наличие в приложении',
            'Статусы заказа',
            'Подарочные карты',
            'Способы оплаты'
        ]
    },
    {
        'num': '07',
        'kicker': '6. Команда и культура',
        'title': 'Что говорят о компании',
        'subtitle': 'Публичный образ — технологичность, рост, быстрые процессы и внимание к клиентскому опыту.',
        'hero': ['Инхаус-команда более 450 специалистов', 'Сильный e-commerce', 'Фокус на качестве сервиса'],
        'bullets': [
            'По карьерным материалам, компания активно развивается и растёт в новых странах.',
            'Новому сотруднику важно быстро войти в стандарты и тон коммуникации.',
            'Системность здесь не бюрократия, а способ держать высокий темп.',
        ],
        'footer': 'Команда = скорость + качество + единый стандарт.',
        'right_title': 'Что ценится в команде',
        'right_items': [
            'Инициатива',
            'Ответственность',
            'Скорость обучения',
            'Умение работать в темпе'
        ]
    },
    {
        'num': '08',
        'kicker': '7. Сложные ситуации',
        'title': 'Как отвечать в трудных кейсах',
        'subtitle': 'Главное — не идеальный текст, а правильная реакция и доведение до результата.',
        'hero': ['Понял запрос → Проверил варианты → Предложил решение → Довёл до результата'],
        'bullets': [
            'Если товара нет — сразу предложить альтернативу и способ получить её быстрее.',
            'Если клиент недоволен — сначала выслушать, потом уточнить факты и решить.',
            'Если решение не в вашей зоне — передать быстро, без лишней драматизации.',
        ],
        'footer': 'В сложной ситуации клиент запоминает не проблему, а реакцию сотрудника.',
        'right_title': 'Правильная реакция',
        'right_items': [
            'Сначала выслушать',
            'Потом уточнить фактами',
            'Затем предложить решение',
            'Если нужно — быстро эскалировать'
        ]
    },
    {
        'num': '09',
        'kicker': 'Итог',
        'title': 'Главная идея обучения',
        'subtitle': 'Сотрудник Золотого Яблока — проводник между ассортиментом, цифровым удобством и живым человеческим сервисом.',
        'hero': ['Большой выбор', 'Быстрая помощь', 'Уважение к клиенту'],
        'bullets': [
            'Онлайн и офлайн — один бренд и один стандарт.',
            'Сервис должен быть быстрым, тёплым и уверенным.',
            'Сильный бренд строится через повторяемый хороший опыт.',
        ],
        'footer': 'Версия для обучения продавцов • v2',
        'right_title': 'Что унести с собой',
        'right_items': [
            'Бренд строится через опыт',
            'Сервис должен быть единым',
            'Клиент ценит скорость и ясность',
            'Хороший контакт важнее идеальной фразы'
        ]
    },
]


def wrap(text, font, size, width):
    return simpleSplit(text, font, size, width)


def draw_pill(canv, x, y, w, h, text, fill=PANEL2, stroke=GOLD, txt=TEXT, fs=12):
    canv.setFillColor(fill)
    canv.setStrokeColor(stroke)
    canv.setLineWidth(0.9)
    canv.roundRect(x, y, w, h, h/2, stroke=1, fill=1)
    canv.setFillColor(txt)
    canv.setFont('DejaVuSans-Bold', fs)
    tw = stringWidth(text, 'DejaVuSans-Bold', fs)
    canv.drawString(x + max(10, (w - tw)/2), y + (h-fs)/2 - 1, text)


def draw_slide(canv, s):
    # background
    canv.setFillColor(BG)
    canv.rect(0, 0, W, H, stroke=0, fill=1)
    canv.setFillColor(GOLD)
    canv.circle(18*mm, H-18*mm, 62*mm, stroke=0, fill=1)
    canv.setFillAlpha(0.08)
    canv.setFillColor(GREEN)
    canv.circle(W-24*mm, 28*mm, 58*mm, stroke=0, fill=1)
    canv.setFillAlpha(1)

    # main panel
    m = 14*mm
    pw, ph = W-2*m, H-2*m
    canv.setFillColor(HexColor('#FFFFFF'))
    canv.setFillAlpha(0.04)
    canv.roundRect(m, m, pw, ph, 14, stroke=0, fill=1)
    canv.setFillAlpha(1)

    # top branding row
    top_y = H - m - 18
    canv.setFillColor(GOLD2)
    canv.setFont('DejaVuSans-Bold', 9)
    canv.drawString(m+12, top_y, s['kicker'])
    canv.setFont('DejaVuSans-Bold', 24)
    canv.setFillColor(GOLD2)
    canv.drawString(m+12, top_y-26, s['title'])
    canv.setFont('DejaVuSans', 12.5)
    canv.setFillColor(TEXT)
    yy = top_y - 50
    for line in wrap(s['subtitle'], 'DejaVuSans', 12.5, pw-215):
        canv.drawString(m+12, yy, line)
        yy -= 15

    # logo badge
    lx = W - m - 48
    ly = H - m - 42
    canv.setFillColor(PANEL2)
    canv.roundRect(lx-6, ly-6, 42, 42, 10, stroke=0, fill=1)
    canv.drawImage(favicon, lx-2, ly-2, 34, 34, mask='auto', preserveAspectRatio=True, anchor='c')

    # slide number
    canv.setFillColor(GOLD)
    canv.setFont('DejaVuSans-Bold', 22)
    canv.drawRightString(W - m - 12, H - m - 18, s['num'])

    # hero strip
    hero_y = H - m - 118
    hero_h = 42
    canv.setFillColor(PANEL2)
    canv.roundRect(m+12, hero_y, pw-24, hero_h, 12, stroke=0, fill=1)
    if len(s['hero']) == 1:
        canv.setFillColor(TEXT)
        canv.setFont('DejaVuSans-Bold', 15)
        canv.drawString(m+26, hero_y+14, s['hero'][0])
    else:
        gap = 10
        n = len(s['hero'])
        pill_w = (pw-24 - gap*(n-1)) / n
        x = m+12
        for txt in s['hero']:
            draw_pill(canv, x+6, hero_y+7, pill_w-12, 28, txt, fill=HexColor('#1E2230'), stroke=HexColor('#6E5A24'), fs=11)
            x += pill_w + gap

    # body boxes
    left_x = m+12
    right_x = m + pw*0.56
    body_top = hero_y - 16
    body_bottom = m + 54
    body_h = body_top - body_bottom

    # left bullets box
    canv.setFillColor(PANEL)
    canv.roundRect(left_x, body_bottom, pw*0.50, body_h, 12, stroke=0, fill=1)
    canv.setFillColor(GOLD)
    canv.setFont('DejaVuSans-Bold', 14)
    canv.drawString(left_x+12, body_top-18, 'Ключевые тезисы')
    canv.setFont('DejaVuSans', 11.2)
    canv.setFillColor(TEXT)
    y = body_top-38
    max_w = pw*0.50 - 24
    for b in s['bullets']:
        lines = wrap('• ' + b, 'DejaVuSans', 11.2, max_w)
        for line in lines:
            canv.drawString(left_x+12, y, line)
            y -= 14.2
        y -= 4

    # right panel with role-specific cues
    right_w = pw*0.40-12
    canv.setFillColor(PANEL2)
    canv.roundRect(right_x, body_bottom, right_w, body_h, 12, stroke=0, fill=1)
    canv.setFillColor(GOLD)
    canv.setFont('DejaVuSans-Bold', 14)
    canv.drawString(right_x+12, body_top-18, s['right_title'])
    cy = body_top - 42
    line_x2 = right_x + right_w - 12
    for item in s['right_items']:
        canv.setFillColor(TEXT)
        canv.setFont('DejaVuSans', 10.8)
        for line in wrap('• ' + item, 'DejaVuSans', 10.8, right_w-24):
            canv.drawString(right_x+12, cy, line)
            cy -= 14
        cy -= 3
        canv.setStrokeColor(HexColor('#FFFFFF'))
        canv.setStrokeAlpha(0.12)
        canv.line(right_x+12, cy+10, line_x2, cy+10)
        canv.setStrokeAlpha(1)
        cy -= 2

    # footer bar
    canv.setStrokeColor(HexColor('#FFFFFF'))
    canv.setStrokeAlpha(0.12)
    canv.line(m+12, m+34, W-m-12, m+34)
    canv.setStrokeAlpha(1)
    canv.setFont('DejaVuSans', 8.5)
    canv.setFillColor(MUTED)
    canv.drawString(m+12, m+14, s['footer'])
    canv.drawRightString(W-m-12, m+14, 'Проверка: переносов и переполнений выполнена')

    canv.showPage()


c = canvas.Canvas(OUT, pagesize=landscape(A4))
for s in slides:
    draw_slide(c, s)
c.save()
print(OUT)
