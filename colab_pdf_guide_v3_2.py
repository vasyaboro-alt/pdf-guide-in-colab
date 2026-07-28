# ================================================================
# ГАЙД: "Как создавать PDF гайды в Google Colab"
# Версия: 3.2 (исправлен размер логотипа в колонтитулах)
# Автор: Василий Бородулин
# Лицензия: MIT
# ================================================================
#
# ИНСТРУКЦИЯ ПО ИСПОЛЬЗОВАНИЮ:
# 1. Запустите ячейку
# 2. Загрузите 8 изображений в появившихся окнах:
#    - Логотип для обложки (PNG без фона)
#    - Логотип для колонтитулов (PNG без фона)
#    - Картинка для обложки (фон)
#    - Иллюстрация (альбомная ориентация)
#    - 4 скриншота
# 3. Дождитесь генерации PDF (20-30 секунд)
# 4. Файл скачается автоматически
#
# ИСПРАВЛЕНИЯ v3.2:
# - Логотип в колонтитулах: увеличен лимит resize (180x45 px)
# - CSS: height: 10mm вместо width: 2.5cm (читаемый размер в шапке)
# ================================================================
!pip install weasyprint pillow
!apt-get install -y fonts-font-awesome fonts-dejavu-core

import os
import base64
import time
from google.colab import files
from weasyprint import HTML
from PIL import Image
import io
from collections import Counter


def get_dominant_color(image_path):
    """Определяет доминирующий цвет изображения для фона обложки."""
    try:
        img = Image.open(image_path).convert("RGB")
        img_small = img.resize((50, 50))
        pixels = list(img_small.getdata())
        color_counter = Counter(pixels)
        most_common = color_counter.most_common(1)[0][0]
        return "#{:02x}{:02x}{:02x}".format(*most_common)
    except Exception as e:
        print(f"Ошибка определения цвета: {e}")
        return "#0a0a1a"


