import csv
import os
import re
import sqlite3
from datetime import datetime, timedelta
import flet as ft
from fpdf import FPDF

DB_NAME = "who_fitrack.db"
IKON_ADI = "fitrack_diyet.ico"


def diyet_ikonu_olustur(dosya_adi=IKON_ADI):
    try:
        from PIL import Image, ImageDraw

        img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Krem arka plan ve yeşil çerçeve
        d.rounded_rectangle(
            [12, 12, 244, 244],
            radius=56,
            fill=(255, 248, 231, 255),
            outline=(46, 125, 50, 255),
            width=8,
        )
        # Yeşil elma gövdesi
        d.ellipse([54, 84, 158, 202], fill=(76, 175, 80, 255))
        d.ellipse([102, 84, 202, 202], fill=(67, 160, 71, 255))
        # Elma sapı ve yaprağı
        d.polygon([(128, 86), (132, 52), (144, 54), (136, 88)], fill=(121, 85, 72, 255))
        d.ellipse([136, 46, 178, 72], fill=(139, 195, 74, 255))
        # Kalori / enerji şimşeği
        d.polygon(
            [(128, 116), (106, 154), (120, 154), (114, 184), (148, 144), (132, 144)],
            fill=(255, 152, 0, 255),
        )
        img.save(
            dosya_adi,
            format="ICO",
            sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)],
        )
    except Exception:
        pass


