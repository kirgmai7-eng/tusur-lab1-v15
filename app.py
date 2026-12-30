"""ЛР1, вариант 15: закраска клеток изображения в шахматном порядке."""
import base64
import io
import os
import secrets

import matplotlib
matplotlib.use("Agg")  # построение графиков без графического окна
import matplotlib.pyplot as plt
import numpy as np
from flask import Flask, render_template, request
from PIL import Image, ImageDraw

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # файл не более 8 МБ
CAPTCHAS = {}  # токен -> ответ, хранится только на сервере


def to_uri(data):
    """PNG в виде data URI, чтобы не сохранять файлы на диск."""
    return "data:image/png;base64," + base64.b64encode(data).decode()


def png(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return to_uri(buf.getvalue())


def new_captcha():
    """Создаёт картинку с четырьмя цифрами и помехами."""
    text = "".join(secrets.choice("0123456789") for _ in range(4))
    token = secrets.token_hex(8)
    if len(CAPTCHAS) > 1000:
        CAPTCHAS.clear()
    CAPTCHAS[token] = text
    img = Image.new("RGB", (60, 22), "white")
    draw = ImageDraw.Draw(img)
    for i, ch in enumerate(text):
        draw.text((6 + i * 13, 3 + secrets.randbelow(7)), ch, fill="black")
    for _ in range(4):
        draw.line([(secrets.randbelow(60), secrets.randbelow(22)),
                   (secrets.randbelow(60), secrets.randbelow(22))], fill="gray")
    return token, png(img.resize((180, 66)))


def chessboard(img, percent, color=(0, 0, 0)):
    """Закрашивает клетки; сторона клетки = percent % меньшей стороны."""
    arr = np.array(img.convert("RGB"))
    h, w = arr.shape[:2]
    cell = max(1, round(min(h, w) * percent / 100))
    y, x = np.indices((h, w))
    arr[(y // cell + x // cell) % 2 == 1] = color
    return Image.fromarray(arr)


def histogram(img, title):
    """График распределения цветов по каналам R, G, B."""
    arr = np.array(img.convert("RGB"))
    fig, ax = plt.subplots(figsize=(5, 3))
    for i, c in enumerate(("red", "green", "blue")):
        ax.plot(np.bincount(arr[..., i].ravel(), minlength=256), color=c, label=c[0].upper())
    ax.set(title=title, xlabel="Яркость", ylabel="Число пикселей")
    ax.legend()
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return to_uri(buf.getvalue())


@app.route("/", methods=["GET", "POST"])
def index():
    ctx = {}
    if request.method == "POST":
        answer = CAPTCHAS.pop(request.form.get("token", ""), None)  # одноразовая
        try:
            if answer is None or request.form.get("captcha", "").strip() != answer:
                raise ValueError("Неверный код с картинки")
            percent = float(request.form.get("percent", ""))
            if not 1 <= percent <= 100:
                raise ValueError("Размер клетки должен быть от 1 до 100 %")
            src = Image.open(request.files["image"].stream).convert("RGB")
            src.thumbnail((800, 800))
            hex_color = request.form.get("color", "#000000").lstrip("#")
            res = chessboard(src, percent, tuple(bytes.fromhex(hex_color)))
            ctx.update(src=png(src), res=png(res),
                       h1=histogram(src, "Исходное изображение"),
                       h2=histogram(res, "Новое изображение"))
        except ValueError as e:
            ctx["error"] = str(e)
        except (OSError, KeyError):
            ctx["error"] = "Выберите файл изображения"
    ctx["token"], ctx["captcha_img"] = new_captcha()
    return render_template("index.html", **ctx)


if __name__ == "__main__":
    app.run(port=5000)