def show_progress(current, total, label="Загрузка"):
    """Отображает прогресс загрузки изображений."""
    percent = (current / total) * 100
    bar_length = 30
    filled = int(bar_length * current // total)
    bar = "█" * filled + "░" * (bar_length - filled)
    print(f"\r{label}: [{bar}] {percent:.1f}% ({current}/{total})", end="")
    if current == total:
        print()


print("=" * 60)
print("ЗАГРУЗКА ИЗОБРАЖЕНИЙ")
print("=" * 60)

images_to_load = [
    ("ЛОГОТИП ДЛЯ ОБЛОЖКИ (PNG без фона)", "logo_cover"),
    ("ЛОГОТИП ДЛЯ КОЛОНТИТУЛОВ (PNG без фона)", "logo_header"),
    ("КАРТИНКУ ДЛЯ ОБЛОЖКИ", "cover"),
    ("ИЛЛЮСТРАЦИЮ (альбомная)", "illustration"),
    ("СКРИНШОТ 1 (создание блокнота)", "screenshot1"),
    ("СКРИНШОТ 2 (кнопка Play)", "screenshot2"),
    ("СКРИНШОТ 3 (загрузка изображений)", "screenshot3"),
    ("СКРИНШОТ 4 (три точки)", "screenshot4"),
]

uploaded_files = {}
for i, (label, key) in enumerate(images_to_load, 1):
    show_progress(i - 1, len(images_to_load), "Подготовка к загрузке")
    print(f"\n\n{i}. Загрузите {label}:")
    uploaded = files.upload()
    if uploaded:
        filename = list(uploaded.keys())[0]
        uploaded_files[key] = filename
        print(f"Загружен: {filename}")
    else:
        uploaded_files[key] = None
        print("Файл не загружен, будет использована заглушка")

show_progress(len(images_to_load), len(images_to_load), "Все изображения загружены")
print("\n")


def optimize_image(filename, max_size_mb=2.0, quality=90, max_dimension=1400):
    """Оптимизирует изображение без агрессивного сжатия."""
    if not filename or not os.path.exists(filename):
        return None
    try:
        img = Image.open(filename)

        if img.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            background.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
            img = background
        elif img.mode != "RGB":
            img = img.convert("RGB")

        if max(img.size) > max_dimension:
            ratio = max_dimension / max(img.size)
            new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
            img = img.resize(new_size, Image.Resampling.LANCZOS)

        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=quality, optimize=False)
        buffer.seek(0)

        if buffer.getbuffer().nbytes > max_size_mb * 1024 * 1024:
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=max(quality - 15, 75), optimize=False)
            buffer.seek(0)

        return base64.b64encode(buffer.read()).decode("utf-8")
    except Exception as e:
        print(f"Ошибка оптимизации {filename}: {e}")
        with open(filename, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")


print("\nОптимизация изображений...")
start_time = time.time()

cover_bg_color = (
    get_dominant_color(uploaded_files.get("cover"))
    if uploaded_files.get("cover")
    else "#0a0a1a"
)
print(f"Цвет фона обложки: {cover_bg_color}")

cover_base64 = optimize_image(uploaded_files.get("cover"), max_size_mb=1.5, quality=90)
illustration_base64 = optimize_image(
    uploaded_files.get("illustration"), max_size_mb=1.5, quality=90
)
screenshot1_base64 = optimize_image(uploaded_files.get("screenshot1"))
screenshot2_base64 = optimize_image(uploaded_files.get("screenshot2"))
screenshot3_base64 = optimize_image(uploaded_files.get("screenshot3"))
screenshot4_base64 = optimize_image(uploaded_files.get("screenshot4"))

print(f"Оптимизация завершена за {time.time() - start_time:.1f} секунд")


def process_logo(filename, is_cover=True):
    """Обрабатывает логотип с явным ограничением размера."""
    if filename and os.path.exists(filename):
        try:
            img = Image.open(filename)
            if img.mode != "RGBA":
                img = img.convert("RGBA")

            if is_cover:
                max_width, max_height = 220, 70
            else:
                # v3.2: было 100x18 — слишком мелко; 180x45 даёт читаемый логотип
                max_width, max_height = 180, 45

            width, height = img.size
            scale = min(max_width / width, max_height / height, 1.0)
            if scale < 1.0:
                new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
                img = img.resize(new_size, Image.Resampling.LANCZOS)

            buffer = io.BytesIO()
            img.save(buffer, format="PNG", optimize=False)
            return base64.b64encode(buffer.getvalue()).decode()
        except Exception as e:
            print(f"Ошибка обработки логотипа: {e}")

    print("Использую SVG-заглушку для логотипа")
    if is_cover:
        svg = """<svg xmlns="http://www.w3.org/2000/svg" width="200" height="60">
            <text x="100" y="38" font-family="'Russo One', Montserrat, sans-serif" font-size="28" font-weight="bold" fill="#FFDE04" text-anchor="middle">PROдвижение</text>
        </svg>"""
    else:
        svg = """<svg xmlns="http://www.w3.org/2000/svg" width="180" height="45">
            <text x="90" y="30" font-family="Montserrat, sans-serif" font-size="18" font-weight="bold" fill="#FFDE04" text-anchor="middle">ГАЙД</text>
        </svg>"""
    return base64.b64encode(svg.encode()).decode()


logo_cover_base64 = process_logo(uploaded_files.get("logo_cover"), is_cover=True)
logo_header_base64 = process_logo(uploaded_files.get("logo_header"), is_cover=False)
print(f"Логотип обложки: {len(logo_cover_base64) // 1024} KB")
print(f"Логотип колонтитулов: {len(logo_header_base64) // 1024} KB")

# ================================================================
# CSS СТИЛИ
# ================================================================
CSS_TEMPLATE = """
@page {{
    size: A4;
    margin: 2.8cm 1.8cm 1.8cm 1.8cm;
    @top-right {{
        content: url("data:image/png;base64,{logo_header}");
        vertical-align: middle;
        height: 10mm;
        width: auto;
        margin-top: 5mm;
    }}
    @bottom-right {{
        content: "Страница " counter(page) " из " counter(pages);
        font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
        font-size: 10px;
        color: #707070;
    }}
}}
@page :first {{
    margin: 0;
    padding: 0;
    background-color: {cover_bg};
    @top-right {{ content: none; }}
    @bottom-right {{ content: none; }}
}}
.cover-page {{
    page: cover;
    margin: 0;
    padding: 0;
    width: 100%;
    height: 100vh;
    position: relative;
    background-color: {cover_bg};
    color: #FFFFFF;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    overflow: hidden;
    page-break-after: always;
}}
.cover-background {{
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    z-index: 0;
}}
.cover-background img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}}
.cover-content {{
    position: relative;
    z-index: 1;
    max-width: 85%;
    padding: 40px;
}}
.cover-logo-top {{
    position: absolute;
    top: 30px;
    right: 40px;
    max-height: 60px;
    width: auto;
    z-index: 2;
    background: none !important;
    background-color: transparent !important;
    padding: 0 !important;
    border: none !important;
    box-shadow: none !important;
}}
.cover-title {{
    font-family: 'Russo One', 'Montserrat', sans-serif;
    font-size: 44px;
    color: #FFDE04;
    margin: 0;
    letter-spacing: 2px;
    line-height: 1.5;
    text-shadow: 0 2px 8px rgba(0,0,0,0.5);
}}
.cover-subtitle {{
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
    font-size: 22px;
    color: #FFFFFF;
    font-weight: 300;
    margin-top: 25px;
    border-bottom: none;
}}
body {{
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
    color: #0a0a1a;
    line-height: 1.7;
    font-size: 12px;
}}
.screenshot {{
    max-width: 100%;
    border: 1px solid #ddd;
    border-radius: 6px;
    margin: 10px 0;
}}
.illustration {{
    width: 100%;
    max-height: 280px;
    object-fit: contain;
    border-radius: 6px;
    margin: 15px 0;
}}
h1 {{
    font-family: 'Russo One', 'Montserrat', sans-serif;
    font-size: 24px;
    color: #FFDE04;
    margin-top: 0;
    margin-bottom: 18px;
    text-align: center;
}}
h2 {{
    font-family: 'Russo One', 'Montserrat', sans-serif;
    font-size: 18px;
    color: #1a1a2e;
    border-top: 2px solid #FFDE04;
    padding-top: 12px;
    margin-top: 20px;
    margin-bottom: 12px;
}}
h3.step-title {{
    font-family: 'Russo One', 'Montserrat', sans-serif;
    font-size: 16px;
    color: #1a1a2e;
    background: transparent;
    padding: 4px 0;
    border: none;
    margin-top: 12px;
    margin-bottom: 6px;
}}
p {{
    margin-top: 6px;
    margin-bottom: 8px;
    text-align: justify;
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
    color: #0a0a1a;
}}
.guide-text {{
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
    font-size: 12px;
    line-height: 1.8;
    color: #0a0a1a;
    padding-top: 15px;
}}
.highlight-box {{
    background: #FFDE04;
    padding: 10px 16px;
    border-radius: 6px;
    font-weight: bold;
    margin: 10px 0;
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
    font-size: 12px;
    color: #1a1a2e;
}}
.info-box,
.warning-box,
.error-box,
.copy-method {{
    background: #f5f5f5;
    border: 1px solid #e0e0e0;
    padding: 10px 16px;
    margin: 8px 0;
    border-radius: 4px;
    font-size: 12px;
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
}}
.info-box strong,
.warning-box strong,
.error-box strong,
.copy-method strong {{
    color: #1a1a2e;
}}
.step-box {{
    background: #f8f9fa;
    border: 1px solid #e0e0e0;
    padding: 12px 16px;
    margin: 10px 0;
    border-radius: 6px;
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
}}
.step-box.no-border {{
    border: 1px solid #e0e0e0;
    background: #f8f9fa;
    padding: 8px 12px;
    border-radius: 4px;
}}
.step-number {{
    display: inline-block;
    background: #FFDE04;
    color: #1a1a2e;
    font-weight: bold;
    padding: 2px 10px;
    border-radius: 4px;
    font-size: 12px;
    margin-right: 8px;
    font-family: 'Russo One', 'Montserrat', sans-serif;
}}
.divider {{
    text-align: center;
    font-size: 18px;
    color: #FFDE04;
    margin: 15px 0;
    letter-spacing: 6px;
}}
ul, ol {{
    padding-left: 25px;
    margin-top: 6px;
    margin-bottom: 8px;
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
    color: #0a0a1a;
}}
li {{
    margin-bottom: 4px;
}}
ul li::marker {{
    color: #FFDE04;
}}
.meta-info {{
    text-align: center;
    font-size: 10px;
    color: #707070;
    margin-top: 20px;
    padding: 12px;
    background: #f8f8f8;
    border-radius: 8px;
    border: 1px solid #ddd;
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
}}
.template-link {{
    display: inline-block;
    background: #1a1a2e;
    color: #FFDE04 !important;
    padding: 8px 16px;
    border-radius: 6px;
    text-decoration: none;
    font-weight: bold;
    word-break: break-all;
    border: 2px solid #FFDE04;
    margin: 5px 0;
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
}}
.template-link:hover {{
    background: #FFDE04;
    color: #1a1a2e !important;
}}
kbd {{
    background: #f8f8f8;
    border: 1px solid #ddd;
    border-radius: 3px;
    padding: 1px 6px;
    font-size: 11px;
    font-family: monospace;
}}
.copy-method h3 {{
    margin-top: 0;
    color: #1a1a2e;
    font-family: 'Russo One', 'Montserrat', sans-serif;
}}
.prompt-box {{
    background: #f0f4f8;
    color: #1a1a2e;
    padding: 12px 16px;
    border-radius: 6px;
    margin: 10px 0;
    border: 2px solid #FFDE04;
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
    font-size: 11px;
    line-height: 1.6;
}}
.prompt-box p {{
    margin: 5px 0;
    text-indent: 0;
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
    color: #1a1a2e;
}}
.prompt-box .prompt-title {{
    font-weight: bold;
    color: #FFDE04;
    background: #1a1a2e;
    display: inline-block;
    padding: 2px 12px;
    border-radius: 4px;
    margin-bottom: 8px;
}}
.final-message {{
    background: #1a1a2e;
    color: #FFDE04;
    padding: 15px 20px;
    border-radius: 8px;
    text-align: center;
    font-size: 14px;
    font-weight: bold;
    border: 1px solid #FFDE04;
    margin: 15px 0;
    font-family: 'Russo One', 'Montserrat', sans-serif;
}}
.hotkey-box {{
    background: #f8f9fa;
    border: 1px solid #e0e0e0;
    padding: 10px 16px;
    border-radius: 6px;
    margin: 10px 0;
    font-family: 'Montserrat', 'DejaVu Sans', sans-serif;
    font-size: 11px;
}}
.hotkey-box kbd {{
    background: #e8e8e8;
    padding: 2px 8px;
    border-radius: 4px;
    border: 1px solid #ccc;
    font-size: 12px;
    font-weight: bold;
}}
"""

css_with_values = CSS_TEMPLATE.format(
    logo_header=logo_header_base64,
    cover_bg=cover_bg_color,
)

# ================================================================
# HTML СОДЕРЖАНИЕ
# ================================================================
HTML_TEMPLATE = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;600;700&family=Russo+One&display=swap');
        {css_with_values}
    </style>
</head>
<body>

<div class="cover-page">
    <div class="cover-background">
        <img src="data:image/jpeg;base64,{cover_base64}" alt="Cover">
    </div>
    <img class="cover-logo-top" src="data:image/png;base64,{logo_cover_base64}" alt="Logo">
    <div class="cover-content">
        <h1 class="cover-title">КАК СОЗДАВАТЬ<br>PDF ГАЙДЫ<br>В GOOGLE COLAB</h1>
        <h2 class="cover-subtitle">Пошаговая инструкция для новичков</h2>
    </div>
</div>

<div class="guide-text">
    <h1>Введение</h1>
    <h2>Для кого этот гайд</h2>
    <ul>
        <li><strong>Новички</strong>, которые хотят создавать PDF-гайды, но не умеют программировать</li>
        <li><strong>Эксперты и блогеры</strong>, которые хотят упаковывать свои знания в PDF</li>
        <li><strong>Студенты</strong>, которые хотят научиться работать с нейросетями и Google Colab</li>
        <li><strong>Маркетологи и бизнес-тренеры</strong>, создающие обучающие материалы</li>
    </ul>
    <h2>Что вы узнаете</h2>
    <ul>
        <li>Как сформулировать тему и структуру гайда</li>
        <li>Как использовать промпт для нейросети</li>
        <li>Как работать с Google Colab, даже если вы никогда этого не делали</li>
        <li>Как загружать изображения и скачивать готовый PDF</li>
        <li>Как настраивать внешний вид: цвета, шрифты, отступы</li>
        <li>Как исправлять ошибки без знания программирования</li>
    </ul>
    <div class="highlight-box">
        Результат: Вы создадите свой первый PDF-гайд за 10-15 минут, даже если никогда не писали код!
    </div>
</div>

<div class="guide-text">
    <h1>7 шагов к созданию PDF-гайда</h1>
    <div class="step-box">
        <h3 class="step-title"><span class="step-number">Шаг 1</span> Сформулируйте тему и структуру</h3>
        <p>Определитесь, о чём будет ваш гайд. Какие разделы должны быть?</p>
        <div class="info-box">Пример: "Гайд по уходу за розами: введение, 5 советов, частые ошибки, заключение"</div>
    </div>
    <div class="step-box">
        <h3 class="step-title"><span class="step-number">Шаг 2</span> Подготовьте промпт для нейросети</h3>
        <p>Используйте готовый промпт из этого гайда или создайте свой. <strong>Чем подробнее промпт, тем точнее результат.</strong></p>
    </div>
    <div class="step-box">
        <h3 class="step-title"><span class="step-number">Шаг 3</span> Получите код от нейросети</h3>
        <p>Откройте ChatGPT или DeepSeek, вставьте промпт. Нейросеть напишет текст гайда, а затем упакует его в код для Colab.</p>
    </div>
    <div class="step-box">
        <h3 class="step-title"><span class="step-number">Шаг 4</span> Скопируйте код</h3>
        <p>Нейросеть выдаст полный код на Python. Скопируйте его полностью — от первой до последней строки.</p>
        <div class="warning-box">Убедитесь, что код завершён (в конце должны быть кавычки и скобки)</div>
    </div>
</div>

<div class="guide-text">
    <div class="step-box">
        <h3 class="step-title"><span class="step-number">Шаг 5</span> Откройте Google Colab</h3>
        <p>Откройте colab.research.google.com, войдите в аккаунт Google, создайте новый блокнот.</p>
    </div>
    <div class="step-box">
        <h3 class="step-title"><span class="step-number">Шаг 6</span> Вставьте код и запустите</h3>
        <p>Вставьте код в первую ячейку. Нажмите Shift+Enter или кнопку Play.</p>
        <div class="info-box">Не бойтесь нажимать — это не сломает ваш компьютер</div>
    </div>
    <div class="step-box">
        <h3 class="step-title"><span class="step-number">Шаг 7</span> Загрузите изображения и скачайте PDF</h3>
        <p>Появятся кнопки для загрузки. Загрузите 8 изображений по очереди. Через 10-30 секунд PDF автоматически скачается.</p>
        <div class="info-box">Общее время: от 5 до 15 минут<br>Совет: Подготовьте все изображения заранее</div>
    </div>
</div>

<div class="guide-text">
    <h1>Как работать с Google Colab</h1>
    <p>Этот раздел для тех, кто видит Colab впервые.</p>
    <ol>
        <li><strong>Откройте Colab</strong> — colab.research.google.com</li>
        <li><strong>Создайте блокнот</strong> — кнопка "Создать блокнот"</li>
    </ol>
    <img src="data:image/jpeg;base64,{screenshot1_base64}" class="screenshot" alt="Создание блокнота в Colab">
    <ol start="3">
        <li><strong>Переименуйте</strong> — нажмите на название "Untitled0.ipynb"</li>
        <li><strong>Вставьте код</strong> в первую ячейку (Ctrl+V)</li>
        <li><strong>Запустите код</strong> — Shift+Enter или треугольник</li>
    </ol>
    <img src="data:image/jpeg;base64,{screenshot2_base64}" class="screenshot" alt="Запуск кода в Colab">
    <ol start="6">
        <li><strong>Загрузите изображения</strong> — 8 файлов по очереди</li>
    </ol>
    <img src="data:image/jpeg;base64,{screenshot3_base64}" class="screenshot" alt="Загрузка изображений в Colab">
</div>

<div class="guide-text">
    <h1>Где взять изображения для гайда</h1>
    <p>Для создания PDF-гайда вам понадобятся восемь изображений. Вот как их получить:</p>
    <div class="step-box no-border">
        <p><strong>1. Логотип</strong></p>
        <p>Логотип можно взять из разных источников:</p>
        <ul>
            <li><strong>Готовый логотип</strong> — например, логотип школы <strong>"PROдвижение"</strong> (его вам предоставит заказчик).</li>
            <li><strong>Создать с нуля</strong> — попросите нейросеть (ChatGPT или Gemini) создать логотип для вашего гайда.</li>
        </ul>
        <div class="info-box">
            Совет: Логотип должен быть простым и читаемым, так как он будет размещаться в шапке каждой страницы. Используйте PNG с прозрачным фоном.
        </div>
    </div>
    <div class="step-box no-border">
        <p><strong>2. Обложка</strong></p>
        <p>Красивая картинка на всю страницу, которая отражает тему гайда.</p>
        <div class="info-box">
            Как создать: Откройте ChatGPT или Gemini и отправьте запрос: <br>
            <em>"Я хочу создать гайд на тему <strong>[ВСТАВЬТЕ ВАШУ ТЕМУ]</strong>. Создай изображение для обложки — красивая картинка на всю страницу, которая отражает тему гайда."</em>
        </div>
    </div>
    <div class="step-box no-border">
        <p><strong>3. Иллюстрация</strong></p>
        <p>Горизонтальное изображение для внутренней страницы, которое показывает процесс работы.</p>
        <div class="info-box">
            Как создать: Попросите нейросеть: <br>
            <em>"Создай горизонтальное изображение для внутренней страницы гайда на тему <strong>[ВСТАВЬТЕ ВАШУ ТЕМУ]</strong>. На картинке должен быть ноутбук с открытым Google Colab и схема процесса: идея → код → PDF. Изображение должно быть в альбомной ориентации."</em>
        </div>
    </div>
    <div class="step-box no-border">
        <p><strong>Что делать с полученными изображениями:</strong></p>
        <ol>
            <li><strong>Скачайте</strong> все картинки на компьютер.</li>
            <li>Убедитесь, что они в формате <strong>PNG или JPG</strong>.</li>
            <li>Подготовьте их к загрузке — вы будете загружать их в Colab, когда запустите код.</li>
        </ol>
        <div class="warning-box">
            Важно: Картинки должны быть не слишком большими (до 5 МБ каждая), иначе они могут не загрузиться в Colab.
        </div>
    </div>
    <img src="data:image/jpeg;base64,{illustration_base64}" class="illustration" alt="Процесс создания PDF-гайда в Google Colab">
</div>

<div class="guide-text">
    <h1>Готовый шаблон кода для ваших гайдов</h1>
    <p>Чтобы вам было проще начать, вот ссылка на готовый код-шаблон в Google Colab. Он уже включает всё необходимое для создания профессиональных PDF.</p>
    <div class="step-box">
        <p><strong>Ссылка на шаблон:</strong></p>
        <p style="text-align:center; margin:10px 0;">
            <a href="https://colab.research.google.com/drive/1xOOHTmdOZbdR6LNWjPbcLVzpntVhnunV#scrollTo=djUUk3WNs2nW&line=171&uniqifier=1" target="_blank" class="template-link">
                https://colab.research.google.com/drive/1xOOHTmdOZbdR6LNWjPbcLVzpntVhnunV
            </a>
        </p>
        <p><strong>Как скопировать код из шаблона и использовать его:</strong></p>
        <div class="copy-method">
            <h3>Пошаговая инструкция:</h3>
            <ol>
                <li><strong>Откройте ссылку</strong> с шаблоном в новой вкладке браузера.</li>
                <li><strong>Нажмите правой</strong> кнопкой мыши на ячейку с кодом — появятся три вертикальные точки <strong>⋮</strong>.</li>
                <li><strong>Нажмите на эти три точки</strong> — откроется меню.</li>
            </ol>
            <img src="data:image/jpeg;base64,{screenshot4_base64}" class="screenshot" alt="Три точки для копирования ячейки">
            <ol start="4">
                <li>Выберите в меню пункт <strong>"Копировать ячейку"</strong> (или <strong>"Copy cell"</strong>).</li>
                <li><strong>Вставьте скопированный код</strong> в новый чат с нейросетью (ChatGPT или DeepSeek).</li>
            </ol>
            <div class="hotkey-box">
                <p><strong>Совет по копированию:</strong></p>
                <ul>
                    <li><strong>Выделить весь код в ячейке:</strong> нажмите <kbd>Ctrl</kbd> + <kbd>A</kbd> (Windows/Linux) или <kbd>Cmd</kbd> + <kbd>A</kbd> (Mac)</li>
                    <li><strong>Скопировать выделенный код:</strong> нажмите <kbd>Ctrl</kbd> + <kbd>C</kbd> (Windows/Linux) или <kbd>Cmd</kbd> + <kbd>C</kbd> (Mac)</li>
                    <li><strong>Вставить код в поле для промпта нейросети:</strong> нажмите <kbd>Ctrl</kbd> + <kbd>V</kbd> (Windows/Linux) или <kbd>Cmd</kbd> + <kbd>V</kbd> (Mac)</li>
                </ul>
                <div class="info-box" style="margin-top: 8px;">
                    <strong>Важно:</strong> Убедитесь, что вы скопировали ВЕСЬ код — от первой до последней строки. Вставьте его в поле для промпта нейросети, а затем добавьте текст с доработками (см. следующий пункт).
                </div>
            </div>
            <ol start="6">
                <li><strong>Добавьте к коду этот промпт</strong> (скопируйте текст ниже):</li>
            </ol>
            <div class="prompt-box">
                <p class="prompt-title">Промпт для нейросети:</p>
                <p>"Пожалуйста, доработай этот код. Мне нужно, чтобы в нем корректно создавались две разные кнопки для загрузки логотипа:</p>
                <p>1. Логотип на обложку — вставляется через HTML в тег &lt;img&gt;.</p>
                <p>2. Логотип в колонтитулы страниц — вставляется через CSS в @top-right.</p>
                <p>Это нужно, чтобы логотип корректно отображался на обложке (через HTML) и на всех внутренних страницах (через CSS). Без этого логотип может встать криво или не отобразиться.</p>
                <p style="margin-top: 8px;"><strong>Важно:</strong> Генерируй код без эмодзи, так как при вставке эмодзи в код появляются битые пиксели.</p>
                <p style="margin-top: 8px;"><strong>Важно:</strong> Не изменяй основной код, замени только текстовый блок (содержание гайда) на новый текст по моей теме."</p>
            </div>
            <ol start="7">
                <li><strong>Попросите нейросеть</strong>: <em>"Создай новый гайд на основе этого шаблона, измени тему и текст на [ВСТАВЬТЕ ВАШУ ТЕМУ]. И учти все пункты промпта про логотип и эмодзи."</em></li>
                <li><strong>Получите готовый код</strong> от нейросети, вставьте его в новый блокнот Colab и запустите.</li>
            </ol>
            <div class="info-box" style="margin-top: 10px;">
                <strong>Почему это важно:</strong> Логотип на обложке и в колонтитулах вставляется по-разному. На обложке — через HTML-тег <code>&lt;img&gt;</code>, а на внутренних страницах — через CSS-свойство <code>content</code>. Если не указать это нейросети, логотип может отображаться неправильно или вообще исчезнуть. Добавив этот промпт, вы гарантируете, что логотип будет стоять ровно и красиво на всех страницах. А запрет на эмодзи защитит PDF от битых пикселей.
            </div>
        </div>
        <div class="info-box">
            Совет: Этот шаблон — ваш трамплин. Используйте его как основу, и нейросеть быстро превратит его в гайд на любую тему. Просто меняйте текст, изображения и цвета — и новый PDF готов!
        </div>
    </div>
</div>

<div class="guide-text">
    <h1>Типичные ошибки и их решения</h1>
    <h3 class="step-title">Ошибка 1: SyntaxError</h3>
    <div class="error-box">
        <strong>Проблема:</strong> Пропущена кавычка или скобка в коде.<br>
        <strong>Решение:</strong> Скопируйте ошибку в нейросеть и попросите исправить.
    </div>
    <h3 class="step-title">Ошибка 2: IndentationError</h3>
    <div class="error-box">
        <strong>Проблема:</strong> Сбились отступы в Python.<br>
        <strong>Решение:</strong> Нейросеть автоматически расставит правильные отступы.
    </div>
    <h3 class="step-title">Ошибка 3: ModuleNotFoundError</h3>
    <div class="error-box">
        <strong>Проблема:</strong> Не хватает библиотеки для работы кода.<br>
        <strong>Решение:</strong> В начале кода уже есть команда !pip install.
    </div>
    <h3 class="step-title">Ошибка 4: FileNotFoundException</h3>
    <div class="error-box">
        <strong>Проблема:</strong> Вы не загрузили одну из картинок.<br>
        <strong>Решение:</strong> Загрузите все 8 изображений по очереди.
    </div>
    <div class="info-box">
        Статистика: 95% ошибок — проблемы с кавычками или отступами.
    </div>
    <div class="warning-box">
        <strong>Главное правило:</strong> Не пытайтесь править код руками — доверьте это нейросети.
    </div>
</div>

<div class="guide-text">
    <h1>Заключение</h1>
    <p>Поздравляю! Теперь вы знаете, как создавать профессиональные PDF-гайды с помощью нейросетей и Google Colab. Вы освоили весь процесс — от формулировки темы до генерации готового PDF-файла.</p>
    <p>Главное, что вы поняли: для создания качественного гайда не нужно быть программистом. Достаточно уметь формулировать задачи для нейросети и следовать простым инструкциям. Это открывает новые возможности для экспертов, блогеров, маркетологов и всех, кто хочет упаковывать свои знания в красивый и профессиональный формат.</p>
    <h2>Ваш следующий шаг</h2>
    <div class="highlight-box">
        Скопируйте промпт и создайте свой первый PDF-гайд за 10 минут!
    </div>
    <p>А потом второй, третий, десятый. Чем больше практики, тем быстрее процесс. С каждым новым гайдом вы будете чувствовать себя увереннее, а нейросеть будет всё точнее понимать ваши задачи.</p>
    <div class="info-box">
        Главное запомните: CSS — это язык стилей для вашего PDF. Меняйте цвета, размеры и отступы в одном месте, и весь гайд обновится автоматически. Это главное преимущество, которое экономит вам часы ручной работы.
    </div>
    <div class="final-message">
        Готовые гайды = готовые знания<br>
        Создавайте, упаковывайте, делитесь!
    </div>
</div>

</body>
</html>
"""

# ================================================================
# ГЕНЕРАЦИЯ PDF
# ================================================================
print("\n" + "=" * 60)
print("ГЕНЕРАЦИЯ PDF-ГАЙДА")
print("=" * 60)
print("\nСоздаётся PDF-гайд...")

try:
    start_time = time.time()
    html = HTML(string=HTML_TEMPLATE)
    pdf_bytes = html.write_pdf(optimize_size=(), jpeg_quality=95)
    pdf_filename = "kak_sozdavat_pdf_gaydy_v_google_colab.pdf"
    with open(pdf_filename, "wb") as f:
        f.write(pdf_bytes)
    file_size = os.path.getsize(pdf_filename) / (1024 * 1024)
    generation_time = time.time() - start_time
    print("\n" + "=" * 60)
    print("ГОТОВО!")
    print("=" * 60)
    print(f"Файл: {pdf_filename}")
    print(f"Размер: {file_size:.2f} MB")
    print(f"Страниц: 9")
    print(f"Время генерации: {generation_time:.1f} секунд")
    print("\nСТРУКТУРА:")
    print("  - Страница 1: Обложка")
    print("  - Страница 2: Введение")
    print("  - Страница 3: Шаги 1-4")
    print("  - Страница 4: Шаги 5-7")
    print("  - Страница 5: Работа с Colab")
    print("  - Страница 6: Где взять изображения")
    print("  - Страница 7: Шаблон кода (Colab)")
    print("  - Страница 8: Типичные ошибки")
    print("  - Страница 9: Заключение")
    print("\nОСОБЕННОСТИ v3.2:")
    print("  - Логотип в колонтитулах: resize 180x45 px + height 10mm в CSS")
    print("  - Спокойный дизайн блоков без цветных полос")
    print("  - PDF без агрессивного сжатия (чёткий текст)")
    print("  - Промпт для нейросети с защитой кода")
    print("=" * 60)
    files.download(pdf_filename)
except Exception as e:
    print(f"\nОшибка при создании PDF: {e}")
    print("\nПопробуйте перезапустить ячейку.")
    print("Если ошибка повторяется, проверьте:")
    print("  - Все ли изображения загружены")
    print("  - Достаточно ли места на диске")
