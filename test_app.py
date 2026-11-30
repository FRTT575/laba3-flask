import io

import pytest
from PIL import Image

from app import izmenit_yarkost, prilozhenie, razobrat_yarkost


@pytest.fixture
def klient():
    prilozhenie.config["TESTING"] = True
    return prilozhenie.test_client()


def sdelat_kartinku(cvet):
    return Image.new("RGB", (20, 20), cvet)


def kartinka_v_fajl(kartinka, imya="test.png"):
    bufer = io.BytesIO()
    kartinka.save(bufer, format="PNG")
    bufer.seek(0)
    return (bufer, imya)


def test_glavnaya_otkryvaetsya(klient):
    otvet = klient.get("/")
    assert otvet.status_code == 200
    assert "<form" in otvet.get_data(as_text=True)


def test_yarkost_uvelichivaet_pikseli():
    novaya = izmenit_yarkost(sdelat_kartinku((100, 100, 100)), 50)
    assert novaya.getpixel((0, 0))[0] > 100


def test_yarkost_nol_ne_menyaet():
    novaya = izmenit_yarkost(sdelat_kartinku((100, 50, 10)), 0)
    assert novaya.getpixel((0, 0)) == (100, 50, 10)


def test_yarkost_ne_vyhodit_za_granicy():
    assert izmenit_yarkost(sdelat_kartinku((200, 200, 200)), 100).getpixel((0, 0)) == (255, 255, 255)
    assert izmenit_yarkost(sdelat_kartinku((50, 50, 50)), -100).getpixel((0, 0)) == (0, 0, 0)


@pytest.mark.parametrize(
    "tekst, ozhidaemoe",
    [("25", 25), ("150", 100), ("-150", -100), ("2.5", 2.5), ("", None), ("abc", None), ("nan", None)],
)
def test_razobrat_yarkost(tekst, ozhidaemoe):
    assert razobrat_yarkost(tekst) == ozhidaemoe


def test_post_bez_fajla(klient):
    otvet = klient.post("/", data={"yarkost": "10"}, content_type="multipart/form-data")
    assert otvet.status_code == 200
    assert "Выберите файл" in otvet.get_data(as_text=True)


def test_post_ne_kartinka(klient):
    dannye = {"kartinka": (io.BytesIO(b"eto ne kartinka"), "a.png"), "yarkost": "10"}
    otvet = klient.post("/", data=dannye, content_type="multipart/form-data")
    assert "Не удалось прочитать" in otvet.get_data(as_text=True)


def test_post_s_kartinkoj(klient):
    dannye = {"kartinka": kartinka_v_fajl(sdelat_kartinku((120, 80, 40))), "yarkost": "30"}
    otvet = klient.post("/", data=dannye, content_type="multipart/form-data")
    tekst = otvet.get_data(as_text=True)
    assert otvet.status_code == 200
    assert tekst.count("data:image/png;base64,") == 4  # две картинки и два графика