# (100g veya 1 standart porsiyon/bardak bazında: kalori, meyve_sebze_g, seker_g, toplam_yag_g, doymus_yag_g, trans_yag_g, sodyum_mg)
BESIN_VERITABANI = {
    # --- KAHVALTILIKLAR ---
    "yumurta": (75, 0, 0.2, 5.0, 1.6, 0.0, 70),
    "haşlanmış yumurta": (75, 0, 0.2, 5.0, 1.6, 0.0, 70),
    "sahanda yumurta": (135, 0, 0.2, 10.5, 3.2, 0.0, 160),
    "rafadan yumurta": (75, 0, 0.2, 5.0, 1.6, 0.0, 70),
    "çırpılmış yumurta": (145, 0, 0.8, 11.0, 3.8, 0.1, 175),
    "omlet": (155, 0, 0.5, 11.5, 3.6, 0.0, 185),
    "peynirli omlet": (210, 0, 0.8, 15.5, 6.2, 0.1, 290),
    "sebzeli omlet": (175, 65, 2.0, 12.0, 3.6, 0.0, 210),
    "menemen": (180, 85, 3.0, 12.0, 3.0, 0.0, 320),
    "sucuklu yumurta": (265, 0, 0.5, 21.0, 8.2, 0.3, 520),
    "pastırmalı yumurta": (220, 0, 0.3, 15.5, 5.8, 0.2, 580),
    "mıhlama": (380, 0, 1.0, 31.0, 18.5, 0.6, 540),
    "kuymak": (380, 0, 1.0, 31.0, 18.5, 0.6, 540),
    "ekmek": (65, 0, 1.2, 0.8, 0.2, 0.0, 130),
    "beyaz ekmek": (70, 0, 1.4, 0.8, 0.2, 0.0, 140),
    "tam buğday ekmek": (60, 0, 1.0, 0.9, 0.2, 0.0, 120),
    "kepek ekmeği": (58, 0, 0.9, 0.8, 0.1, 0.0, 125),
    "çavdar ekmeği": (62, 0, 0.9, 0.8, 0.1, 0.0, 125),
    "ekşi mayalı ekmek": (68, 0, 0.8, 0.7, 0.1, 0.0, 135),
    "baget ekmek": (135, 0, 1.5, 1.0, 0.2, 0.0, 260),
    "tost ekmeği": (75, 0, 1.8, 1.1, 0.2, 0.0, 150),
    "lavaş": (150, 0, 1.5, 1.5, 0.3, 0.0, 290),
    "bazlama": (215, 0, 1.8, 1.5, 0.3, 0.0, 360),
    "pide ekmeği": (140, 0, 1.5, 1.2, 0.2, 0.0, 240),
    "peynir": (95, 0, 0.5, 7.5, 4.8, 0.1, 250),
    "beyaz peynir": (95, 0, 0.5, 7.5, 4.8, 0.1, 260),
    "kaşar peyniri": (110, 0, 0.3, 8.8, 5.5, 0.2, 220),
    "eski kaşar": (120, 0, 0.2, 9.5, 6.0, 0.2, 250),
    "tulum peyniri": (115, 0, 0.4, 9.2, 5.8, 0.2, 310),
    "lor peyniri": (85, 0, 1.5, 3.5, 2.0, 0.0, 140),
    "süzme peynir": (90, 0, 1.2, 6.8, 4.2, 0.1, 210),
    "labne": (75, 0, 1.2, 6.5, 4.0, 0.1, 110),
    "krem peynir": (85, 0, 1.4, 7.8, 4.9, 0.2, 130),
    "cheddar": (115, 0, 0.2, 9.5, 6.0, 0.2, 185),
    "mozzarella": (85, 0, 0.4, 6.3, 3.9, 0.1, 175),
    "parmesan": (110, 0, 0.1, 7.3, 4.6, 0.1, 390),
    "çökelek": (80, 0, 1.5, 2.8, 1.6, 0.0, 190),
    "hellim": (130, 0, 0.5, 10.2, 6.5, 0.2, 340),
    "tereyağı": (72, 0, 0.0, 8.1, 5.1, 0.3, 65),
    "kaymak": (145, 0, 1.2, 15.0, 9.5, 0.4, 25),
    "zeytin": (45, 0, 0.0, 4.5, 0.6, 0.0, 310),
    "siyah zeytin": (50, 0, 0.0, 5.0, 0.7, 0.0, 330),
    "yeşil zeytin": (40, 0, 0.0, 4.0, 0.5, 0.0, 350),
    "zeytin ezmesi": (65, 0, 0.2, 6.5, 0.9, 0.0, 360),
    "bal": (64, 0, 17.0, 0.0, 0.0, 0.0, 1),
    "reçel": (55, 0, 13.5, 0.0, 0.0, 0.0, 5),
    "pekmez": (58, 0, 14.0, 0.0, 0.0, 0.0, 8),
    "akçaağaç şurubu": (52, 0, 12.0, 0.0, 0.0, 0.0, 2),
    "tahin": (118, 0, 0.1, 10.6, 1.5, 0.0, 2),
    "tahin pekmez": (145, 0, 11.0, 8.5, 1.2, 0.0, 6),
    "fıstık ezmesi": (120, 0, 1.8, 10.0, 2.0, 0.0, 85),
    "fındık kreması": (135, 0, 11.5, 8.5, 2.8, 0.1, 15),
    "nutella": (135, 0, 11.5, 8.5, 2.8, 0.1, 15),
    "sucuk": (165, 0, 0.5, 14.0, 5.8, 0.3, 460),
    "salam": (120, 0, 0.8, 10.0, 4.0, 0.2, 410),
    "sosis": (140, 0, 1.0, 11.5, 4.5, 0.2, 430),
    "pastırma": (95, 0, 0.2, 4.5, 1.8, 0.1, 520),
    "jambon": (70, 0, 0.6, 3.0, 1.0, 0.0, 380),
    "yulaf": (150, 0, 0.5, 2.8, 0.5, 0.0, 2),
    "yulaf ezmesi": (150, 0, 0.5, 2.8, 0.5, 0.0, 2),
    "müsli": (185, 15, 7.5, 4.5, 0.9, 0.0, 55),
    "granola": (210, 0, 8.5, 7.5, 1.5, 0.0, 65),
    "cornflakes": (140, 0, 4.5, 0.5, 0.1, 0.0, 190),
    "krep": (145, 0, 3.5, 5.5, 1.8, 0.1, 160),
    "pankek": (165, 0, 5.5, 5.8, 1.9, 0.1, 195),
    "waffle": (290, 0, 14.0, 14.0, 5.5, 0.2, 320),
    "kruvasan": (275, 0, 6.0, 14.5, 8.5, 0.3, 290),
    "croissant": (275, 0, 6.0, 14.5, 8.5, 0.3, 290),
    "simit": (275, 0, 2.5, 6.5, 1.2, 0.1, 490),
    "açma": (330, 0, 6.5, 18.0, 8.5, 0.5, 420),
    "poğaça": (290, 0, 3.5, 16.0, 7.5, 0.5, 440),
    "peynirli poğaça": (305, 0, 3.2, 17.0, 8.0, 0.5, 480),
    "patatesli poğaça": (295, 15, 3.5, 15.5, 7.0, 0.4, 450),
    "börek": (310, 0, 1.8, 18.0, 7.2, 0.5, 480),
    "su böreği": (325, 0, 1.5, 19.0, 8.5, 0.4, 510),
    "sigara böreği": (145, 0, 0.8, 8.5, 3.2, 0.2, 220),
    "kol böreği": (335, 0, 1.8, 19.5, 7.8, 0.5, 500),
    "gözleme": (340, 25, 2.0, 14.5, 5.8, 0.3, 520),
    "tost": (260, 15, 2.0, 11.0, 5.8, 0.2, 520),
    "kaşarlı tost": (275, 0, 2.2, 12.0, 6.8, 0.2, 510),
    "karışık tost": (320, 10, 2.5, 16.5, 7.8, 0.3, 640),
    "sandviç": (285, 30, 3.0, 10.5, 4.2, 0.1, 540),
    "avokado tost": (250, 70, 2.0, 14.0, 2.2, 0.0, 310),
    "eggs benedict": (410, 10, 2.5, 28.0, 12.5, 0.4, 690),
    "shakshuka": (195, 110, 4.5, 12.5, 2.8, 0.0, 340),

    # --- SEBZELER & SALATALAR ---
    "domates": (22, 100, 2.6, 0.2, 0.0, 0.0, 5),
    "salatalık": (15, 100, 1.7, 0.1, 0.0, 0.0, 2),
    "biber": (20, 80, 2.4, 0.2, 0.0, 0.0, 3),
    "yeşil biber": (20, 80, 2.4, 0.2, 0.0, 0.0, 3),
    "kapya biber": (28, 90, 4.2, 0.3, 0.0, 0.0, 4),
    "yeşillik": (18, 100, 1.0, 0.2, 0.0, 0.0, 15),
    "marul": (15, 100, 0.8, 0.2, 0.0, 0.0, 18),
    "roka": (20, 100, 1.5, 0.4, 0.0, 0.0, 22),
    "maydanoz": (22, 80, 0.6, 0.4, 0.0, 0.0, 30),
    "havuç": (41, 100, 4.7, 0.2, 0.0, 0.0, 69),
    "turp": (16, 100, 1.9, 0.1, 0.0, 0.0, 39),
    "soğan": (40, 100, 4.2, 0.1, 0.0, 0.0, 4),
    "avokado": (160, 100, 0.7, 15.0, 2.1, 0.0, 7),
    "kuşkonmaz": (25, 100, 1.8, 0.2, 0.0, 0.0, 5),
    "brüksel lahanası": (43, 100, 2.2, 0.3, 0.1, 0.0, 25),
    "mantar": (28, 100, 2.0, 0.4, 0.1, 0.0, 10),
    "salata": (65, 150, 3.0, 4.5, 0.6, 0.0, 140),
    "mevsim salata": (70, 160, 3.2, 4.8, 0.7, 0.0, 150),
    "çoban salata": (85, 170, 3.8, 5.5, 0.8, 0.0, 190),
    "yeşil salata": (55, 150, 2.0, 4.2, 0.6, 0.0, 120),
    "gavurdağı salatası": (145, 160, 5.5, 11.5, 1.3, 0.0, 220),
    "sezar salata": (290, 110, 3.5, 19.0, 4.5, 0.1, 560),
    "yunan salatası": (165, 160, 4.0, 12.5, 3.8, 0.0, 390),
    "greek salad": (165, 160, 4.0, 12.5, 3.8, 0.0, 390),
    "caprese salata": (220, 120, 3.2, 16.5, 6.8, 0.1, 310),
    "ton balıklı salata": (210, 140, 2.8, 10.5, 1.5, 0.0, 410),
    "tavuklu salata": (230, 140, 2.8, 11.0, 1.8, 0.0, 340),
    "rus salatası": (240, 80, 4.0, 19.0, 2.8, 0.2, 420),
    "kısır": (215, 65, 2.5, 8.5, 1.1, 0.0, 390),
    "tabbouleh": (165, 120, 2.5, 7.5, 1.0, 0.0, 290),
    "piyaz": (195, 75, 2.2, 7.5, 1.0, 0.0, 340),
    "cacık": (85, 60, 4.5, 4.0, 2.2, 0.0, 210),
    "tzatziki": (95, 50, 4.0, 5.0, 2.5, 0.0, 230),
    "haydari": (145, 10, 2.5, 12.0, 6.5, 0.1, 280),
    "humus": (180, 15, 1.2, 10.5, 1.4, 0.0, 320),
    "baba ganuş": (135, 120, 3.5, 9.5, 1.3, 0.0, 290),
    "guacamole": (165, 110, 1.5, 14.5, 2.0, 0.0, 240),
    "coleslaw": (185, 100, 8.5, 14.0, 2.2, 0.1, 270),

    # --- ÇORBALAR ---
    "mercimek çorbası": (135, 30, 1.5, 4.2, 0.8, 0.0, 480),
    "kırmızı mercimek çorbası": (135, 30, 1.5, 4.2, 0.8, 0.0, 480),
    "ezogelin çorbası": (140, 25, 1.8, 4.5, 0.9, 0.0, 490),
    "domates çorbası": (110, 60, 4.5, 3.5, 1.2, 0.0, 460),
    "yayla çorbası": (130, 0, 2.5, 4.8, 2.1, 0.0, 450),
    "yoğurt çorbası": (130, 0, 2.5, 4.8, 2.1, 0.0, 450),
    "tarhana çorbası": (145, 20, 2.2, 4.5, 1.4, 0.0, 510),
    "tavuk suyu çorba": (115, 15, 1.0, 3.5, 1.0, 0.0, 490),
    "şehriye çorbası": (120, 15, 1.2, 3.2, 0.8, 0.0, 470),
    "sebze çorbası": (95, 110, 3.2, 3.0, 0.6, 0.0, 420),
    "brokoli çorbası": (105, 120, 2.8, 4.2, 1.5, 0.0, 430),
    "mantar çorbası": (125, 50, 2.2, 6.5, 2.8, 0.1, 480),
    "balkabağı çorbası": (115, 120, 5.5, 3.8, 1.4, 0.0, 390),
    "soğan çorbası": (165, 80, 4.5, 7.5, 3.8, 0.1, 540),
    "minestrone": (130, 110, 3.5, 3.5, 0.7, 0.0, 480),
    "miso çorbası": (65, 20, 1.5, 2.0, 0.3, 0.0, 620),
    "ramen": (435, 40, 3.5, 17.5, 6.8, 0.2, 1180),
    "pho": (350, 50, 3.0, 8.5, 2.8, 0.1, 980),
    "tom yum": (145, 45, 3.0, 4.5, 1.2, 0.0, 790),
    "gazpacho": (85, 160, 5.5, 3.5, 0.5, 0.0, 340),
    "işkembe çorbası": (165, 0, 0.8, 9.5, 4.2, 0.2, 560),
    "kelle paça": (210, 0, 0.5, 14.0, 6.2, 0.3, 590),
    "çorba": (125, 25, 1.5, 4.0, 0.9, 0.0, 470),

    # --- ANA YEMEKLER: ET, TAVUK, BALIK ---
    "tavuk": (165, 0, 0.0, 3.6, 1.0, 0.0, 75),
    "tavuk göğsü": (165, 0, 0.0, 3.6, 1.0, 0.0, 75),
    "haşlanmış tavuk": (155, 0, 0.0, 3.2, 0.9, 0.0, 70),
    "ızgara tavuk": (175, 0, 0.0, 4.5, 1.2, 0.0, 120),
    "tavuk but": (215, 0, 0.0, 11.0, 3.1, 0.0, 95),
    "tavuk kanat": (260, 0, 0.0, 17.5, 4.8, 0.1, 140),
    "tavuk sote": (195, 45, 1.5, 8.5, 2.0, 0.0, 310),
    "köri soslu tavuk": (265, 15, 2.5, 14.5, 6.5, 0.1, 410),
    "chicken tikka masala": (345, 40, 4.8, 21.0, 9.5, 0.2, 640),
    "butter chicken": (370, 30, 5.2, 24.0, 11.5, 0.3, 660),
    "tavuk tandoori": (220, 10, 1.2, 9.5, 2.5, 0.0, 480),
    "teriyaki tavuk": (255, 15, 9.5, 7.5, 1.8, 0.0, 680),
    "tatlı ekşi tavuk": (310, 35, 16.5, 12.0, 2.4, 0.1, 590),
    "tavuk şinitzel": (285, 0, 1.2, 15.0, 3.2, 0.2, 460),
    "tavuk nugget": (290, 0, 1.0, 17.5, 3.8, 0.3, 510),
    "tavuk döner": (260, 20, 1.0, 13.0, 3.8, 0.2, 540),
    "shawarma": (330, 30, 2.0, 17.5, 5.5, 0.2, 640),
    "fajita": (315, 75, 3.5, 13.5, 3.8, 0.1, 560),
    "tavuk fajita": (295, 75, 3.5, 11.5, 3.0, 0.1, 540),
    "hindi": (150, 0, 0.0, 2.5, 0.7, 0.0, 70),
    "hindi füme": (95, 0, 0.8, 2.0, 0.6, 0.0, 420),
    "köfte": (240, 0, 0.5, 16.0, 6.5, 0.3, 420),
    "ızgara köfte": (235, 0, 0.5, 15.5, 6.2, 0.3, 410),
    "sulu köfte": (215, 40, 1.8, 12.0, 4.8, 0.2, 440),
    "izmir köfte": (265, 65, 2.5, 16.5, 6.2, 0.3, 480),
    "kadınbudu köfte": (280, 0, 1.2, 18.0, 6.5, 0.3, 450),
    "içli köfte": (245, 0, 1.0, 13.5, 4.5, 0.2, 390),
    "isveç köfte": (295, 0, 1.8, 20.5, 8.8, 0.3, 510),
    "kırmızı et": (250, 0, 0.0, 17.0, 7.0, 0.4, 70),
    "dana eti": (240, 0, 0.0, 15.5, 6.5, 0.4, 72),
    "kuzu eti": (275, 0, 0.0, 20.0, 8.8, 0.5, 75),
    "biftek": (245, 0, 0.0, 15.0, 6.2, 0.3, 85),
    "steak": (260, 0, 0.0, 16.5, 6.8, 0.3, 95),
    "antrikot": (270, 0, 0.0, 18.5, 7.8, 0.4, 90),
    "bonfile": (220, 0, 0.0, 12.0, 4.8, 0.3, 80),
    "et sote": (230, 40, 1.5, 14.0, 5.5, 0.3, 350),
    "beef stroganoff": (340, 35, 2.5, 21.5, 9.2, 0.3, 580),
    "gulaş": (255, 65, 3.0, 13.0, 4.8, 0.2, 520),
    "tas kebabı": (255, 45, 2.0, 15.5, 6.2, 0.3, 410),
    "orman kebabı": (245, 75, 2.8, 14.0, 5.4, 0.3, 420),
    "hünkar beğendi": (340, 40, 3.2, 22.0, 10.5, 0.4, 510),
    "ali nazik": (310, 65, 3.0, 20.0, 8.8, 0.3, 480),
    "adana kebap": (360, 15, 1.0, 27.0, 11.5, 0.5, 620),
    "urfa kebap": (350, 15, 1.0, 26.0, 11.0, 0.5, 590),
    "iskender": (580, 20, 4.5, 34.0, 16.5, 0.7, 1150),
    "et döner": (310, 20, 1.0, 19.0, 8.5, 0.4, 590),
    "tantuni": (320, 30, 1.5, 16.0, 5.5, 0.2, 610),
    "ciğer": (220, 15, 0.5, 11.0, 3.8, 0.2, 320),
    "kıyma": (255, 0, 0.0, 18.0, 7.5, 0.4, 75),
    "balık": (180, 0, 0.0, 8.0, 1.8, 0.0, 80),
    "ızgara balık": (175, 0, 0.0, 7.5, 1.7, 0.0, 110),
    "somon": (208, 0, 0.0, 13.0, 3.1, 0.0, 60),
    "ızgara somon": (215, 0, 0.0, 13.5, 3.2, 0.0, 85),
    "levrek": (145, 0, 0.0, 4.5, 1.0, 0.0, 85),
    "çipura": (155, 0, 0.0, 5.5, 1.3, 0.0, 90),
    "hamsi": (210, 0, 0.0, 11.5, 2.8, 0.1, 140),
    "hamsi tava": (290, 0, 0.5, 19.0, 3.8, 0.2, 260),
    "palamut": (195, 0, 0.0, 9.5, 2.4, 0.0, 95),
    "istavrit": (185, 0, 0.0, 8.5, 2.0, 0.0, 110),
    "ton balığı": (130, 0, 0.0, 2.5, 0.6, 0.0, 290),
    "fish and chips": (540, 0, 1.5, 28.0, 5.2, 0.6, 780),
    "karides": (115, 0, 0.0, 1.8, 0.4, 0.0, 220),
    "kalamar": (195, 0, 0.5, 9.5, 1.8, 0.2, 340),
    "sushi": (220, 25, 4.5, 3.5, 0.7, 0.0, 480),
    "suşi": (220, 25, 4.5, 3.5, 0.7, 0.0, 480),
    "sashimi": (140, 0, 0.0, 4.5, 0.9, 0.0, 90),

    # --- BAKLİYAT & SEBZE YEMEKLERİ ---
    "kuru fasulye": (215, 30, 2.0, 6.0, 1.2, 0.0, 430),
    "nohut": (210, 20, 2.5, 5.8, 1.0, 0.0, 410),
    "yeşil mercimek": (195, 25, 1.8, 4.5, 0.8, 0.0, 390),
    "mercimek": (195, 25, 1.8, 4.5, 0.8, 0.0, 390),
    "barbunya": (205, 35, 2.5, 7.5, 1.1, 0.0, 380),
    "bezelye": (155, 110, 4.8, 5.5, 1.0, 0.0, 360),
    "falafel": (245, 30, 1.5, 13.5, 1.8, 0.1, 410),
    "tofu": (120, 0, 0.8, 6.5, 1.0, 0.0, 15),
    "edamame": (125, 80, 2.2, 5.2, 0.6, 0.0, 120),
    "karnıyarık": (240, 140, 4.5, 15.0, 4.2, 0.1, 460),
    "imambayıldı": (185, 160, 5.5, 12.5, 1.8, 0.0, 360),
    "musakka": (235, 130, 4.2, 14.5, 4.5, 0.1, 450),
    "ratatouille": (125, 180, 5.5, 6.5, 0.9, 0.0, 290),
    "patlıcan kebabı": (260, 120, 3.8, 16.5, 6.2, 0.2, 470),
    "taze fasulye": (115, 170, 4.5, 5.5, 0.8, 0.0, 310),
    "zeytinyağlı taze fasulye": (120, 175, 4.8, 6.2, 0.9, 0.0, 300),
    "ıspanak": (110, 180, 2.0, 5.0, 0.9, 0.0, 330),
    "ıspanak yemeği": (115, 180, 2.0, 5.5, 1.0, 0.0, 340),
    "kabak yemeği": (95, 170, 3.5, 4.5, 0.7, 0.0, 290),
    "mücver": (190, 95, 2.5, 11.5, 2.4, 0.1, 340),
    "pırasa": (125, 170, 4.5, 5.8, 0.8, 0.0, 310),
    "kereviz": (115, 165, 3.5, 5.2, 0.7, 0.0, 330),
    "enginar": (130, 160, 3.0, 6.5, 0.9, 0.0, 290),
    "bamya": (110, 165, 3.8, 4.8, 0.7, 0.0, 320),
    "brokoli": (55, 150, 2.2, 1.2, 0.2, 0.0, 65),
    "karnabahar": (95, 160, 3.0, 4.5, 0.8, 0.0, 280),
    "türlü": (135, 165, 4.5, 6.5, 1.2, 0.0, 360),
    "dolma": (185, 85, 2.5, 7.5, 1.8, 0.0, 410),
    "biber dolması": (185, 90, 2.8, 7.2, 1.6, 0.0, 400),
    "sarma": (175, 65, 2.0, 7.5, 1.2, 0.0, 430),
    "yaprak sarma": (175, 65, 2.0, 7.5, 1.2, 0.0, 430),
    "lahana sarması": (165, 85, 2.5, 6.8, 1.4, 0.0, 410),
    "sebze yemeği": (120, 160, 4.5, 5.5, 0.9, 0.0, 340),
    "zeytinyağlı": (135, 160, 4.5, 7.0, 1.0, 0.0, 320),

    # --- PİLAV, MAKARNA & DÜNYA HAMUR İŞLERİ / FAST FOOD ---
    "pilav": (210, 0, 0.2, 6.5, 2.5, 0.1, 310),
    "pirinç pilavı": (210, 0, 0.2, 6.5, 2.5, 0.1, 310),
    "basmati pilav": (185, 0, 0.2, 2.5, 0.5, 0.0, 190),
    "bulgur pilavı": (175, 20, 0.8, 4.5, 0.8, 0.0, 280),
    "kinoa": (165, 0, 0.8, 2.6, 0.3, 0.0, 15),
    "kuskus": (180, 10, 0.5, 1.5, 0.3, 0.0, 180),
    "şehriyeli pilav": (215, 0, 0.3, 6.8, 2.6, 0.1, 320),
    "nohutlu pilav": (235, 10, 0.6, 7.0, 2.4, 0.1, 340),
    "tavuklu pilav": (265, 0, 0.4, 8.2, 2.6, 0.1, 370),
    "risotto": (310, 20, 1.5, 11.5, 5.2, 0.1, 540),
    "paella": (340, 45, 2.0, 11.0, 2.4, 0.0, 620),
    "biryani": (350, 25, 2.2, 13.5, 4.2, 0.1, 580),
    "noodle": (290, 35, 3.0, 9.5, 2.2, 0.1, 690),
    "pad thai": (385, 45, 8.5, 14.5, 2.8, 0.1, 780),
    "makarna": (220, 0, 1.0, 5.0, 1.2, 0.0, 240),
    "sade makarna": (205, 0, 0.8, 4.2, 0.9, 0.0, 210),
    "salçalı makarna": (225, 25, 2.2, 5.5, 1.1, 0.0, 340),
    "kıymalı makarna": (290, 20, 2.0, 11.5, 4.2, 0.2, 410),
    "bolonez": (310, 30, 3.2, 12.5, 4.5, 0.2, 460),
    "karbonara": (395, 0, 1.5, 21.0, 9.8, 0.3, 610),
    "alfredo": (410, 0, 2.2, 23.5, 12.5, 0.3, 590),
    "pesto makarna": (345, 15, 1.5, 17.5, 3.8, 0.0, 440),
    "peynirli makarna": (275, 0, 1.5, 10.5, 5.2, 0.1, 390),
    "mac and cheese": (380, 0, 3.5, 19.5, 10.5, 0.3, 640),
    "lazanya": (360, 30, 4.5, 18.5, 8.8, 0.3, 620),
    "ravioli": (295, 10, 2.0, 11.0, 4.8, 0.1, 470),
    "gnocchi": (255, 0, 1.5, 6.5, 2.5, 0.1, 390),
    "soslu makarna": (250, 20, 2.5, 8.5, 2.8, 0.1, 380),
    "spagetti": (225, 15, 1.5, 5.2, 1.2, 0.0, 260),
    "erişte": (230, 0, 1.0, 6.5, 2.2, 0.1, 250),
    "mantı": (340, 0, 2.0, 12.0, 5.2, 0.2, 580),
    "gyoza": (215, 30, 1.5, 7.5, 1.8, 0.1, 440),
    "dim sum": (210, 20, 1.5, 7.0, 1.8, 0.1, 430),
    "lahmacun": (240, 45, 2.5, 8.5, 3.5, 0.2, 540),
    "pide": (380, 20, 3.0, 14.0, 6.5, 0.3, 680),
    "kıymalı pide": (410, 25, 2.8, 16.5, 7.2, 0.3, 710),
    "kaşarlı pide": (395, 0, 2.5, 16.0, 8.5, 0.3, 690),
    "kuşbaşılı pide": (405, 30, 3.0, 15.0, 6.8, 0.3, 700),
    "hamburger": (480, 25, 7.5, 24.0, 9.5, 0.8, 880),
    "cheeseburger": (530, 25, 8.0, 28.0, 12.0, 0.9, 980),
    "hot dog": (315, 0, 4.5, 18.5, 6.8, 0.4, 740),
    "pizza": (320, 25, 4.0, 13.0, 6.0, 0.3, 690),
    "margarita pizza": (285, 30, 3.5, 10.5, 5.2, 0.2, 590),
    "taco": (225, 35, 2.0, 11.5, 4.2, 0.2, 430),
    "burrito": (490, 65, 4.5, 18.5, 7.2, 0.3, 940),
    "quesadilla": (390, 20, 2.5, 21.5, 10.5, 0.3, 720),
    "nachos": (360, 25, 2.0, 20.5, 6.8, 0.3, 610),
    "wrap": (340, 45, 3.0, 13.5, 4.2, 0.1, 630),
    "patates kızartması": (310, 0, 0.5, 15.0, 2.5, 0.4, 260),
    "patates": (130, 0, 1.0, 1.5, 0.3, 0.0, 45),
    "haşlanmış patates": (115, 0, 1.0, 0.2, 0.0, 0.0, 10),
    "patates püresi": (165, 0, 1.8, 6.5, 3.8, 0.1, 290),
    "kumpir": (520, 60, 4.5, 24.0, 11.0, 0.4, 790),
    "çiğ köfte": (195, 35, 2.0, 4.5, 0.6, 0.0, 480),

    # --- MEYVELER ---
    "muz": (105, 115, 14.0, 0.4, 0.1, 0.0, 1),
    "elma": (72, 140, 14.0, 0.2, 0.0, 0.0, 1),
    "portakal": (65, 130, 12.0, 0.2, 0.0, 0.0, 0),
    "mandalina": (50, 100, 9.5, 0.2, 0.0, 0.0, 1),
    "çilek": (45, 140, 7.0, 0.4, 0.0, 0.0, 1),
    "yaban mersini": (57, 100, 10.0, 0.3, 0.0, 0.0, 1),
    "ahududu": (52, 100, 4.4, 0.7, 0.0, 0.0, 1),
    "üzüm": (70, 100, 15.5, 0.2, 0.0, 0.0, 2),
    "karpuz": (60, 200, 12.0, 0.3, 0.0, 0.0, 2),
    "kavun": (65, 180, 14.0, 0.3, 0.0, 0.0, 25),
    "armut": (80, 140, 13.5, 0.2, 0.0, 0.0, 1),
    "şeftali": (60, 150, 12.5, 0.4, 0.0, 0.0, 0),
    "kayısı": (48, 100, 9.2, 0.4, 0.0, 0.0, 1),
    "kiraz": (63, 100, 12.8, 0.2, 0.0, 0.0, 0),
    "erik": (46, 100, 9.9, 0.3, 0.0, 0.0, 0),
    "nar": (83, 100, 13.7, 1.2, 0.1, 0.0, 3),
    "kivi": (45, 75, 6.7, 0.4, 0.0, 0.0, 2),
    "ananas": (50, 100, 9.9, 0.1, 0.0, 0.0, 1),
    "mango": (75, 120, 16.0, 0.4, 0.1, 0.0, 2),
    "papaya": (45, 100, 7.8, 0.3, 0.1, 0.0, 8),
    "incir": (74, 100, 16.3, 0.3, 0.0, 0.0, 1),
    "hurma": (65, 0, 15.0, 0.1, 0.0, 0.0, 0),
    "kuru kayısı": (72, 0, 16.0, 0.2, 0.0, 0.0, 3),
    "kuru üzüm": (85, 0, 18.0, 0.1, 0.0, 0.0, 3),

    # --- KURUYEMİŞLER, ATIŞTIRMALIKLAR & DÜNYA TATLILARI ---
    "badem": (170, 0, 1.2, 15.0, 1.1, 0.0, 0),
    "ceviz": (185, 0, 0.7, 18.5, 1.7, 0.0, 1),
    "fındık": (175, 0, 1.2, 17.0, 1.3, 0.0, 0),
    "antep fıstığı": (168, 0, 2.3, 13.5, 1.7, 0.0, 2),
    "yer fıstığı": (170, 0, 1.4, 14.8, 2.1, 0.0, 5),
    "kaju": (165, 0, 1.8, 13.2, 2.3, 0.0, 4),
    "leblebi": (110, 0, 1.5, 1.8, 0.2, 0.0, 12),
    "kabak çekirdeği": (165, 0, 0.4, 14.0, 2.5, 0.0, 5),
    "ay çekirdeği": (175, 0, 0.8, 15.2, 1.6, 0.0, 3),
    "çikolata": (160, 0, 14.0, 9.5, 5.8, 0.1, 25),
    "bitter çikolata": (150, 0, 7.5, 11.0, 6.5, 0.0, 8),
    "sütlü çikolata": (165, 0, 15.5, 9.5, 5.8, 0.1, 28),
    "gofret": (175, 0, 13.5, 9.0, 4.8, 0.2, 45),
    "bisküvi": (140, 0, 8.5, 6.0, 2.8, 0.2, 130),
    "kraker": (135, 0, 2.0, 5.5, 2.2, 0.2, 240),
    "cips": (270, 0, 1.5, 17.5, 4.5, 0.3, 340),
    "patlamış mısır": (145, 0, 0.4, 6.5, 1.2, 0.0, 220),
    "kek": (240, 0, 18.0, 11.0, 3.8, 0.3, 210),
    "muffin": (220, 0, 14.0, 9.5, 2.5, 0.1, 180),
    "cupcake": (260, 0, 22.0, 12.0, 4.8, 0.2, 195),
    "donut": (285, 0, 16.0, 15.5, 7.2, 0.4, 240),
    "kurabiye": (180, 0, 11.0, 8.5, 3.5, 0.2, 120),
    "brownie": (290, 0, 22.0, 16.0, 7.5, 0.3, 160),
    "cheesecake": (350, 0, 24.0, 23.0, 13.5, 0.5, 240),
    "tiramisu": (310, 0, 21.0, 18.0, 10.5, 0.4, 150),
    "panna cotta": (275, 0, 19.0, 18.5, 11.0, 0.3, 75),
    "creme brulee": (320, 0, 23.0, 22.0, 13.0, 0.3, 85),
    "macaron": (95, 0, 11.0, 4.2, 1.2, 0.0, 25),
    "profiterol": (295, 0, 21.0, 17.5, 8.5, 0.3, 140),
    "ekler": (265, 0, 18.5, 15.0, 7.2, 0.2, 130),
    "mochi": (145, 0, 16.0, 1.2, 0.3, 0.0, 35),
    "churros": (280, 0, 15.0, 16.5, 4.2, 0.3, 240),
    "baklava": (330, 0, 22.0, 18.0, 7.5, 0.4, 140),
    "künefe": (420, 0, 28.0, 22.0, 11.5, 0.5, 290),
    "sütlaç": (235, 0, 21.0, 5.5, 3.2, 0.1, 95),
    "kazandibi": (245, 0, 22.0, 6.0, 3.5, 0.1, 105),
    "muhallebi": (215, 0, 19.0, 5.5, 3.2, 0.1, 95),
    "puding": (210, 0, 20.0, 5.0, 2.8, 0.1, 110),
    "dondurma": (185, 0, 18.0, 8.5, 5.2, 0.2, 65),
    "gelato": (165, 0, 17.0, 6.0, 3.6, 0.1, 55),
    "helva": (260, 0, 19.0, 14.5, 2.8, 0.1, 45),
    "lokum": (140, 0, 31.0, 0.2, 0.0, 0.0, 10),

    # --- SÜT ÜRÜNLERİ & İÇECEKLER ---
    "süt": (120, 0, 9.5, 6.0, 3.8, 0.1, 95),
    "tam yağlı süt": (125, 0, 9.5, 6.6, 4.1, 0.1, 95),
    "yarım yağlı süt": (95, 0, 9.5, 3.0, 1.9, 0.0, 95),
    "yağsız süt": (70, 0, 9.8, 0.4, 0.2, 0.0, 100),
    "badem sütü": (35, 0, 0.5, 2.5, 0.2, 0.0, 120),
    "yulaf sütü": (85, 0, 5.0, 2.8, 0.3, 0.0, 105),
    "soya sütü": (80, 0, 2.5, 4.0, 0.5, 0.0, 95),
    "yoğurt": (115, 0, 7.0, 6.0, 3.8, 0.1, 85),
    "süzme yoğurt": (145, 0, 5.5, 9.5, 6.0, 0.2, 95),
    "meyveli yoğurt": (155, 15, 18.0, 4.2, 2.6, 0.1, 80),
    "ayran": (75, 0, 4.5, 3.5, 2.2, 0.0, 160),
    "kefir": (110, 0, 7.5, 5.0, 3.1, 0.1, 90),
    "smoothie": (175, 110, 21.0, 2.2, 0.5, 0.0, 45),
    "milkshake": (340, 0, 38.0, 13.5, 8.2, 0.3, 180),
    "kola": (140, 0, 35.0, 0.0, 0.0, 0.0, 15),
    "zero kola": (1, 0, 0.0, 0.0, 0.0, 0.0, 20),
    "gazoz": (125, 0, 31.0, 0.0, 0.0, 0.0, 12),
    "fanta": (145, 0, 36.0, 0.0, 0.0, 0.0, 18),
    "soğuk çay": (95, 0, 22.0, 0.0, 0.0, 0.0, 15),
    "ice tea": (95, 0, 22.0, 0.0, 0.0, 0.0, 15),
    "meyve suyu": (115, 0, 24.0, 0.0, 0.0, 0.0, 10),
    "portakal suyu": (110, 20, 21.0, 0.2, 0.0, 0.0, 5),
    "limonata": (110, 15, 24.0, 0.0, 0.0, 0.0, 8),
    "şalgam": (15, 20, 1.0, 0.0, 0.0, 0.0, 580),
    "maden suyu": (0, 0, 0.0, 0.0, 0.0, 0.0, 25),
    "soda": (0, 0, 0.0, 0.0, 0.0, 0.0, 25),
    "salep": (195, 0, 21.0, 6.2, 3.8, 0.1, 95),
    "sıcak çikolata": (220, 0, 24.0, 8.5, 5.2, 0.1, 110),
    "türk kahvesi": (7, 0, 0.0, 0.2, 0.1, 0.0, 2),
    "şekerli türk kahvesi": (35, 0, 7.0, 0.2, 0.1, 0.0, 2),
    "filtre kahve": (5, 0, 0.0, 0.0, 0.0, 0.0, 5),
    "americano": (10, 0, 0.0, 0.0, 0.0, 0.0, 10),
    "espresso": (5, 0, 0.0, 0.1, 0.0, 0.0, 5),
    "kahve": (5, 0, 0.0, 0.0, 0.0, 0.0, 5),
    "latte": (115, 0, 9.0, 5.5, 3.4, 0.1, 90),
    "cappuccino": (95, 0, 7.5, 4.5, 2.8, 0.1, 75),
    "flat white": (110, 0, 8.0, 5.5, 3.4, 0.1, 80),
    "mocha": (210, 0, 22.0, 8.0, 5.0, 0.1, 105),
    "matcha latte": (125, 0, 10.0, 5.0, 3.0, 0.1, 85),
    "bubble tea": (295, 0, 36.0, 6.5, 3.2, 0.1, 65),
    "sütlü kahve": (65, 0, 4.8, 3.0, 1.9, 0.0, 48),
    "çay": (2, 0, 0.0, 0.0, 0.0, 0.0, 2),
    "şekerli çay": (22, 0, 5.0, 0.0, 0.0, 0.0, 2),
    "yeşil çay": (2, 0, 0.0, 0.0, 0.0, 0.0, 2),
    "bitki çayı": (2, 0, 0.0, 0.0, 0.0, 0.0, 2),
    "su": (0, 0, 0.0, 0.0, 0.0, 0.0, 0),
}

