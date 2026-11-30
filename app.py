import base64
import io
import math

import numpy as np
from flask import Flask, render_template, request
from matplotlib.figure import Figure
from PIL import Image, ImageOps, UnidentifiedImageError

prilozhenie = Flask(__name__)
prilozhenie.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # файл не больше 8 МБ

MAKS_RAZMER = (1000, 1000)  # большие картинки уменьшаем, чтобы страница не тормозила
YARKOST_MIN = -100
YARKOST_MAKS = 100


def razobrat_yarkost(tekst):
    """Превращает текст из формы в число от -100 до 100.

    Значение вне диапазона подправляется до ближайшей границы.
    Если ввод не число, возвращает None (изменение игнорируется).
    """
    try:
        znachenie = float(tekst)
    except ValueError:
        return None
    if not math.isfinite(znachenie):
        return None
    return max(YARKOST_MIN, min(YARKOST_MAKS, znachenie))


def otkryt_kartinku(fajl):
    """Открывает загруженный файл как RGB-картинку (с учётом поворота из EXIF)."""
    kartinka = Image.open(fajl)
    kartinka = ImageOps.exif_transpose(kartinka)
    kartinka = kartinka.convert("RGB")
    kartinka.thumbnail(MAKS_RAZMER)  # только уменьшает, не увеличивает
    return kartinka


def izmenit_yarkost(kartinka, yarkost):
    """Сдвигает яркость каждого пикселя.

    yarkost от -100 до 100 (проценты от 255): +100 даёт белую картинку,
    -100 даёт чёрную, 0 оставляет без изменений.
    """
    sdvig = yarkost / 100 * 255
    massiv = np.asarray(kartinka, dtype=np.float32) + sdvig
    massiv = np.clip(np.rint(massiv), 0, 255).astype(np.uint8)
    return Image.fromarray(massiv)


def bajty_v_base64(bajty):
    return "data:image/png;base64," + base64.b64encode(bajty).decode("ascii")


def kartinka_v_base64(kartinka):
    """Картинка в виде строки, которую можно вставить прямо в тег img."""
    bufer = io.BytesIO()
    kartinka.save(bufer, format="PNG")
    return bajty_v_base64(bufer.getvalue())


def postroit_gistogrammu(kartinka, zagolovok):
    """График распределения цветов: сколько пикселей имеет каждое значение R, G, B."""
    massiv = np.asarray(kartinka)
    figura = Figure(figsize=(6, 3.2))
    osi = figura.subplots()
    for nomer, cvet, nazvanie in ((0, "red", "R"), (1, "green", "G"), (2, "blue", "B")):
        chastoty = np.bincount(massiv[:, :, nomer].ravel(), minlength=256)
        osi.plot(range(256), chastoty, color=cvet, label=nazvanie, linewidth=1)
    osi.set_title(zagolovok)
    osi.set_xlabel("Значение цвета (0-255)")
    osi.set_ylabel("Число пикселей")
    osi.set_xlim(0, 255)
    osi.legend()
    figura.tight_layout()
    bufer = io.BytesIO()
    figura.savefig(bufer, format="png", dpi=100)
    return bajty_v_base64(bufer.getvalue())


@prilozhenie.route("/", methods=["GET", "POST"])
def glavnaya():
    rezultat = None
    oshibka = None
    yarkost = 0

    if request.method == "POST":
        fajl = request.files.get("kartinka")
        yarkost_vvod = razobrat_yarkost(request.form.get("yarkost", ""))

        if fajl is None or fajl.filename == "":
            oshibka = "Выберите файл с картинкой."
        elif yarkost_vvod is None:
            oshibka = "Введите яркость числом."
        else:
            yarkost = yarkost_vvod
            try:
                ishodnaya = otkryt_kartinku(fajl)
            except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
                oshibka = "Не удалось прочитать файл как картинку."
            else:
                novaya = izmenit_yarkost(ishodnaya, yarkost)
                rezultat = {
                    "ishodnaya": kartinka_v_base64(ishodnaya),
                    "novaya": kartinka_v_base64(novaya),
                    "gistogramma_ishodnoj": postroit_gistogrammu(ishodnaya, "Исходная картинка"),
                    "gistogramma_novoj": postroit_gistogrammu(novaya, "Полученная картинка"),
                }

    return render_template("index.html", rezultat=rezultat, oshibka=oshibka, yarkost=yarkost)


if __name__ == "__main__":
    prilozhenie.run(debug=True, port=5000)