# Listede olmayan dünya yemekleri için akıllı kategori tahminleri
KATEGORI_TAHMINLERI = {
    "kızartma": (290, 40, 2.0, 18.0, 3.5, 0.3, 320),
    "fried": (310, 20, 2.0, 19.0, 4.0, 0.3, 450),
    "ızgara": (210, 15, 0.5, 10.5, 3.5, 0.1, 240),
    "grilled": (210, 15, 0.5, 10.5, 3.5, 0.1, 240),
    "haşlama": (160, 40, 1.2, 5.5, 1.8, 0.0, 210),
    "fırın": (215, 45, 2.0, 9.5, 3.2, 0.1, 310),
    "baked": (230, 30, 3.0, 10.0, 3.5, 0.1, 320),
    "sote": (205, 55, 2.0, 10.5, 2.8, 0.1, 330),
    "kebap": (330, 25, 1.5, 22.0, 9.0, 0.4, 560),
    "kebab": (330, 25, 1.5, 22.0, 9.0, 0.4, 560),
    "köri": (285, 45, 3.5, 15.5, 6.5, 0.1, 520),
    "curry": (285, 45, 3.5, 15.5, 6.5, 0.1, 520),
    "burger": (490, 25, 7.5, 25.0, 10.0, 0.8, 890),
    "pizza": (320, 25, 4.0, 13.0, 6.0, 0.3, 690),
    "pasta": (275, 20, 2.5, 10.5, 4.0, 0.1, 420),
    "makarna": (265, 20, 2.5, 9.5, 3.5, 0.1, 390),
    "pilav": (220, 10, 0.5, 6.8, 2.2, 0.1, 320),
    "rice": (215, 15, 0.5, 5.5, 1.5, 0.0, 310),
    "tatlı": (280, 0, 23.0, 12.0, 5.2, 0.2, 110),
    "cake": (310, 0, 24.0, 15.0, 6.5, 0.2, 210),
    "şerbetli": (340, 0, 28.0, 15.0, 6.2, 0.3, 120),
    "sütlü": (210, 0, 18.0, 6.0, 3.5, 0.1, 95),
    "yemeği": (165, 95, 3.0, 7.5, 2.0, 0.1, 360),
    "çorbası": (130, 25, 1.8, 4.2, 1.0, 0.0, 470),
    "soup": (135, 45, 2.2, 4.5, 1.2, 0.0, 510),
    "salatası": (110, 140, 3.5, 7.5, 1.0, 0.0, 210),
    "salad": (125, 140, 3.5, 8.0, 1.5, 0.0, 250),
    "suyu": (95, 20, 18.0, 0.2, 0.0, 0.0, 15),
    "içecek": (110, 0, 24.0, 0.0, 0.0, 0.0, 15),
}

# (MET değeri, kuvvet_antrenmanı_mı)
AKTIVITE_MET = {
    "Tempolu Yürüyüş": (4.3, False),
    "Hafif Yürüyüş": (3.0, False),
    "Koşu / Jogging": (8.0, False),
    "Mat Pilates": (3.5, True),
    "Direnç Bandı Antrenmanı": (4.5, True),
    "Ağırlık / Kuvvet Antrenmanı": (5.0, True),
    "Fitness / Kardiyo": (6.5, False),
    "HIIT Antrenmanı": (8.5, True),
    "Bisiklet Sürme": (6.0, False),
    "Yüzme": (7.0, True),
    "Yoga / Esneme": (2.5, False),
    "İp Atlama": (10.0, False),
    "Dans / Zumba": (5.5, False),
    "Merdiven Çıkma": (7.5, True),
    "Ev İşi / Bahçe İşleri": (3.2, False),
    "Futbol / Basketbol / Voleybol": (7.0, False),
}


def tr_kucult(metin):
    return metin.replace("İ", "i").replace("I", "ı").lower().strip()


def besin_otomatik_hesapla(metin):
    temiz = tr_kucult(metin)
    if not temiz:
        return None

    carpan = 1.0
    gram_eslesme = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:g|gr|gram|ml)\b", temiz)
    adet_eslesme = re.search(
        r"(\d+(?:[.,]\d+)?)\s*(?:adet|tane|dilim|bardak|kase|porsiyon|kaşık|fincan|tabak|parça|kutu|şişe)?\b",
        temiz,
    )

    if gram_eslesme:
        miktar = float(gram_eslesme.group(1).replace(",", "."))
        carpan = miktar / 100.0
    elif adet_eslesme:
        miktar = float(adet_eslesme.group(1).replace(",", "."))
        if 0 < miktar <= 25:
            carpan = miktar

    for anahtar in sorted(BESIN_VERITABANI.keys(), key=len, reverse=True):
        if tr_kucult(anahtar) in temiz:
            degerler = BESIN_VERITABANI[anahtar]
            return tuple(round(v * carpan, 1) for v in degerler)

    kelimeler = [k for k in re.split(r"[^a-zçğıöşü]+", temiz) if len(k) >= 3]
    for kelime in reversed(kelimeler):
        for anahtar in sorted(BESIN_VERITABANI.keys(), key=len, reverse=True):
            a_temiz = tr_kucult(anahtar)
            if kelime == a_temiz or (len(kelime) >= 4 and kelime[:4] == a_temiz[:4]):
                degerler = BESIN_VERITABANI[anahtar]
                return tuple(round(v * carpan, 1) for v in degerler)

    for kat_kelime, kat_degerler in KATEGORI_TAHMINLERI.items():
        if tr_kucult(kat_kelime) in temiz:
            return tuple(round(v * carpan, 1) for v in kat_degerler)

    return tuple(round(v * carpan, 1) for v in (220, 35, 3.0, 9.5, 3.0, 0.1, 350))


def veritabani_hazirla():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS kayitlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tarih TEXT NOT NULL,
            ogun TEXT,
            besin TEXT,
            kalori REAL DEFAULT 0,
            meyve_sebze_gr REAL DEFAULT 0,
            seker_gr REAL DEFAULT 0,
            toplam_yag_gr REAL DEFAULT 0,
            doymus_yag_gr REAL DEFAULT 0,
            trans_yag_gr REAL DEFAULT 0,
            sodyum_mg REAL DEFAULT 0,
            su_ml REAL DEFAULT 0,
            aerobik_dk REAL DEFAULT 0,
            kuvvet_gun INTEGER DEFAULT 0
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS profil (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            ad_soyad TEXT DEFAULT 'Kullanıcı',
            cinsiyet TEXT DEFAULT 'Kadın',
            yas INTEGER DEFAULT 21,
            boy_cm REAL DEFAULT 165.0,
            kilo_kg REAL DEFAULT 60.0,
            aktivite_duzeyi TEXT DEFAULT 'Orta Aktif (Haftada 3-5 gün)'
        )
        """
    )
    cur.execute("INSERT OR IGNORE INTO profil (id) VALUES (1)")
    conn.commit()
    conn.close()


def profil_getir():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "SELECT ad_soyad, cinsiyet, yas, boy_cm, kilo_kg, aktivite_duzeyi FROM profil WHERE id = 1"
    )
    veri = cur.fetchone()
    conn.close()
    return veri


def dinamik_hedefleri_hesapla(cinsiyet, yas, boy_cm, kilo_kg, aktivite_duzeyi):
    boy_m = max(boy_cm / 100.0, 1.0)
    vki = kilo_kg / (boy_m ** 2)

    if vki < 18.5:
        vki_durum = "Zayıf (DSÖ < 18.5)"
    elif vki < 25.0:
        vki_durum = "Normal Kilolu (DSÖ 18.5 - 24.9)"
    elif vki < 30.0:
        vki_durum = "Fazla Kilolu (DSÖ 25.0 - 29.9)"
    else:
        vki_durum = "Obezite Sınıfı (DSÖ >= 30.0)"

    if cinsiyet == "Erkek":
        bmr = (10 * kilo_kg) + (6.25 * boy_cm) - (5 * yas) + 5
    else:
        bmr = (10 * kilo_kg) + (6.25 * boy_cm) - (5 * yas) - 161

    katsayilar = {
        "Hareketsiz (Masa başı)": 1.2,
        "Az Aktif (Haftada 1-3 gün)": 1.375,
        "Orta Aktif (Haftada 3-5 gün)": 1.55,
        "Çok Aktif (Haftada 6-7 gün)": 1.725,
    }
    carpan = katsayilar.get(aktivite_duzeyi, 1.375)
    hedef_kcal = max(round(bmr * carpan), 1200)
    hedef_su = max(round(kilo_kg * 35), 1500)

    protein_min_gr = round(kilo_kg * 0.83, 1)
    protein_hedef_gr = round((hedef_kcal * 0.15) / 4.0, 1)

    karb_min_gr = round((hedef_kcal * 0.45) / 4.0, 0)
    karb_max_gr = round((hedef_kcal * 0.65) / 4.0, 0)
    karb_hedef_gr = round((hedef_kcal * 0.55) / 4.0, 1)

    yag_hedef_gr = round((hedef_kcal * 0.30) / 9.0, 1)

    erkek_mi = cinsiyet == "Erkek"
    vitaminler = {
        "C Vitamini": "45 mg/gün (DSÖ RNI)",
        "D Vitamini": "15 µg / 600 IU (50+ yaş: 20 µg)" if yas >= 51 else "5 - 15 µg (200-600 IU)/gün",
        "B12 Vitamini": "2.4 µg/gün",
        "Folat (B9)": "400 µg/gün",
        "A Vitamini": "600 µg RE/gün" if erkek_mi else "500 µg RE/gün",
        "Demir (Fe)": "13.7 mg/gün" if erkek_mi else ("29.4 mg/gün (19-50 yaş)" if yas <= 50 else "11.3 mg/gün"),
        "Kalsiyum (Ca)": "1000 mg/gün (50+ yaş: 1200 mg)" if yas >= 51 else "1000 mg/gün",
        "Potasyum (K)": "En az 3510 mg/gün (DSÖ)",
        "Diyet Lifi": "En az 25 g/gün (DSÖ)",
    }

    return {
        "vki": vki,
        "vki_durum": vki_durum,
        "bmr": round(bmr),
        "hedef_kcal": hedef_kcal,
        "hedef_su": hedef_su,
        "protein_min_gr": protein_min_gr,
        "protein_hedef_gr": protein_hedef_gr,
        "karb_min_gr": karb_min_gr,
        "karb_max_gr": karb_max_gr,
        "karb_hedef_gr": karb_hedef_gr,
        "yag_hedef_gr": yag_hedef_gr,
        "vitaminler": vitaminler,
    }


def pdf_olustur(dosya_adi="FiTrack_WHO_Raporu.pdf"):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT tarih, ogun, besin, kalori, meyve_sebze_gr, seker_gr,
               doymus_yag_gr, sodyum_mg, su_ml, aerobik_dk
        FROM kayitlar
        ORDER BY id DESC
        LIMIT 30
        """
    )
    satirlar = cur.fetchall()
    conn.close()

    ad, cinsiyet, yas, boy, kilo, aktivite = profil_getir()
    h = dinamik_hedefleri_hesapla(cinsiyet, yas, boy, kilo, aktivite)

    class RaporPDF(FPDF):
        def header(self):
            self.set_fill_color(27, 94, 32)  # Koyu sağlık yeşili şerit
            self.rect(0, 0, 210, 22, "F")
            self.set_text_color(255, 255, 255)
            self.set_font("ArialTR", "B", 14)
            self.set_y(6)
            self.cell(0, 10, "FiTrack - DSÖ Kriterli Sağlık ve Beslenme Raporu", align="C")
            self.ln(18)

        def footer(self):
            self.set_y(-15)
            self.set_font("ArialTR", "", 8)
            self.set_text_color(120, 120, 120)
            self.cell(
                0,
                10,
                f"FiTrack Dijital Sağlık Sistemi | Dünya Sağlık Örgütü (DSÖ) Rehberleri | Sayfa {self.page_no()}",
                align="C",
            )

    pdf = RaporPDF()

    # Türkçe karakter desteği için Windows sistem fontları
    font_yolu = "C:/Windows/Fonts/arial.ttf"
    kalin_font_yolu = "C:/Windows/Fonts/arialbd.ttf"
    if os.path.exists(font_yolu) and os.path.exists(kalin_font_yolu):
        pdf.add_font("ArialTR", "", font_yolu)
        pdf.add_font("ArialTR", "B", kalin_font_yolu)
    else:
        # Yedek olarak standart font (Windows dışı sistemler için)
        pdf.add_font("ArialTR", "", "Helvetica")
        pdf.add_font("ArialTR", "B", "Helvetica")

    pdf.add_page()

    # 1. DANIŞAN VE DSÖ HEDEFLERİ ÖZET KUTUSU
    pdf.set_fill_color(244, 247, 245)
    pdf.set_draw_color(200, 220, 205)
    pdf.set_text_color(30, 30, 30)

    pdf.set_font("ArialTR", "B", 10)
    pdf.cell(0, 8, f"  Danışan Bilgileri ve DSÖ Günlük Hedefleri  |  Rapor Tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M')}", border=1, ln=True, fill=True)

    pdf.set_font("ArialTR", "", 9)
    pdf.cell(
        95,
        8,
        f"  Danışan: {ad} ({yas} yaş, {boy} cm, {kilo} kg)",
        border="LB",
        fill=True,
    )
    pdf.cell(
        95,
        8,
        f"VKİ: {h['vki']:.1f} ({h['vki_durum']})  |  Kalori Hedefi: {h['hedef_kcal']} kcal",
        border="RB",
        ln=True,
        fill=True,
    )
    pdf.cell(
        0,
        8,
        f"  Makro & Su Hedefleri: Protein {h['protein_hedef_gr']}g  |  Karbonhidrat {h['karb_hedef_gr']}g  |  Yağ {h['yag_hedef_gr']}g  |  Su {h['hedef_su']} ml",
        border="LRB",
        ln=True,
        fill=True,
    )

    pdf.ln(6)

    # 2. KAYITLAR TABLOSU
    pdf.set_font("ArialTR", "B", 11)
    pdf.set_text_color(27, 94, 32)
    pdf.cell(0, 8, "Son Beslenme, Su ve Fiziksel Aktivite Kayıtları", ln=True)
    pdf.ln(1)

    if not satirlar:
        pdf.set_font("ArialTR", "", 10)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(0, 10, "Henüz kayıtlı beslenme veya aktivite verisi bulunmamaktadır.", ln=True)
    else:
        pdf.set_font("ArialTR", "", 8)
        pdf.set_text_color(20, 20, 20)

        with pdf.table(
            borders_layout="HORIZONTAL_LINES",
            cell_fill_color=(245, 249, 246),
            cell_fill_mode="ROWS",
            line_height=7,
            col_widths=(22, 22, 46, 18, 22, 16, 16, 14, 14),
            text_align=("LEFT", "LEFT", "LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"),
            width=190,
        ) as table:
            # Tablo Başlık Satırı
            baslik_satiri = table.row()
            pdf.set_font("ArialTR", "B", 8)
            kolonlar = [
                "Tarih",
                "Öğün",
                "Besin / Aktivite",
                "Kalori",
                "Sebze/Meyve",
                "Şeker",
                "Sodyum",
                "Su",
                "Egzersiz",
            ]
            for k in kolonlar:
                baslik_satiri.cell(k)

            # Veri Satırları
            pdf.set_font("ArialTR", "", 8)
            for s in satirlar:
                row = table.row()
                row.cell(str(s[0]))
                row.cell(str(s[1]))
                row.cell(str(s[2]))
                row.cell(f"{s[3]} kcal")
                row.cell(f"{s[4]} g")
                row.cell(f"{s[5]} g")
                row.cell(f"{s[7]} mg")
                row.cell(f"{s[8]} ml")
                row.cell(f"{s[9]} dk")

    pdf.output(dosya_adi)
def csv_olustur(dosya_adi="FiTrack_WHO_Veriler.csv"):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM kayitlar ORDER BY id DESC")
    satirlar = cur.fetchall()
    basliklar = [desc[0] for desc in cur.description]
    conn.close()

    with open(dosya_adi, "w", newline="", encoding="utf-8-sig") as f:
        yazici = csv.writer(f)
        yazici.writerow(basliklar)
        yazici.writerows(satirlar)


def main(page: ft.Page):
    diyet_ikonu_olustur()
    veritabani_hazirla()

    page.title = "FiTrack | DSÖ Sağlık & Beslenme Takip Sistemi"
    if os.path.exists(IKON_ADI):
        page.window.icon = os.path.abspath(IKON_ADI)
    page.window.width = 1220
    page.window.height = 850
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F4F7F6"
    page.padding = 0

    bugun = datetime.now().strftime("%Y-%m-%d")

    ust_kullanici_txt = ft.Text(
        "Kullanıcı", color=ft.Colors.WHITE, weight=ft.FontWeight.W_600, size=13
    )

    durum_mesaji_txt = ft.Text(
        "Sistem hazır.", color=ft.Colors.TEAL_900, size=13, weight=ft.FontWeight.W_600
    )
    durum_bandi = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=ft.Colors.TEAL_700, size=18),
                durum_mesaji_txt,
            ],
            spacing=8,
        ),
        bgcolor=ft.Colors.TEAL_50,
        padding=ft.padding.symmetric(horizontal=20, vertical=8),
        border=ft.border.only(bottom=ft.BorderSide(1, ft.Colors.TEAL_100)),
    )

    def bildirim_goster(mesaj, renk=ft.Colors.TEAL_700):
        durum_mesaji_txt.value = mesaj
        durum_mesaji_txt.color = renk
        try:
            page.open(ft.SnackBar(ft.Text(mesaj), bgcolor=renk))
        except Exception:
            pass
        page.update()

    page.appbar = ft.AppBar(
        leading=ft.Icon(ft.Icons.HEALTH_AND_SAFETY, color=ft.Colors.WHITE, size=30),
        leading_width=54,
        title=ft.Column(
            [
                ft.Text(
                    "FiTrack",
                    size=20,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.WHITE,
                ),
                ft.Text(
                    "DSÖ (WHO) Kriterlerine Dayalı Kişisel Sağlık Asistanı",
                    size=11,
                    color=ft.Colors.TEAL_50,
                ),
            ],
            spacing=0,
        ),
        bgcolor=ft.Colors.TEAL_700,
        actions=[
            ft.Container(
                content=ft.Row(
                    [
                        ft.Icon(ft.Icons.PERSON, color=ft.Colors.WHITE, size=16),
                        ust_kullanici_txt,
                    ],
                    spacing=6,
                ),
                bgcolor=ft.Colors.TEAL_800,
                padding=ft.padding.symmetric(horizontal=12, vertical=6),
                border_radius=20,
                margin=ft.margin.only(right=8),
            ),
            ft.Container(
                content=ft.Row(
                    [
                        ft.Icon(ft.Icons.CALENDAR_TODAY, color=ft.Colors.WHITE, size=16),
                        ft.Text(bugun, color=ft.Colors.WHITE, weight=ft.FontWeight.W_500),
                    ],
                    spacing=6,
                ),
                bgcolor=ft.Colors.TEAL_800,
                padding=ft.padding.symmetric(horizontal=12, vertical=6),
                border_radius=20,
                margin=ft.margin.only(right=16),
            ),
        ],
    )

    def kart_kapsayici(icerik, expand=False):
        return ft.Container(
            content=icerik,
            bgcolor=ft.Colors.WHITE,
            padding=18,
            border_radius=14,
            border=ft.border.all(1, ft.Colors.BLUE_GREY_100),
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=8,
                color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK),
                offset=ft.Offset(0, 3),
            ),
            expand=expand,
        )

    def kpi_karti(baslik, ikon, ana_renk, arka_renk):
        deger_txt = ft.Text("0", size=22, weight=ft.FontWeight.BOLD, color=ana_renk)
        alt_txt = ft.Text("", size=11, color=ft.Colors.BLUE_GREY_600)
        bar = ft.ProgressBar(
            value=0, color=ana_renk, bgcolor=arka_renk, height=6, border_radius=4
        )
        kart = ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                content=ft.Icon(ikon, color=ana_renk, size=22),
                                bgcolor=arka_renk,
                                padding=8,
                                border_radius=10,
                            ),
                            ft.Text(
                                baslik,
                                size=13,
                                weight=ft.FontWeight.W_600,
                                color=ft.Colors.BLUE_GREY_800,
                            ),
                        ],
                        spacing=10,
                    ),
                    deger_txt,
                    bar,
                    alt_txt,
                ],
                spacing=8,
            ),
            bgcolor=ft.Colors.WHITE,
            padding=16,
            border_radius=14,
            border=ft.border.all(1, ft.Colors.BLUE_GREY_100),
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=8,
                color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK),
                offset=ft.Offset(0, 3),
            ),
            expand=True,
        )
        return kart, deger_txt, alt_txt, bar

    kart_kcal, txt_kcal, alt_kcal, bar_kcal = kpi_karti(
        "Günlük Kalori",
        ft.Icons.LOCAL_FIRE_DEPARTMENT,
        ft.Colors.DEEP_ORANGE_600,
        ft.Colors.DEEP_ORANGE_50,
    )
    kart_su, txt_su, alt_su, bar_su = kpi_karti(
        "Su Tüketimi", ft.Icons.WATER_DROP, ft.Colors.BLUE_600, ft.Colors.BLUE_50
    )
    kart_ms, txt_ms, alt_ms, bar_ms = kpi_karti(
        "Meyve & Sebze", ft.Icons.ECO, ft.Colors.GREEN_600, ft.Colors.GREEN_50
    )
    kart_ekg, txt_ekg, alt_ekg, bar_ekg = kpi_karti(
        "Haftalık Aktivite",
        ft.Icons.DIRECTIONS_RUN,
        ft.Colors.PURPLE_600,
        ft.Colors.PURPLE_50,
    )

    uyari_kolonu = ft.Column(spacing=8)

    def sutun_grafigi_olustur(maks_y):
        return ft.BarChart(
            bar_groups=[],
            border=ft.border.all(1, ft.Colors.BLUE_GREY_100),
            left_axis=ft.ChartAxis(labels_size=44, title_size=14),
            bottom_axis=ft.ChartAxis(labels=[], labels_size=32),
            horizontal_grid_lines=ft.ChartGridLines(
                color=ft.Colors.BLUE_GREY_50, width=1, dash_pattern=[3, 3]
            ),
            tooltip_bgcolor=ft.Colors.BLUE_GREY_900,
            max_y=maks_y,
            interactive=True,
            height=220,
            expand=True,
        )

    grafik_kalori = sutun_grafigi_olustur(2500)
    grafik_su = sutun_grafigi_olustur(3000)
    grafik_sebze = sutun_grafigi_olustur(600)
    haftalik_ozet_metni = ft.Text("", size=13, color=ft.Colors.BLUE_GREY_700)

    ogun_sec = ft.Dropdown(
        label="Öğün Seçimi",
        prefix_icon=ft.Icons.RESTAURANT_MENU,
        border_radius=10,
        value="Kahvaltı",
        options=[
            ft.dropdown.Option("Kahvaltı"),
            ft.dropdown.Option("Öğle Yemeği"),
            ft.dropdown.Option("Akşam Yemeği"),
            ft.dropdown.Option("Ara Öğün"),
        ],
        width=240,
    )

    ogun_toplam_kcal_txt = ft.Text(
        "Seçili Öğün Toplamı: 0 kcal",
        size=15,
        weight=ft.FontWeight.BOLD,
        color=ft.Colors.TEAL_800,
    )

    def sayi_cevir(deger, varsayilan=0.0):
        try:
            return float(str(deger).replace(",", ".").strip() or varsayilan)
        except ValueError:
            return varsayilan

    yemek_satirlari = []

    def ogun_toplamini_guncelle():
        toplam = sum(sayi_cevir(s["kalori"].value) for s in yemek_satirlari)
        ogun_toplam_kcal_txt.value = f"Seçili Öğün Toplamı: {toplam:.0f} kcal"
        page.update()

    def tek_satir_hesapla(s):
        metin = s["besin"].value or ""
        sonuc = besin_otomatik_hesapla(metin)
        if sonuc:
            kcal, ms, sek, yag, doy, trs, sod = sonuc
            s["kalori"].value = str(kcal)
            s["ms"].value = str(ms)
            s["seker"].value = str(sek)
            s["yag"].value = str(yag)
            s["doymus"].value = str(doy)
            s["trans"].value = str(trs)
            s["sodyum"].value = str(sod)
            s["durum"].value = f"Ölçüldü: {kcal:.0f} kcal | Şeker: {sek}g | Sodyum: {sod}mg"
            s["durum"].color = ft.Colors.TEAL_700
        else:
            s["kalori"].value = "0"
            s["ms"].value = "0"
            s["seker"].value = "0"
            s["yag"].value = "0"
            s["doymus"].value = "0"
            s["trans"].value = "0"
            s["sodyum"].value = "0"
            s["durum"].value = "Dünya mutfağından herhangi bir yemek veya içecek yazın"
            s["durum"].color = ft.Colors.BLUE_GREY_500

    ornek_ipucular = [
        "1. Yemek (Örn: 2 haşlanmış yumurta, menemen, sushi veya mercimek çorbası)",
        "2. Yemek (Örn: 150g ızgara tavuk, lazanya, taco, köfte veya tikka masala)",
        "3. Yemek (Örn: 1 tabak pilav, risotto, çoban salata veya guacamole)",
        "4. İçecek/Tatlı (Örn: 1 bardak süt, flat white, ayran, tiramisu veya meyve)",
    ]

    for idx in range(4):
        besin_tf = ft.TextField(
            label=f"{idx + 1}. Yemek / İçecek",
            hint_text=ornek_ipucular[idx],
            prefix_icon=ft.Icons.FASTFOOD,
            border_radius=10,
            expand=3,
        )
        kalori_tf = ft.TextField(
            label="Kalori (kcal)", border_radius=10, value="0", expand=1
        )
        ms_tf = ft.TextField(
            label="Sebze/Meyve (g)", border_radius=10, value="0", expand=1
        )
        seker_tf = ft.TextField(
            label="Şeker (g)", border_radius=10, value="0", expand=1
        )
        yag_tf = ft.TextField(
            label="Top. Yağ (g)", border_radius=10, value="0", expand=1
        )
        doymus_tf = ft.TextField(
            label="Doymuş Yağ (g)", border_radius=10, value="0", expand=1
        )
        trans_tf = ft.TextField(
            label="Trans Yağ (g)", border_radius=10, value="0", expand=1
        )
        sodyum_tf = ft.TextField(
            label="Sodyum (mg)", border_radius=10, value="0", expand=1
        )
        durum_badge = ft.Text(
            "Dünya mutfağından herhangi bir yemek veya içecek yazın",
            size=11,
            color=ft.Colors.BLUE_GREY_500,
        )

        satir_obj = {
            "besin": besin_tf,
            "kalori": kalori_tf,
            "ms": ms_tf,
            "seker": seker_tf,
            "yag": yag_tf,
            "doymus": doymus_tf,
            "trans": trans_tf,
            "sodyum": sodyum_tf,
            "durum": durum_badge,
        }
        yemek_satirlari.append(satir_obj)

    def satir_dinleyici_bagla(hedef_satir):
        def degisti(e):
            tek_satir_hesapla(hedef_satir)
            ogun_toplamini_guncelle()

        def kalori_degisti(e):
            ogun_toplamini_guncelle()

        hedef_satir["besin"].on_change = degisti
        hedef_satir["besin"].on_submit = degisti
        hedef_satir["kalori"].on_change = kalori_degisti

    for s_item in yemek_satirlari:
        satir_dinleyici_bagla(s_item)

    su_alani = ft.TextField(
        label="Özel Su Miktarı (ml)",
        prefix_icon=ft.Icons.LOCAL_DRINK,
        border_radius=10,
        value="250",
        expand=True,
    )
    egzersiz_turu = ft.Dropdown(
        label="Aktivite Türü",
        prefix_icon=ft.Icons.DIRECTIONS_WALK,
        border_radius=10,
        value="Tempolu Yürüyüş",
        options=[ft.dropdown.Option(ad) for ad in AKTIVITE_MET.keys()],
        expand=True,
    )
    aerobik_alani = ft.TextField(
        label="Süre (dakika)",
        prefix_icon=ft.Icons.TIMER,
        border_radius=10,
        value="30",
        expand=True,
    )
    kuvvet_onay = ft.Checkbox(
        label="Bu aktivite kas güçlendirme (kuvvet) antrenmanı içeriyor",
        active_color=ft.Colors.TEAL_700,
        value=False,
    )
    tahmini_yakilan_txt = ft.Text(
        "Tahmini Yakılan Kalori: ~129 kcal",
        size=13,
        weight=ft.FontWeight.W_600,
        color=ft.Colors.PURPLE_700,
    )

    def aktivite_kalori_onizle(e=None):
        _, _, _, _, kilo_val, _ = profil_getir()
        met_deger, kuvvet_mi = AKTIVITE_MET.get(egzersiz_turu.value, (4.0, False))
        sure_dk = sayi_cevir(aerobik_alani.value, 0)
        yakilan = met_deger * kilo_val * (sure_dk / 60.0)
        tahmini_yakilan_txt.value = f"Tahmini Yakılan Kalori: ~{yakilan:.0f} kcal"
        if e and e.control == egzersiz_turu:
            kuvvet_onay.value = kuvvet_mi
        page.update()

    egzersiz_turu.on_change = aktivite_kalori_onizle
    aerobik_alani.on_change = aktivite_kalori_onizle

    gecmis_tablosu = ft.DataTable(
        heading_row_color=ft.Colors.TEAL_50,
        heading_row_height=44,
        data_row_min_height=44,
        column_spacing=14,
        columns=[
            ft.DataColumn(ft.Text("İşlem", weight=ft.FontWeight.BOLD, color=ft.Colors.RED_800)),
            ft.DataColumn(ft.Text("Tarih", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
            ft.DataColumn(ft.Text("Kategori", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
            ft.DataColumn(ft.Text("Açıklama", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
            ft.DataColumn(ft.Text("Kalori", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
            ft.DataColumn(ft.Text("Sebze/Meyve", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
            ft.DataColumn(ft.Text("Şeker", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
            ft.DataColumn(ft.Text("Sodyum", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
            ft.DataColumn(ft.Text("Su", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
            ft.DataColumn(ft.Text("Egzersiz", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
        ],
        rows=[],
    )

    p_ad, p_cinsiyet, p_yas, p_boy, p_kilo, p_aktivite = profil_getir()

    profil_ad_alani = ft.TextField(
        label="Ad Soyad", value=p_ad, prefix_icon=ft.Icons.BADGE, border_radius=10, expand=2
    )
    profil_cinsiyet_sec = ft.Dropdown(
        label="Cinsiyet",
        value=p_cinsiyet,
        prefix_icon=ft.Icons.WC,
        border_radius=10,
        options=[ft.dropdown.Option("Kadın"), ft.dropdown.Option("Erkek")],
        expand=1,
    )
    profil_yas_alani = ft.TextField(
        label="Yaş", value=str(p_yas), prefix_icon=ft.Icons.CAKE, border_radius=10, expand=1
    )
    profil_boy_alani = ft.TextField(
        label="Boy (cm)", value=str(p_boy), prefix_icon=ft.Icons.HEIGHT, border_radius=10, expand=1
    )
    profil_kilo_alani = ft.TextField(
        label="Kilo (kg)",
        value=str(p_kilo),
        prefix_icon=ft.Icons.MONITOR_WEIGHT,
        border_radius=10,
        expand=1,
    )
    profil_aktivite_sec = ft.Dropdown(
        label="Günlük Fiziksel Aktivite Düzeyi",
        value=p_aktivite,
        prefix_icon=ft.Icons.DIRECTIONS_RUN,
        border_radius=10,
        options=[
            ft.dropdown.Option("Hareketsiz (Masa başı)"),
            ft.dropdown.Option("Az Aktif (Haftada 1-3 gün)"),
            ft.dropdown.Option("Orta Aktif (Haftada 3-5 gün)"),
            ft.dropdown.Option("Çok Aktif (Haftada 6-7 gün)"),
        ],
        expand=2,
    )

    vki_sonuc_txt = ft.Text("", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_800)
    vki_kategori_txt = ft.Text("", size=12, color=ft.Colors.BLUE_GREY_700)
    bmr_sonuc_txt = ft.Text("", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_700)
    tdee_sonuc_txt = ft.Text("", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.DEEP_ORANGE_700)

    protein_sonuc_txt = ft.Text("", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.PURPLE_700)
    protein_alt_txt = ft.Text("", size=12, color=ft.Colors.BLUE_GREY_700)
    karb_sonuc_txt = ft.Text("", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_700)
    karb_alt_txt = ft.Text("", size=12, color=ft.Colors.BLUE_GREY_700)
    yag_sonuc_txt = ft.Text("", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_900)
    yag_alt_txt = ft.Text("", size=12, color=ft.Colors.BLUE_GREY_700)

    dso_dinamik_bilgi_txt = ft.Text("", size=13, color=ft.Colors.BLUE_GREY_800)

    vitamin_tablosu = ft.DataTable(
        heading_row_color=ft.Colors.TEAL_50,
        heading_row_height=40,
        data_row_min_height=38,
        columns=[
            ft.DataColumn(ft.Text("Vitamin / Mineral", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
            ft.DataColumn(ft.Text("DSÖ Günlük Gereksinim (RNI)", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
            ft.DataColumn(ft.Text("Temel Doğal Kaynaklar", weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_900)),
        ],
        rows=[],
    )

    def uyari_kutusu(metin, durum="uyari"):
        if durum == "iyi":
            ikon, renk, arka, kenar = (
                ft.Icons.CHECK_CIRCLE,
                ft.Colors.GREEN_800,
                ft.Colors.GREEN_50,
                ft.Colors.GREEN_200,
            )
        elif durum == "tehlike":
            ikon, renk, arka, kenar = (
                ft.Icons.ERROR,
                ft.Colors.RED_800,
                ft.Colors.RED_50,
                ft.Colors.RED_200,
            )
        else:
            ikon, renk, arka, kenar = (
                ft.Icons.INFO,
                ft.Colors.AMBER_900,
                ft.Colors.AMBER_50,
                ft.Colors.AMBER_200,
            )

        return ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ikon, color=renk, size=18),
                    ft.Text(metin, size=13, color=renk, expand=True),
                ],
                spacing=10,
            ),
            bgcolor=arka,
            border=ft.border.all(1, kenar),
            padding=ft.padding.symmetric(horizontal=12, vertical=9),
            border_radius=10,
        )

    def kayit_sil(kayit_id):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("DELETE FROM kayitlar WHERE id = ?", (kayit_id,))
        conn.commit()
        conn.close()
        bildirim_goster("Seçilen kayıt silindi.", ft.Colors.RED_700)
        yenile()

    def bugunku_kayitlari_sil(e):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("DELETE FROM kayitlar WHERE tarih = ?", (bugun,))
        silinen = cur.rowcount
        conn.commit()
        conn.close()
        bildirim_goster(f"Bugüne ait {silinen} kayıt silindi.", ft.Colors.RED_700)
        yenile()

    def tum_kayitlari_sil(e):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("DELETE FROM kayitlar")
        silinen = cur.rowcount
        conn.commit()
        conn.close()
        bildirim_goster(f"Tüm geçmiş ({silinen} kayıt) sıfırlandı.", ft.Colors.RED_800)
        yenile()

    def yenile():
        ad, cinsiyet, yas, boy, kilo, aktivite = profil_getir()
        h = dinamik_hedefleri_hesapla(cinsiyet, yas, boy, kilo, aktivite)
        hedef_kcal = h["hedef_kcal"]
        hedef_su = h["hedef_su"]

        ust_kullanici_txt.value = ad

        vki_sonuc_txt.value = f"{h['vki']:.1f} kg/m²"
        vki_kategori_txt.value = h["vki_durum"]
        bmr_sonuc_txt.value = f"{h['bmr']} kcal/gün"
        tdee_sonuc_txt.value = f"{hedef_kcal} kcal/gün"

        protein_sonuc_txt.value = f"{h['protein_hedef_gr']} g/gün"
        protein_alt_txt.value = f"DSÖ alt sınır: {h['protein_min_gr']} g (0.83 g/kg)"
        karb_sonuc_txt.value = f"{h['karb_hedef_gr']:.0f} g/gün"
        karb_alt_txt.value = f"DSÖ %45-%65 aralığı: {h['karb_min_gr']:.0f}-{h['karb_max_gr']:.0f} g"
        yag_sonuc_txt.value = f"{h['yag_hedef_gr']} g/gün"
        yag_alt_txt.value = "DSÖ üst sınır: Toplam enerjinin %30'u"

        dinamik_seker_10 = (hedef_kcal * 0.10) / 4.0
        dinamik_seker_5 = (hedef_kcal * 0.05) / 4.0
        dinamik_doymus_yag = (hedef_kcal * 0.10) / 9.0
        dinamik_trans_yag = (hedef_kcal * 0.01) / 9.0

        dso_dinamik_bilgi_txt.value = (
            f"• Günlük Kalori Hedefi: {hedef_kcal} kcal  |  Günlük Su Hedefi: {hedef_su} ml\n"
            f"• Günlük Makro Hedefler: Protein {h['protein_hedef_gr']} g | Karbonhidrat {h['karb_hedef_gr']:.0f} g | Toplam Yağ {h['yag_hedef_gr']} g\n"
            f"• DSÖ Serbest Şeker Sınırı (%10): {dinamik_seker_10:.1f} g  (İdeal %5 Hedef: {dinamik_seker_5:.1f} g)\n"
            f"• DSÖ Doymuş Yağ Sınırı (%10): {dinamik_doymus_yag:.1f} g  |  Trans Yağ Sınırı (%1): {dinamik_trans_yag:.1f} g\n"
            f"• DSÖ Sodyum Sınırı: < 2000 mg (5 g tuz)  |  Meyve & Sebze: >= 400 g/gün"
        )

        kaynak_haritasi = {
            "C Vitamini": "Portakal, kivi, biber, brokoli, çilek",
            "D Vitamini": "Güneş ışığı, somon, yumurta sarısı, süt ürünleri",
            "B12 Vitamini": "Kırmızı et, tavuk, balık, yumurta, süt ve yoğurt",
            "Folat (B9)": "Ispanak, yeşil yapraklı sebzeler, mercimek, nohut",
            "A Vitamini": "Havuç, ıspanak, balkabağı, yumurta, süt",
            "Demir (Fe)": "Kırmızı et, kuru baklagiller, ıspanak, pekmez",
            "Kalsiyum (Ca)": "Süt, yoğurt, peynir, badem, yeşil sebzeler",
            "Potasyum (K)": "Muz, patates, avokado, ıspanak, fasulye",
            "Diyet Lifi": "Yulaf, tam tahıllar, kuru baklagiller, meyve-sebze",
        }
        vitamin_tablosu.rows.clear()
        for v_adi, v_miktar in h["vitaminler"].items():
            vitamin_tablosu.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(v_adi, weight=ft.FontWeight.W_600, size=12)),
                        ft.DataCell(ft.Text(v_miktar, size=12, color=ft.Colors.TEAL_800)),
                        ft.DataCell(ft.Text(kaynak_haritasi.get(v_adi, "-"), size=12)),
                    ]
                )
            )

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()

        cur.execute(
            """
            SELECT COALESCE(SUM(kalori),0),
                   COALESCE(SUM(meyve_sebze_gr),0),
                   COALESCE(SUM(seker_gr),0),
                   COALESCE(SUM(toplam_yag_gr),0),
                   COALESCE(SUM(doymus_yag_gr),0),
                   COALESCE(SUM(trans_yag_gr),0),
                   COALESCE(SUM(sodyum_mg),0),
                   COALESCE(SUM(su_ml),0)
            FROM kayitlar
            WHERE tarih = ?
            """,
            (bugun,),
        )
        gunluk = cur.fetchone()

        yedi_gun_once = (datetime.now() - timedelta(days=6)).strftime("%Y-%m-%d")
        cur.execute(
            """
            SELECT COALESCE(SUM(aerobik_dk),0),
                   COALESCE(SUM(kuvvet_gun),0)
            FROM kayitlar
            WHERE tarih >= ?
            """,
            (yedi_gun_once,),
        )
        haftalik_aerobik, haftalik_kuvvet = cur.fetchone()

        cur.execute(
            """
            SELECT tarih,
                   COALESCE(SUM(kalori),0),
                   COALESCE(SUM(su_ml),0),
                   COALESCE(SUM(meyve_sebze_gr),0)
            FROM kayitlar
            WHERE tarih >= ?
            GROUP BY tarih
            """,
            (yedi_gun_once,),
        )
        gunluk_harita = {satir[0]: (satir[1], satir[2], satir[3]) for satir in cur.fetchall()}

        cur.execute(
            """
            SELECT id, tarih, ogun, besin, kalori, meyve_sebze_gr,
                   seker_gr, sodyum_mg, su_ml, aerobik_dk
            FROM kayitlar
            ORDER BY id DESC
            LIMIT 30
            """
        )
        son_kayitlar = cur.fetchall()
        conn.close()

        kalori_gruplari, su_gruplari, sebze_gruplari = [], [], []
        alt_etiketler = []
        maks_kcal_val = max(hedef_kcal * 1.2, 2200)
        maks_su_val = max(hedef_su * 1.2, 2800)
        maks_sebze_val = 600

        toplam_7_kcal, toplam_7_su, toplam_7_sebze = 0, 0, 0

        for i in range(6, -1, -1):
            gun_dt = datetime.now() - timedelta(days=i)
            gun_str = gun_dt.strftime("%Y-%m-%d")
            kisa_etiket = gun_dt.strftime("%d.%m")
            idx = 6 - i

            k_val, s_val, ms_val = gunluk_harita.get(gun_str, (0.0, 0.0, 0.0))
            toplam_7_kcal += k_val
            toplam_7_su += s_val
            toplam_7_sebze += ms_val

            maks_kcal_val = max(maks_kcal_val, k_val * 1.15)
            maks_su_val = max(maks_su_val, s_val * 1.15)
            maks_sebze_val = max(maks_sebze_val, ms_val * 1.15)

            alt_etiketler.append(
                ft.ChartAxisLabel(
                    value=idx,
                    label=ft.Text(kisa_etiket, size=11, weight=ft.FontWeight.W_600),
                )
            )

            kalori_gruplari.append(
                ft.BarChartGroup(
                    x=idx,
                    bar_rods=[
                        ft.BarChartRod(
                            from_y=0,
                            to_y=k_val,
                            width=22,
                            color=ft.Colors.DEEP_ORANGE_500,
                            border_radius=ft.border_radius.only(top_left=6, top_right=6),
                            tooltip=f"{kisa_etiket}: {k_val:.0f} kcal",
                        )
                    ],
                )
            )
            su_gruplari.append(
                ft.BarChartGroup(
                    x=idx,
                    bar_rods=[
                        ft.BarChartRod(
                            from_y=0,
                            to_y=s_val,
                            width=22,
                            color=ft.Colors.BLUE_500,
                            border_radius=ft.border_radius.only(top_left=6, top_right=6),
                            tooltip=f"{kisa_etiket}: {s_val:.0f} ml",
                        )
                    ],
                )
            )
            sebze_gruplari.append(
                ft.BarChartGroup(
                    x=idx,
                    bar_rods=[
                        ft.BarChartRod(
                            from_y=0,
                            to_y=ms_val,
                            width=22,
                            color=ft.Colors.GREEN_600,
                            border_radius=ft.border_radius.only(top_left=6, top_right=6),
                            tooltip=f"{kisa_etiket}: {ms_val:.0f} g",
                        )
                    ],
                )
            )

        for g, gruplar, maks_y in [
            (grafik_kalori, kalori_gruplari, maks_kcal_val),
            (grafik_su, su_gruplari, maks_su_val),
            (grafik_sebze, sebze_gruplari, maks_sebze_val),
        ]:
            g.bar_groups = gruplar
            g.bottom_axis.labels = alt_etiketler
            g.max_y = maks_y

        haftalik_ozet_metni.value = (
            f"Son 7 Günlük Ortalama:  "
            f"Kalori: {toplam_7_kcal / 7:.0f} kcal/gün  |  "
            f"Su: {toplam_7_su / 7:.0f} ml/gün  |  "
            f"Meyve & Sebze: {toplam_7_sebze / 7:.0f} g/gün"
        )

        kcal, ms_gr, seker_gr, top_yag, doy_yag, trans_yag, sodyum, su = gunluk

        txt_kcal.value = f"{kcal:.0f} / {hedef_kcal} kcal"
        alt_kcal.value = f"Kalan: {max(hedef_kcal - kcal, 0):.0f} kcal"
        bar_kcal.value = min(kcal / max(hedef_kcal, 1), 1.0)

        txt_su.value = f"{su:.0f} / {hedef_su} ml"
        alt_su.value = f"Tamamlanan: %{min((su / max(hedef_su, 1)) * 100, 100):.0f}"
        bar_su.value = min(su / max(hedef_su, 1), 1.0)

        txt_ms.value = f"{ms_gr:.0f} / 400 g"
        alt_ms.value = "DSÖ hedefi: en az 400 g (5 porsiyon)"
        bar_ms.value = min(ms_gr / 400.0, 1.0)

        txt_ekg.value = f"{haftalik_aerobik:.0f} / 150 dk"
        alt_ekg.value = f"Kuvvet antrenmanı: {int(haftalik_kuvvet)} / 2 gün"
        bar_ekg.value = min(haftalik_aerobik / 150.0, 1.0)

        uyari_kolonu.controls.clear()

        if ms_gr >= 400:
            uyari_kolonu.controls.append(
                uyari_kutusu("Meyve & Sebze: DSÖ günlük 400 g (5 porsiyon) hedefine ulaşıldı.", "iyi")
            )
        else:
            uyari_kolonu.controls.append(
                uyari_kutusu(f"Meyve & Sebze: DSÖ hedefine ulaşmak için {400 - ms_gr:.0f} g daha tüketmelisiniz.", "uyari")
            )

        if seker_gr > dinamik_seker_10:
            uyari_kolonu.controls.append(
                uyari_kutusu(f"Serbest Şeker: Günlük {seker_gr:.1f} g ile DSÖ %10 üst sınırını ({dinamik_seker_10:.1f} g) aştınız!", "tehlike")
            )
        elif seker_gr <= dinamik_seker_5:
            uyari_kolonu.controls.append(
                uyari_kutusu(f"Serbest Şeker: {seker_gr:.1f} g ile DSÖ ideal %5 sınırının ({dinamik_seker_5:.1f} g) altındasınız.", "iyi")
            )
        else:
            uyari_kolonu.controls.append(
                uyari_kutusu(f"Serbest Şeker: {seker_gr:.1f} g (DSÖ %10 sınırının altında, ideal %5 sınırının üzerinde).", "uyari")
            )

        if doy_yag > dinamik_doymus_yag:
            uyari_kolonu.controls.append(
                uyari_kutusu(f"Doymuş Yağ: {doy_yag:.1f} g ile DSÖ %10 sınırını ({dinamik_doymus_yag:.1f} g) aştınız.", "tehlike")
            )
        else:
            uyari_kolonu.controls.append(
                uyari_kutusu(f"Doymuş Yağ: {doy_yag:.1f} g (DSÖ sınırı olan {dinamik_doymus_yag:.1f} g altında).", "iyi")
            )

        if trans_yag > dinamik_trans_yag:
            uyari_kolonu.controls.append(
                uyari_kutusu(f"Trans Yağ: {trans_yag:.1f} g ile DSÖ %1 üst sınırını ({dinamik_trans_yag:.1f} g) aştınız!", "tehlike")
            )

        if sodyum >= 2000:
            uyari_kolonu.controls.append(
                uyari_kutusu(f"Sodyum: {sodyum:.0f} mg ile DSÖ günlük 2000 mg (5 g tuz) sınırını aştınız!", "tehlike")
            )
        else:
            uyari_kolonu.controls.append(
                uyari_kutusu(f"Sodyum: {sodyum:.0f} mg / 2000 mg (DSÖ tuz sınırı içerisinde).", "iyi")
            )

        if haftalik_aerobik >= 150 and haftalik_kuvvet >= 2:
            uyari_kolonu.controls.append(
                uyari_kutusu("Fiziksel Aktivite: Haftalık 150 dk aerobik ve 2 gün kuvvet hedefi tamamlandı.", "iyi")
            )
        else:
            uyari_kolonu.controls.append(
                uyari_kutusu(
                    f"Fiziksel Aktivite: Son 7 günde {haftalik_aerobik:.0f}/150 dk aerobik, {int(haftalik_kuvvet)}/2 gün kuvvet tamamlandı.",
                    "uyari",
                )
            )

        gecmis_tablosu.rows.clear()
        for r in son_kayitlar:
            r_id = r[0]
            gecmis_tablosu.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(
                            ft.ElevatedButton(
                                "Sil",
                                icon=ft.Icons.DELETE,
                                bgcolor=ft.Colors.RED_50,
                                color=ft.Colors.RED_700,
                                height=30,
                                on_click=lambda e, kid=r_id: kayit_sil(kid),
                            )
                        ),
                        ft.DataCell(ft.Text(str(r[1]), size=12)),
                        ft.DataCell(ft.Text(str(r[2] or "-"), size=12)),
                        ft.DataCell(ft.Text(str(r[3] or "-"), size=12)),
                        ft.DataCell(ft.Text(f"{r[4]:.0f} kcal", size=12)),
                        ft.DataCell(ft.Text(f"{r[5]:.0f} g", size=12)),
                        ft.DataCell(ft.Text(f"{r[6]:.1f} g", size=12)),
                        ft.DataCell(ft.Text(f"{r[7]:.0f} mg", size=12)),
                        ft.DataCell(ft.Text(f"{r[8]:.0f} ml", size=12)),
                        ft.DataCell(ft.Text(f"{r[9]:.0f} dk", size=12)),
                    ]
                )
            )

        aktivite_kalori_onizle()
        page.update()

    def tumunu_hesapla_tiklandi(e):
        for s in yemek_satirlari:
            tek_satir_hesapla(s)
        ogun_toplamini_guncelle()
        bildirim_goster("Tüm bölümlerin kalori ve DSÖ değerleri hesaplandı!")

    def besin_kaydet(e):
        for s in yemek_satirlari:
            if s["besin"].value and s["besin"].value.strip() and sayi_cevir(s["kalori"].value) <= 0:
                tek_satir_hesapla(s)

        eklenen_sayisi = 0
        toplam_eklenen_kcal = 0.0
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()

        for s in yemek_satirlari:
            besin_adi = (s["besin"].value or "").strip()
            kcal_deger = sayi_cevir(s["kalori"].value)
            if not besin_adi and kcal_deger <= 0:
                continue

            cur.execute(
                """
                INSERT INTO kayitlar (
                    tarih, ogun, besin, kalori, meyve_sebze_gr,
                    seker_gr, toplam_yag_gr, doymus_yag_gr, trans_yag_gr, sodyum_mg
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    bugun,
                    ogun_sec.value,
                    besin_adi or "Belirtilmemiş Besin",
                    kcal_deger,
                    sayi_cevir(s["ms"].value),
                    sayi_cevir(s["seker"].value),
                    sayi_cevir(s["yag"].value),
                    sayi_cevir(s["doymus"].value),
                    sayi_cevir(s["trans"].value),
                    sayi_cevir(s["sodyum"].value),
                ),
            )
            eklenen_sayisi += 1
            toplam_eklenen_kcal += kcal_deger

        conn.commit()
        conn.close()

        if eklenen_sayisi == 0:
            bildirim_goster("Lütfen en az 1 yemek veya içecek girişi yapın.", ft.Colors.RED_700)
            return

        for s in yemek_satirlari:
            s["besin"].value = ""
            s["kalori"].value = "0"
            s["ms"].value = "0"
            s["seker"].value = "0"
            s["yag"].value = "0"
            s["doymus"].value = "0"
            s["trans"].value = "0"
            s["sodyum"].value = "0"
            s["durum"].value = "Dünya mutfağından herhangi bir yemek veya içecek yazın"
            s["durum"].color = ft.Colors.BLUE_GREY_500

        ogun_toplamini_guncelle()
        bildirim_goster(
            f"{ogun_sec.value} için {eklenen_sayisi} kayıt ({toplam_eklenen_kcal:.0f} kcal) başarıyla kaydedildi!"
        )
        yenile()

    def hizli_su_ekle(miktar):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO kayitlar (tarih, ogun, besin, su_ml) VALUES (?, ?, ?, ?)",
            (bugun, "Su Takibi", f"{miktar} ml Su", miktar),
        )
        conn.commit()
        conn.close()
        bildirim_goster(f"+{miktar} ml su kaydedildi!", ft.Colors.BLUE_700)
        yenile()

    def ozel_su_kaydet(e):
        miktar = sayi_cevir(su_alani.value, 0)
        if miktar <= 0:
            bildirim_goster("Lütfen geçerli bir su miktarı girin.", ft.Colors.RED_700)
            return
        hizli_su_ekle(miktar)

    def egzersiz_kaydet(e):
        sure = sayi_cevir(aerobik_alani.value, 0)
        if sure <= 0:
            bildirim_goster("Lütfen geçerli bir süre (dakika) girin.", ft.Colors.RED_700)
            return
        _, _, _, _, kilo_val, _ = profil_getir()
        met_deger, _ = AKTIVITE_MET.get(egzersiz_turu.value, (4.0, False))
        yakilan = round(met_deger * kilo_val * (sure / 60.0), 1)
        kuvvet_deger = 1 if kuvvet_onay.value else 0

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO kayitlar (tarih, ogun, besin, aerobik_dk, kuvvet_gun)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                bugun,
                "Egzersiz",
                f"{egzersiz_turu.value} (~{yakilan:.0f} kcal yakıldı)",
                sure,
                kuvvet_deger,
            ),
        )
        conn.commit()
        conn.close()
        bildirim_goster(
            f"{egzersiz_turu.value} ({sure:.0f} dk, ~{yakilan:.0f} kcal) kaydedildi!",
            ft.Colors.PURPLE_700,
        )
        yenile()

    def profil_kaydet(e):
        ad = profil_ad_alani.value.strip() or "Kullanıcı"
        cinsiyet = profil_cinsiyet_sec.value or "Kadın"
        yas = int(sayi_cevir(profil_yas_alani.value, 21))
        boy = sayi_cevir(profil_boy_alani.value, 165.0)
        kilo = sayi_cevir(profil_kilo_alani.value, 60.0)
        aktivite = profil_aktivite_sec.value or "Orta Aktif (Haftada 3-5 gün)"

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE profil
            SET ad_soyad = ?, cinsiyet = ?, yas = ?, boy_cm = ?, kilo_kg = ?, aktivite_duzeyi = ?
            WHERE id = 1
            """,
            (ad, cinsiyet, yas, boy, kilo, aktivite),
        )
        conn.commit()
        conn.close()
        bildirim_goster("Profil güncellendi ve DSÖ kalori, makro ve vitamin hedefleri hesaplandı!")
        yenile()

    def profil_sil(e):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("DELETE FROM profil WHERE id = 1")
        cur.execute("INSERT INTO profil (id) VALUES (1)")
        conn.commit()
        conn.close()

        v_ad, v_cinsiyet, v_yas, v_boy, v_kilo, v_aktivite = profil_getir()
        profil_ad_alani.value = v_ad
        profil_cinsiyet_sec.value = v_cinsiyet
        profil_yas_alani.value = str(v_yas)
        profil_boy_alani.value = str(v_boy)
        profil_kilo_alani.value = str(v_kilo)
        profil_aktivite_sec.value = v_aktivite

        bildirim_goster("Profil bilgileri silindi ve varsayılan değerlere sıfırlandı.", ft.Colors.RED_700)
        yenile()

    def pdf_indir(e):
        pdf_olustur()
        bildirim_goster("PDF raporu oluşturuldu: FiTrack_WHO_Raporu.pdf", ft.Colors.INDIGO_700)

    def csv_indir(e):
        csv_olustur()
        bildirim_goster("CSV dosyası oluşturuldu: FiTrack_WHO_Veriler.csv", ft.Colors.TEAL_800)

    sekme_ozet = ft.Container(
        padding=20,
        expand=True,
        content=ft.Column(
            [
                ft.Row([kart_kcal, kart_su, kart_ms, kart_ekg], spacing=16),
                kart_kapsayici(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Icon(ft.Icons.ANALYTICS, color=ft.Colors.TEAL_700),
                                    ft.Text(
                                        "DSÖ (WHO) Kriterlerine Göre Anlık Sağlık Değerlendirmesi",
                                        size=16,
                                        weight=ft.FontWeight.BOLD,
                                        color=ft.Colors.BLUE_GREY_900,
                                    ),
                                ],
                                spacing=8,
                            ),
                            ft.Divider(height=10, color=ft.Colors.BLUE_GREY_100),
                            uyari_kolonu,
                        ],
                        spacing=10,
                    )
                ),
            ],
            spacing=18,
            scroll=ft.ScrollMode.AUTO,
        ),
    )

    sekme_grafikler = ft.Container(
        padding=20,
        expand=True,
        content=ft.Column(
            [
                kart_kapsayici(
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.INSERT_CHART, color=ft.Colors.TEAL_700),
                            haftalik_ozet_metni,
                        ],
                        spacing=10,
                    )
                ),
                ft.Row(
                    [
                        kart_kapsayici(
                            ft.Column(
                                [
                                    ft.Text("7 Günlük Kalori Trendi (kcal)", weight=ft.FontWeight.BOLD),
                                    grafik_kalori,
                                ]
                            ),
                            expand=True,
                        ),
                        kart_kapsayici(
                            ft.Column(
                                [
                                    ft.Text("7 Günlük Su Tüketimi (ml)", weight=ft.FontWeight.BOLD),
                                    grafik_su,
                                ]
                            ),
                            expand=True,
                        ),
                    ],
                    spacing=16,
                ),
                kart_kapsayici(
                    ft.Column(
                        [
                            ft.Text("7 Günlük Meyve & Sebze Tüketimi (g)", weight=ft.FontWeight.BOLD),
                            grafik_sebze,
                        ]
                    )
                ),
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
        ),
    )

    def manuel_hesapla_butonu(hedef_s):
        def tiklandi(e):
            tek_satir_hesapla(hedef_s)
            ogun_toplamini_guncelle()

        return ft.ElevatedButton(
            "Ölç",
            icon=ft.Icons.CALCULATE,
            bgcolor=ft.Colors.TEAL_50,
            color=ft.Colors.TEAL_800,
            height=30,
            on_click=tiklandi,
        )

    yemek_bolum_kartlari = []
    for i, s in enumerate(yemek_satirlari):
        yemek_bolum_kartlari.append(
            ft.Container(
                bgcolor=ft.Colors.BLUE_GREY_50,
                padding=12,
                border_radius=10,
                border=ft.border.all(1, ft.Colors.BLUE_GREY_100),
                content=ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Text(
                                    f"Bölüm {i + 1}",
                                    weight=ft.FontWeight.BOLD,
                                    size=13,
                                    color=ft.Colors.TEAL_800,
                                ),
                                ft.Row(
                                    [s["durum"], manuel_hesapla_butonu(s)],
                                    spacing=8,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.Row([s["besin"], s["kalori"], s["ms"], s["seker"]], spacing=10),
                        ft.Row([s["yag"], s["doymus"], s["trans"], s["sodyum"]], spacing=10),
                    ],
                    spacing=8,
                ),
            )
        )

    sekme_beslenme = ft.Container(
        padding=20,
        expand=True,
        content=ft.Column(
            [
                kart_kapsayici(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Column(
                                        [
                                            ft.Text(
                                                "Dünya Mutfağı & DSÖ Besin Hesaplayıcı",
                                                size=17,
                                                weight=ft.FontWeight.BOLD,
                                                color=ft.Colors.TEAL_800,
                                            ),
                                            ft.Text(
                                                "Türk ve dünya mutfağından yemekleri yazın; otomatik ölçülür ve tek tıkla kaydedilir.",
                                                size=12,
                                                color=ft.Colors.BLUE_GREY_600,
                                            ),
                                        ],
                                        spacing=2,
                                    ),
                                    ft.Row([ogun_sec, ogun_toplam_kcal_txt], spacing=16),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.Divider(height=8, color=ft.Colors.BLUE_GREY_100),
                            *yemek_bolum_kartlari,
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Tüm Bölümleri Ölç",
                                        icon=ft.Icons.CALCULATE,
                                        bgcolor=ft.Colors.INDIGO_600,
                                        color=ft.Colors.WHITE,
                                        height=46,
                                        on_click=tumunu_hesapla_tiklandi,
                                    ),
                                    ft.ElevatedButton(
                                        "Öğündeki Tüm Besinleri Kaydet",
                                        icon=ft.Icons.ADD_CIRCLE,
                                        bgcolor=ft.Colors.TEAL_700,
                                        color=ft.Colors.WHITE,
                                        height=46,
                                        on_click=besin_kaydet,
                                    ),
                                ],
                                spacing=12,
                            ),
                        ],
                        spacing=12,
                    )
                )
            ],
            scroll=ft.ScrollMode.AUTO,
        ),
    )

    sekme_su_egzersiz = ft.Container(
        padding=20,
        expand=True,
        content=ft.Row(
            [
                kart_kapsayici(
                    ft.Column(
                        [
                            ft.Text(
                                "Hızlı Su Takibi",
                                size=17,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.BLUE_700,
                            ),
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "+200 ml (1 Bardak)",
                                        icon=ft.Icons.LOCAL_DRINK,
                                        bgcolor=ft.Colors.BLUE_50,
                                        color=ft.Colors.BLUE_800,
                                        on_click=lambda e: hizli_su_ekle(200),
                                    ),
                                    ft.ElevatedButton(
                                        "+500 ml (1 Şişe)",
                                        icon=ft.Icons.WATER_DROP,
                                        bgcolor=ft.Colors.BLUE_50,
                                        color=ft.Colors.BLUE_800,
                                        on_click=lambda e: hizli_su_ekle(500),
                                    ),
                                ],
                                spacing=10,
                            ),
                            ft.Row(
                                [
                                    su_alani,
                                    ft.ElevatedButton(
                                        "Ekle",
                                        bgcolor=ft.Colors.BLUE_600,
                                        color=ft.Colors.WHITE,
                                        height=46,
                                        on_click=ozel_su_kaydet,
                                    ),
                                ],
                                spacing=10,
                            ),
                        ],
                        spacing=14,
                    ),
                    expand=True,
                ),
                kart_kapsayici(
                    ft.Column(
                        [
                            ft.Text(
                                "Fiziksel Aktivite & Egzersiz Kaydı",
                                size=17,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.PURPLE_700,
                            ),
                            egzersiz_turu,
                            aerobik_alani,
                            tahmini_yakilan_txt,
                            kuvvet_onay,
                            ft.ElevatedButton(
                                "Aktiviteyi Kaydet",
                                icon=ft.Icons.FITNESS_CENTER,
                                bgcolor=ft.Colors.PURPLE_600,
                                color=ft.Colors.WHITE,
                                height=44,
                                on_click=egzersiz_kaydet,
                            ),
                        ],
                        spacing=12,
                    ),
                    expand=True,
                ),
            ],
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.START,
        ),
    )

    sekme_gecmis = ft.Container(
        padding=20,
        expand=True,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.ElevatedButton(
                            "Haftalık PDF Raporu Oluştur",
                            icon=ft.Icons.PICTURE_AS_PDF,
                            bgcolor=ft.Colors.INDIGO_600,
                            color=ft.Colors.WHITE,
                            on_click=pdf_indir,
                        ),
                        ft.ElevatedButton(
                            "Verileri CSV Olarak Dışa Aktar",
                            icon=ft.Icons.TABLE_VIEW,
                            bgcolor=ft.Colors.TEAL_700,
                            color=ft.Colors.WHITE,
                            on_click=csv_indir,
                        ),
                        ft.ElevatedButton(
                            "Bugünün Kayıtlarını Sil",
                            icon=ft.Icons.DELETE_SWEEP,
                            bgcolor=ft.Colors.ORANGE_700,
                            color=ft.Colors.WHITE,
                            on_click=bugunku_kayitlari_sil,
                        ),
                        ft.ElevatedButton(
                            "Tüm Kayıtları Sıfırla",
                            icon=ft.Icons.DELETE_FOREVER,
                            bgcolor=ft.Colors.RED_700,
                            color=ft.Colors.WHITE,
                            on_click=tum_kayitlari_sil,
                        ),
                    ],
                    spacing=12,
                    wrap=True,
                ),
                kart_kapsayici(
                    ft.Column(
                        [gecmis_tablosu],
                        scroll=ft.ScrollMode.AUTO,
                    )
                ),
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
        ),
    )

    sekme_profil = ft.Container(
        padding=20,
        expand=True,
        content=ft.Column(
            [
                kart_kapsayici(
                    ft.Column(
                        [
                            ft.Text(
                                "Kişisel Profil & Dinamik DSÖ (WHO) Besin Gereksinimleri",
                                size=17,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.TEAL_800,
                            ),
                            ft.Row([profil_ad_alani, profil_cinsiyet_sec, profil_yas_alani], spacing=12),
                            ft.Row([profil_boy_alani, profil_kilo_alani, profil_aktivite_sec], spacing=12),
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Profili Kaydet ve Hedefleri Güncelle",
                                        icon=ft.Icons.SAVE,
                                        bgcolor=ft.Colors.TEAL_700,
                                        color=ft.Colors.WHITE,
                                        height=44,
                                        on_click=profil_kaydet,
                                    ),
                                    ft.ElevatedButton(
                                        "Profili Sil / Sıfırla",
                                        icon=ft.Icons.PERSON_REMOVE,
                                        bgcolor=ft.Colors.RED_700,
                                        color=ft.Colors.WHITE,
                                        height=44,
                                        on_click=profil_sil,
                                    ),
                                ],
                                spacing=12,
                            ),
                        ],
                        spacing=14,
                    )
                ),
                ft.Row(
                    [
                        kart_kapsayici(
                            ft.Column(
                                [
                                    ft.Text("Vücut Kitle İndeksi (VKİ)", size=12, color=ft.Colors.BLUE_GREY_600),
                                    vki_sonuc_txt,
                                    vki_kategori_txt,
                                ]
                            ),
                            expand=True,
                        ),
                        kart_kapsayici(
                            ft.Column(
                                [
                                    ft.Text("Bazal Metabolizma Hızı (BMR)", size=12, color=ft.Colors.BLUE_GREY_600),
                                    bmr_sonuc_txt,
                                    ft.Text("Mifflin-St Jeor Denklemi", size=12, color=ft.Colors.BLUE_GREY_500),
                                ]
                            ),
                            expand=True,
                        ),
                        kart_kapsayici(
                            ft.Column(
                                [
                                    ft.Text("Günlük Kalori İhtiyacı (TDEE)", size=12, color=ft.Colors.BLUE_GREY_600),
                                    tdee_sonuc_txt,
                                    ft.Text("DSÖ Aktivite Katsayısı Dahil", size=12, color=ft.Colors.BLUE_GREY_500),
                                ]
                            ),
                            expand=True,
                        ),
                    ],
                    spacing=16,
                ),
                ft.Row(
                    [
                        kart_kapsayici(
                            ft.Column(
                                [
                                    ft.Text("Günlük Protein İhtiyacı", size=12, color=ft.Colors.BLUE_GREY_600),
                                    protein_sonuc_txt,
                                    protein_alt_txt,
                                ]
                            ),
                            expand=True,
                        ),
                        kart_kapsayici(
                            ft.Column(
                                [
                                    ft.Text("Günlük Karbonhidrat İhtiyacı", size=12, color=ft.Colors.BLUE_GREY_600),
                                    karb_sonuc_txt,
                                    karb_alt_txt,
                                ]
                            ),
                            expand=True,
                        ),
                        kart_kapsayici(
                            ft.Column(
                                [
                                    ft.Text("Günlük Toplam Yağ Sınırı", size=12, color=ft.Colors.BLUE_GREY_600),
                                    yag_sonuc_txt,
                                    yag_alt_txt,
                                ]
                            ),
                            expand=True,
                        ),
                    ],
                    spacing=16,
                ),
                kart_kapsayici(
                    ft.Column(
                        [
                            ft.Text(
                                "DSÖ (WHO) Günlük Vitamin & Mineral Gereksinimleriniz",
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.TEAL_900,
                            ),
                            vitamin_tablosu,
                        ],
                        spacing=10,
                    )
                ),
                kart_kapsayici(
                    ft.Column(
                        [
                            ft.Text(
                                "DSÖ (WHO) Beslenme Sınırları Özeti",
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.TEAL_900,
                            ),
                            dso_dinamik_bilgi_txt,
                        ],
                        spacing=8,
                    )
                ),
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
        ),
    )

    sekme_listesi = [
        ("Özet & DSÖ Analizi", ft.Icons.DASHBOARD, sekme_ozet),
        ("Haftalık Grafikler", ft.Icons.BAR_CHART, sekme_grafikler),
        ("Beslenme Ekle", ft.Icons.RESTAURANT, sekme_beslenme),
        ("Su & Egzersiz", ft.Icons.FITNESS_CENTER, sekme_su_egzersiz),
        ("Kayıtlar & Raporlar", ft.Icons.HISTORY, sekme_gecmis),
        ("Profil & Hedefler", ft.Icons.PERSON_OUTLINE, sekme_profil),
    ]

    icerik_alani = ft.Container(content=sekme_ozet, expand=True)
    sekme_butonlari = []

    def sekme_degistir(secilen_indeks):
        icerik_alani.content = sekme_listesi[secilen_indeks][2]
        for idx_btn, btn in enumerate(sekme_butonlari):
            if idx_btn == secilen_indeks:
                btn.bgcolor = ft.Colors.TEAL_700
                btn.color = ft.Colors.WHITE
            else:
                btn.bgcolor = ft.Colors.WHITE
                btn.color = ft.Colors.BLUE_GREY_800
        page.update()

    for idx_s, (baslik_s, ikon_s, _) in enumerate(sekme_listesi):
        btn_s = ft.ElevatedButton(
            text=baslik_s,
            icon=ikon_s,
            bgcolor=ft.Colors.TEAL_700 if idx_s == 0 else ft.Colors.WHITE,
            color=ft.Colors.WHITE if idx_s == 0 else ft.Colors.BLUE_GREY_800,
            elevation=1,
            on_click=lambda e, i=idx_s: sekme_degistir(i),
        )
        sekme_butonlari.append(btn_s)

    sekme_cubugu = ft.Container(
        content=ft.Row(sekme_butonlari, spacing=8, scroll=ft.ScrollMode.AUTO),
        bgcolor=ft.Colors.WHITE,
        padding=ft.padding.symmetric(horizontal=16, vertical=10),
        border=ft.border.only(bottom=ft.BorderSide(1, ft.Colors.BLUE_GREY_100)),
    )

    page.add(
        ft.Column(
            [
                sekme_cubugu,
                durum_bandi,
                icerik_alani,
            ],
            spacing=0,
            expand=True,
        )
    )
    yenile()


if __name__ == "__main__":
    ft.app(target=main)