import datetime
import importlib
import inspect
import json
import os
import sqlite3
import traceback
import urllib.request
import flet as ft
from fpdf import FPDF

# ==========================================
# FLET SÜRÜM UYUMLULUK KATMANI (PC + ANDROID APK 0.80+)
# ==========================================
if hasattr(ft, "Alignment"):
    ALIGN_CENTER = ft.Alignment(0, 0)
    ALIGN_CENTER_LEFT = ft.Alignment(-1, 0)
    ALIGN_CENTER_RIGHT = ft.Alignment(1, 0)
else:
    ALIGN_CENTER = getattr(ft.alignment, "center", None)
    ALIGN_CENTER_LEFT = getattr(ft.alignment, "center_left", None)
    ALIGN_CENTER_RIGHT = getattr(ft.alignment, "center_right", None)


def kenarlik_yap(kalinlik: float, renk: str):
    if hasattr(ft, "Border") and hasattr(ft.Border, "all"):
        return ft.Border.all(kalinlik, renk)
    return ft.border.all(kalinlik, renk)


def ic_bosluk_simetrik(yatay: float, dikey: float):
    if hasattr(ft, "Padding") and hasattr(ft.Padding, "symmetric"):
        return ft.Padding.symmetric(horizontal=yatay, vertical=dikey)
    return ft.padding.symmetric(horizontal=yatay, vertical=dikey)


def guvenli_enum(enum_isimleri, uye_adi: str, yedek=None):
    for isim in enum_isimleri:
        enum_obj = getattr(ft, isim, None)
        if enum_obj is not None and hasattr(enum_obj, uye_adi):
            return getattr(enum_obj, uye_adi)
    return yedek


RENK_BEYAZ = ft.Colors.WHITE if hasattr(ft, "Colors") else ft.colors.WHITE
IKON_SETI = ft.Icons if hasattr(ft, "Icons") else ft.icons

FIT_CONTAIN = guvenli_enum(["BoxFit", "ImageFit"], "CONTAIN", "contain")
FILE_TYPE_IMAGE = guvenli_enum(["FilePickerFileType", "FileType"], "IMAGE", "image")
SCROLL_AUTO = guvenli_enum(["ScrollMode"], "AUTO", "auto")
THEME_LIGHT = guvenli_enum(["ThemeMode"], "LIGHT", "light")
ALIGN_TEXT_CENTER = guvenli_enum(["TextAlign"], "CENTER", "center")
FONT_BOLD = guvenli_enum(["FontWeight"], "BOLD", "bold")
FONT_W600 = guvenli_enum(["FontWeight"], "W_600", "w600")
MAIN_SPACE_BETWEEN = guvenli_enum(["MainAxisAlignment"], "SPACE_BETWEEN", "spaceBetween")
MAIN_CENTER = guvenli_enum(["MainAxisAlignment"], "CENTER", "center")
CROSS_CENTER = guvenli_enum(["CrossAxisAlignment"], "CENTER", "center")
CROSS_START = guvenli_enum(["CrossAxisAlignment"], "START", "start")
KB_NUMBER = guvenli_enum(["KeyboardType"], "NUMBER", "number")

BOS_PNG_DATA_URI = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="


# SÜRÜM BAĞIMSIZ BUTON OLUŞTURUCULAR (ElevatedButton / OutlinedButton / TextButton yerine güvenli)
def buton_yap(metin: str, ikon=None, bgcolor: str = "#00897B", color: str = "#FFFFFF", height=None, on_click=None):
    icerik = []
    if ikon is not None:
        icerik.append(ft.Icon(ikon, color=color, size=18))
    icerik.append(ft.Text(metin, color=color, weight=FONT_BOLD, size=13))
    return ft.Container(
        padding=ic_bosluk_simetrik(16, 10),
        height=height,
        border_radius=10,
        bgcolor=bgcolor,
        alignment=ALIGN_CENTER,
        on_click=on_click,
        shadow=ft.BoxShadow(blur_radius=4, color="#1F000000", offset=ft.Offset(0, 2)),
        content=ft.Row(icerik, tight=True, spacing=6, alignment=MAIN_CENTER),
    )


def cerceveli_buton_yap(metin: str, ikon=None, height=None, on_click=None, kenar_renk: str = "#00897B", yazi_renk: str = "#00897B", style=None):
    icerik = []
    if ikon is not None:
        icerik.append(ft.Icon(ikon, color=yazi_renk, size=18))
    icerik.append(ft.Text(metin, color=yazi_renk, weight=FONT_BOLD, size=13))
    return ft.Container(
        padding=ic_bosluk_simetrik(14, 9),
        height=height,
        border_radius=10,
        bgcolor="transparent",
        border=kenarlik_yap(1.5, kenar_renk),
        alignment=ALIGN_CENTER,
        on_click=on_click,
        content=ft.Row(icerik, tight=True, spacing=6, alignment=MAIN_CENTER),
    )


def metin_buton_yap(metin: str, on_click=None, renk: str = "#455A64"):
    return ft.Container(
        padding=ic_bosluk_simetrik(12, 8),
        border_radius=8,
        on_click=on_click,
        content=ft.Text(metin, color=renk, weight=FONT_BOLD, size=13),
    )


DB_NAME = "who_fitrack.db"

# Renk Paleti
RENK_ARKA_PLAN = "#F3F6FA"
RENK_ANA = "#00897B"
RENK_ANA_KOYU = "#005B4F"
RENK_PROTEIN = "#5E35B1"
RENK_KARB = "#FB8C00"
RENK_YAG = "#2E7D32"
RENK_SEKER = "#E53935"
RENK_SODYUM = "#00ACC1"
RENK_SU = "#039BE5"
RENK_FAVORI = "#F9A825"


# ==========================================
# 1. VERİTABANI KURULUMU VE OTOMATİK ONARIM
# ==========================================
def veritabani_hazirla():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS profil (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        ad TEXT,
        yas INTEGER,
        cinsiyet TEXT,
        boy_cm REAL,
        kilo_kg REAL,
        aktivite_katsayi REAL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS ogunler (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tarih TEXT NOT NULL,
        ogun_tipi TEXT NOT NULL,
        besin_adi TEXT NOT NULL,
        kalori REAL DEFAULT 0,
        protein REAL DEFAULT 0,
        karbonhidrat REAL DEFAULT 0,
        yag REAL DEFAULT 0,
        seker REAL DEFAULT 0,
        sodyum_mg REAL DEFAULT 0
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS gunluk_aktivite (
        tarih TEXT PRIMARY KEY,
        su_ml INTEGER DEFAULT 0,
        egzersiz_dk INTEGER DEFAULT 0,
        yakilan_kalori REAL DEFAULT 0,
        egzersiz_notu TEXT DEFAULT ''
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS favoriler (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ad TEXT NOT NULL,
        varsayilan_ogun TEXT NOT NULL,
        kalori REAL DEFAULT 0,
        protein REAL DEFAULT 0,
        karbonhidrat REAL DEFAULT 0,
        yag REAL DEFAULT 0,
        seker REAL DEFAULT 0,
        sodyum_mg REAL DEFAULT 0,
        icerik_ozeti TEXT DEFAULT ''
    )
    """)

    for tablo in ("ogunler", "favoriler"):
        cur.execute(f"PRAGMA table_info({tablo})")
        sutunlar = [row[1] for row in cur.fetchall()]
        if "seker" not in sutunlar:
            cur.execute(f"ALTER TABLE {tablo} ADD COLUMN seker REAL DEFAULT 0")
        if "sodyum_mg" not in sutunlar:
            cur.execute(f"ALTER TABLE {tablo} ADD COLUMN sodyum_mg REAL DEFAULT 0")
        if tablo == "favoriler" and "icerik_ozeti" not in sutunlar:
            cur.execute("ALTER TABLE favoriler ADD COLUMN icerik_ozeti TEXT DEFAULT ''")

    cur.execute("SELECT COUNT(*) FROM profil")
    if cur.fetchone()[0] == 0:
        cur.execute("""
        INSERT INTO profil (id, ad, yas, cinsiyet, boy_cm, kilo_kg, aktivite_katsayi)
        VALUES (1, 'Kullanıcı', 22, 'Kadın', 165, 65, 1.375)
        """)

    conn.commit()
    conn.close()


def dso_vki_analizi(boy_cm: float, kilo_kg: float):
    boy_m = max(boy_cm / 100.0, 0.5)
    vki = round(kilo_kg / (boy_m ** 2), 1)
    ideal_min = round(18.5 * (boy_m ** 2), 1)
    ideal_max = round(24.9 * (boy_m ** 2), 1)

    if vki < 18.5:
        return {
            "vki": vki,
            "kategori": "Zayıf (Düşük Kilolu)",
            "renk": "#0288D1",
            "arka_renk": "#E1F5FE",
            "kalori_fark": 300,
            "yorum": f"DSÖ referansına göre (18.5 - 24.9 kg/m²) zayıf kategorisindesiniz. Sağlıklı kilo artışı için günlük +300 kcal dengeli enerji fazlası önerilir. İdeal kilo aralığınız: {ideal_min} - {ideal_max} kg.",
            "ideal_aralik": f"{ideal_min} - {ideal_max} kg",
        }
    elif vki < 25.0:
        return {
            "vki": vki,
            "kategori": "Normal Kilolu (DSÖ Sağlıklı Aralık)",
            "renk": "#2E7D32",
            "arka_renk": "#E8F5E9",
            "kalori_fark": 0,
            "yorum": f"Tebrikler! DSÖ yetişkin VKİ sınırlarına (18.5 - 24.9 kg/m²) göre normal ve sağlıklı aralıktasınız. Mevcut kilonuzu korumak için günlük enerji dengenizi sürdürün. İdeal aralığınız: {ideal_min} - {ideal_max} kg.",
            "ideal_aralik": f"{ideal_min} - {ideal_max} kg",
        }
    elif vki < 30.0:
        return {
            "vki": vki,
            "kategori": "Fazla Kilolu (Pre-Obezite Sınırı)",
            "renk": "#EF6C00",
            "arka_renk": "#FFF3E0",
            "kalori_fark": -400,
            "yorum": f"DSÖ referansına göre (25.0 - 29.9 kg/m²) fazla kilolu (obezite öncesi) sınırındasınız. Haftalık 0.5 kg sağlıklı kayıp için günlük -400 kcal kontrollü açık ve haftada en az 150 dk aerobik egzersiz önerilir. İdeal aralığınız: {ideal_min} - {ideal_max} kg.",
            "ideal_aralik": f"{ideal_min} - {ideal_max} kg",
        }
    elif vki < 35.0:
        return {
            "vki": vki,
            "kategori": "1. Derece Obezite (DSÖ Sınıf I)",
            "renk": "#D84315",
            "arka_renk": "#FBE9E7",
            "kalori_fark": -500,
            "yorum": f"DSÖ sınıflandırmasına göre (30.0 - 34.9 kg/m²) 1. Derece Obezite grubundasınız. Kardiyometabolik riskleri azaltmak için günlük -500 kcal açık, serbest şeker (<%5) ve sodyum (<2000 mg) kısıtlaması önerilir. İdeal aralığınız: {ideal_min} - {ideal_max} kg.",
            "ideal_aralik": f"{ideal_min} - {ideal_max} kg",
        }
    elif vki < 40.0:
        return {
            "vki": vki,
            "kategori": "2. Derece Obezite (DSÖ Sınıf II)",
            "renk": "#C62828",
            "arka_renk": "#FFEBEE",
            "kalori_fark": -600,
            "yorum": f"DSÖ sınıflandırmasına göre (35.0 - 39.9 kg/m²) 2. Derece Obezite grubundasınız. Hekim/diyetisyen eşliğinde kontrollü kalori açığı (-600 kcal) ve düşük glisemik yüklü beslenme planı önerilir. İdeal aralığınız: {ideal_min} - {ideal_max} kg.",
            "ideal_aralik": f"{ideal_min} - {ideal_max} kg",
        }
    else:
        return {
            "vki": vki,
            "kategori": "3. Derece Obezite (Morbid / Sınıf III)",
            "renk": "#8E0000",
            "arka_renk": "#FFCDD2",
            "kalori_fark": -700,
            "yorum": f"DSÖ sınıflandırmasına göre (≥40.0 kg/m²) 3. Derece (Yüksek Riskli) Obezite grubundasınız. Klinik beslenme uzmanı kontrolünde takip önerilir. İdeal aralığınız: {ideal_min} - {ideal_max} kg.",
            "ideal_aralik": f"{ideal_min} - {ideal_max} kg",
        }


def who_hedefleri_hesapla():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT ad, yas, cinsiyet, boy_cm, kilo_kg, aktivite_katsayi FROM profil WHERE id = 1")
    ad, yas, cinsiyet, boy, kilo, katsayi = cur.fetchone()
    conn.close()

    vki_bilgi = dso_vki_analizi(boy, kilo)

    if cinsiyet == "Erkek":
        bmr = (10 * kilo) + (6.25 * boy) - (5 * yas) + 5
    else:
        bmr = (10 * kilo) + (6.25 * boy) - (5 * yas) - 161

    idame_kalori = round(bmr * katsayi)
    gunluk_kalori = max(1200, idame_kalori + vki_bilgi["kalori_fark"])

    protein_g = round(max(kilo * 0.83, (gunluk_kalori * 0.15) / 4), 1)
    karb_g = round((gunluk_kalori * 0.55) / 4, 1)
    yag_g = round((gunluk_kalori * 0.30) / 9, 1)
    seker_ust_sinir_g = round((gunluk_kalori * 0.10) / 4, 1)
    sodyum_ust_sinir_mg = 2000
    su_hedef_ml = round(kilo * 35)

    return {
        "ad": ad,
        "yas": yas,
        "cinsiyet": cinsiyet,
        "boy_cm": boy,
        "kilo_kg": kilo,
        "aktivite_katsayi": katsayi,
        "bmr": round(bmr),
        "idame_kalori": idame_kalori,
        "kalori": gunluk_kalori,
        "protein": protein_g,
        "karbonhidrat": karb_g,
        "yag": yag_g,
        "seker_sinir": seker_ust_sinir_g,
        "sodyum_sinir": sodyum_ust_sinir_mg,
        "su_ml": su_hedef_ml,
        "vki_bilgi": vki_bilgi,
    }


# ==========================================
# KIRMIZI ETİKET (TRAFİK IŞIĞI) & DSÖ SKOR HESAPLAMA
# ==========================================
def trafik_isigi_analizi(kalori: float, yag: float, seker: float, sodyum_mg: float):
    uyarilar = []
    kirmizi_sayisi = 0
    sari_sayisi = 0

    if sodyum_mg >= 700:
        kirmizi_sayisi += 1
        uyarilar.append("Yüksek Sodyum")
    elif sodyum_mg >= 350:
        sari_sayisi += 1
        uyarilar.append("Orta Sodyum")

    if seker >= 15:
        kirmizi_sayisi += 1
        uyarilar.append("Yüksek Şeker")
    elif seker >= 7:
        sari_sayisi += 1
        uyarilar.append("Orta Şeker")

    if yag >= 20:
        kirmizi_sayisi += 1
        uyarilar.append("Yüksek Yağ")
    elif yag >= 10:
        sari_sayisi += 1
        uyarilar.append("Orta Yağ")

    if kirmizi_sayisi > 0:
        detay = ", ".join(uyarilar)
        return {
            "etiket": f"🔴 Kırmızı Etiket ({detay})",
            "bg": "#FFEBEE",
            "fg": "#C62828",
        }
    elif sari_sayisi > 0:
        detay = ", ".join(uyarilar)
        return {
            "etiket": f"🟡 Sarı Etiket ({detay})",
            "bg": "#FFF8E1",
            "fg": "#EF6C00",
        }
    else:
        return {
            "etiket": "🟢 Yeşil Etiket (DSÖ Dengeli)",
            "bg": "#E8F5E9",
            "fg": "#2E7D32",
        }


def gunluk_dso_skoru_hesapla(top_kal: float, top_prot: float, top_seker: float, top_sodyum: float, su_ml: int, hedef: dict):
    if top_kal == 0 and su_ml == 0:
        return {
            "puan": 0,
            "durum": "Veri Bekleniyor",
            "renk": "#607D8B",
            "arka": "#ECEFF1",
            "aciklama": "Bugün henüz öğün veya su kaydı girilmedi. Kayıt girdikçe DSÖ uyum puanınız hesaplanacaktır.",
        }

    puan = 0

    if top_kal > 0:
        sapma_orani = abs(top_kal - hedef["kalori"]) / max(hedef["kalori"], 1)
        if sapma_orani <= 0.12:
            puan += 30
        elif sapma_orani <= 0.25:
            puan += 20
        else:
            puan += 10

    prot_oran = min(top_prot / max(hedef["protein"], 1), 1.0)
    puan += round(prot_oran * 20)

    if top_seker <= hedef["seker_sinir"]:
        puan += 20
    elif top_seker <= hedef["seker_sinir"] * 1.3:
        puan += 10

    if top_sodyum <= hedef["sodyum_sinir"]:
        puan += 15
    elif top_sodyum <= 2600:
        puan += 7

    su_oran = min(su_ml / max(hedef["su_ml"], 1), 1.0)
    puan += round(su_oran * 15)

    puan = min(100, max(0, puan))

    if puan >= 80:
        return {"puan": puan, "durum": "Mükemmel DSÖ Uyumu", "renk": "#2E7D32", "arka": "#E8F5E9", "aciklama": "Enerji, makro, düşük şeker/sodyum ve su hedefleriniz DSÖ standartlarıyla yüksek uyum içinde."}
    elif puan >= 55:
        return {"puan": puan, "durum": "İyi / Geliştirilebilir", "renk": "#EF6C00", "arka": "#FFF3E0", "aciklama": "Genel dengeniz iyi; eksik kalan protein veya su hedefini tamamlayarak puanınızı 80 üzerine çıkarabilirsiniz."}
    else:
        return {"puan": puan, "durum": "Dikkat Gerektiriyor", "renk": "#C62828", "arka": "#FFEBEE", "aciklama": "Kalori dengesi, aşırı şeker/sodyum alımı veya düşük su tüketimi nedeniyle DSÖ uyum skorunuz düşük."}


# ==========================================
# 2. KAPSAMLI TÜRK VE DÜNYA MUTFAĞI BESİN VERİTABANI
# ==========================================
HAZIR_BESINLER = {
    # --- TÜRK KAHVALTILIKLARI ---
    "[Türk Kahvaltı] Haşlanmış Yumurta (1 adet)": (78, 6.3, 0.6, 5.3, 0.0, 62),
    "[Türk Kahvaltı] Sahanda Yumurta (2 yumurtalı)": (215, 13.0, 1.2, 17.5, 0.4, 190),
    "[Türk Kahvaltı] Menemen (1 porsiyon - 200g)": (230, 11.5, 9.0, 16.5, 4.5, 410),
    "[Türk Kahvaltı] Sucuklu Yumurta (1 porsiyon)": (340, 18.0, 2.0, 28.5, 0.5, 680),
    "[Türk Kahvaltı] Beyaz Peynir (1 dilim - 30g)": (80, 5.1, 0.8, 6.2, 0.5, 260),
    "[Türk Kahvaltı] Kaşar Peyniri (1 dilim - 30g)": (105, 7.5, 0.5, 8.2, 0.2, 190),
    "[Türk Kahvaltı] Tulum / Ezine Peyniri (30g)": (95, 5.8, 0.6, 7.6, 0.3, 290),
    "[Türk Kahvaltı] Lor Peyniri (3 yemek kaşığı - 60g)": (65, 8.2, 2.0, 2.5, 1.8, 95),
    "[Türk Kahvaltı] Siyah / Yeşil Zeytin (5 adet)": (35, 0.3, 1.0, 3.5, 0.0, 240),
    "[Türk Kahvaltı] Bal & Kaymak (1 tatlı kaşığı)": (115, 0.6, 12.5, 7.0, 12.0, 12),
    "[Türk Kahvaltı] Tahin & Pekmez (1 yemek kaşığı karışım)": (110, 2.1, 13.5, 5.5, 11.5, 18),
    "[Türk Kahvaltı] Reçel / Marmelat (1 yemek kaşığı)": (55, 0.1, 13.5, 0.0, 13.0, 5),
    "[Türk Kahvaltı] Tereyağı (1 tatlı kaşığı - 10g)": (72, 0.1, 0.0, 8.1, 0.0, 65),
    "[Türk Kahvaltı] Ankara / Sokak Simidi (1 adet - 100g)": (290, 9.0, 54.0, 4.2, 2.5, 480),
    "[Türk Kahvaltı] Açma / Sade Poğaça (1 adet - 80g)": (275, 5.8, 34.0, 13.0, 3.5, 390),
    "[Türk Kahvaltı] Peynirli Su Böreği (1 dilim - 150g)": (365, 14.5, 36.0, 18.0, 1.5, 540),
    "[Türk Kahvaltı] Kıymalı / Peynirli Kol Böreği (1 porsiyon)": (390, 13.0, 40.0, 19.5, 1.2, 580),
    "[Türk Kahvaltı] Peynirli Gözleme (1 adet)": (340, 13.5, 44.0, 12.0, 1.5, 490),
    "[Türk Kahvaltı] Kaşarlı Tost (Tam Buğday - 1 adet)": (310, 15.5, 32.0, 13.0, 2.5, 560),
    "[Türk Kahvaltı] Tam Buğday Ekmeği (1 dilim - 25g)": (65, 2.6, 12.0, 0.8, 1.2, 130),
    "[Türk Kahvaltı] Beyaz Ekmek (1 dilim - 25g)": (68, 2.2, 13.5, 0.4, 0.8, 145),
    "[Türk Kahvaltı] Yulaf Ezmesi (40g)": (150, 5.0, 27.0, 2.8, 0.4, 2),
    "[Türk Kahvaltı] Domates & Salatalık Söğüş (1 tabak)": (35, 1.3, 6.5, 0.3, 3.8, 10),

    # --- TÜRK ÇORBALARI ---
    "[Türk Çorba] Kırmızı Mercimek Çorbası (1 kase - 250ml)": (135, 7.8, 20.0, 2.6, 1.5, 390),
    "[Türk Çorba] Ezogelin Çorbası (1 kase - 250ml)": (145, 7.2, 22.5, 3.0, 2.0, 420),
    "[Türk Çorba] Tarhana Çorbası (1 kase - 250ml)": (150, 5.5, 23.0, 3.8, 2.2, 460),
    "[Türk Çorba] Yayla Çorbası (1 kase - 250ml)": (140, 6.0, 17.5, 5.0, 3.0, 370),
    "[Türk Çorba] Tavuk Suyu / Şehriye Çorbası (1 kase)": (125, 8.5, 14.0, 3.8, 1.0, 440),
    "[Türk Çorba] İşkembe / Kelle Paça Çorbası (1 kase)": (260, 22.0, 6.0, 16.5, 0.5, 620),
    "[Türk Çorba] Domates Çorbası (1 kase)": (115, 2.8, 16.5, 4.2, 5.5, 410),

    # --- TÜRK SULU YEMEKLERİ & ZEYTİNYAĞLILAR ---
    "[Türk Yemek] Etli Kuru Fasulye (1 porsiyon - 250g)": (310, 18.5, 34.0, 11.0, 3.0, 520),
    "[Türk Yemek] Etli Nohut Yemeği (1 porsiyon - 250g)": (320, 17.5, 36.0, 11.5, 2.8, 490),
    "[Türk Yemek] İzmir Köfte (1 porsiyon - 250g)": (380, 22.0, 21.0, 23.0, 3.5, 580),
    "[Türk Yemek] Karnıyarık (1 adet - 220g)": (290, 14.5, 14.0, 19.5, 5.0, 480),
    "[Türk Yemek] İmam Bayıldı (Zeytinyağlı - 1 adet)": (210, 3.2, 16.0, 15.0, 6.5, 340),
    "[Türk Yemek] Etli Yaprak Sarma (6 adet - 180g)": (265, 12.0, 28.0, 11.5, 2.0, 490),
    "[Türk Yemek] Zeytinyağlı Yaprak Sarma (6 adet - 150g)": (220, 3.5, 31.0, 9.0, 2.5, 430),
    "[Türk Yemek] Etli Biber Dolması (2 adet - 240g)": (290, 14.0, 30.0, 12.5, 4.0, 470),
    "[Türk Yemek] Kıymalı Ispanak Yemeği (1 porsiyon)": (185, 11.5, 11.0, 10.5, 2.0, 360),
    "[Türk Yemek] Zeytinyağlı Taze Fasulye (1 porsiyon)": (145, 3.2, 14.5, 8.5, 5.0, 310),
    "[Türk Yemek] Zeytinyağlı Kabak / Mücver (2 adet)": (210, 6.5, 18.0, 12.5, 3.0, 350),
    "[Türk Yemek] Hünkar Beğendi (1 porsiyon - 300g)": (490, 26.0, 24.0, 32.0, 4.5, 640),
    "[Türk Yemek] Tas Kebabı (1 porsiyon - 220g)": (340, 25.0, 12.0, 21.0, 3.0, 510),
    "[Türk Yemek] Kayseri Mantısı (Yoğurtlu - 1 tabak)": (440, 19.0, 54.0, 16.0, 3.5, 610),
    "[Türk Yemek] Çiğ Börek (2 adet - 180g)": (460, 17.0, 44.0, 24.0, 1.5, 590),

    # --- TÜRK KEBAP, IZGARA & PİDE / DÜRÜM ---
    "[Türk Kebap] Adana / Urfa Kebap (1 porsiyon - 180g)": (430, 28.0, 6.0, 32.5, 1.5, 740),
    "[Türk Kebap] İskender Kebap (1 porsiyon - 380g)": (760, 36.0, 62.0, 40.0, 6.5, 1150),
    "[Türk Kebap] Tavuk Şiş / Izgara Tavuk Göğsü (180g)": (280, 48.0, 2.0, 8.0, 0.5, 290),
    "[Türk Kebap] Izgara Köfte (5 adet - 150g)": (335, 27.5, 5.0, 22.5, 0.6, 510),
    "[Türk Kebap] Et Döner Dürüm (1 adet - 250g)": (540, 31.0, 48.0, 24.5, 3.0, 890),
    "[Türk Kebap] Tavuk Döner Dürüm (1 adet - 250g)": (460, 29.0, 49.0, 16.0, 3.2, 820),
    "[Türk Kebap] Lahmacun (1 adet - 130g)": (255, 12.5, 33.0, 8.0, 2.2, 470),
    "[Türk Kebap] Kıymalı Pide (1 porsiyon - 250g)": (560, 24.0, 64.0, 23.0, 2.5, 780),
    "[Türk Kebap] Kaşarlı Pide (1 porsiyon - 250g)": (610, 26.0, 62.0, 28.0, 2.0, 820),
    "[Türk Kebap] Çiğ Köfte Dürüm (Lavaşlı - 1 adet)": (340, 9.5, 56.0, 8.5, 3.5, 690),
    "[Türk Kebap] Kokoreç (Yarım Ekmek)": (470, 22.0, 45.0, 22.0, 2.0, 840),
    "[Türk Kebap] Tantuni Dürüm (Et - 1 adet)": (430, 24.0, 44.0, 17.5, 2.5, 720),
    "[Türk Kebap] Kumpir (Karışık - 1 adet)": (680, 18.0, 82.0, 31.0, 6.0, 920),
    "[Türk Kebap] Islak Hamburger (1 adet)": (275, 12.0, 29.0, 12.0, 4.5, 540),

    # --- PİLAV, MAKARNA & SALATA ---
    "[Pilav & Makarna] Tereyağlı Pirinç Pilavı (1 porsiyon - 150g)": (245, 4.2, 41.0, 7.0, 0.4, 340),
    "[Pilav & Makarna] Bulgur Pilavı (1 porsiyon - 150g)": (185, 5.5, 35.0, 2.5, 0.8, 260),
    "[Pilav & Makarna] Sade Haşlanmış Makarna (1 tabak - 180g)": (230, 8.0, 45.0, 1.5, 1.0, 180),
    "[Pilav & Makarna] Soslu / Kıymalı Makarna (1 tabak)": (360, 16.0, 46.0, 12.0, 3.5, 480),
    "[Salata] Çoban Salata (Zeytinyağlı - 1 kase)": (110, 1.8, 8.5, 7.5, 4.5, 140),
    "[Salata] Mevsim Salata (1 kase)": (95, 1.5, 7.0, 7.0, 3.0, 90),
    "[Salata] Cacık (1 kase - 200g)": (95, 5.2, 7.5, 4.8, 6.5, 210),
    "[Salata] Ev Yapımı Yoğurt (1 kase - 150g)": (92, 5.3, 7.0, 4.8, 7.0, 70),
    "[Salata] Humus (3 yemek kaşığı - 90g)": (160, 6.5, 14.0, 9.0, 0.8, 290),

    # --- TÜRK TATLILARI ---
    "[Türk Tatlı] Fıstıklı Baklava (2 dilim - 90g)": (390, 6.5, 46.0, 20.0, 28.0, 140),
    "[Türk Tatlı] Künefe (1 porsiyon - 160g)": (520, 11.0, 62.0, 25.5, 36.0, 290),
    "[Türk Tatlı] Fırın Sütlaç (1 kase - 200g)": (285, 6.8, 48.0, 7.2, 29.0, 95),
    "[Türk Tatlı] Kazandibi / Tavukgöğsü (1 porsiyon)": (260, 6.2, 44.0, 6.5, 27.0, 110),
    "[Türk Tatlı] Güllaç (1 dilim - 150g)": (245, 5.8, 41.0, 6.2, 25.0, 65),
    "[Türk Tatlı] Trileçe (1 dilim - 140g)": (330, 6.5, 47.0, 12.5, 31.0, 130),
    "[Türk Tatlı] Aşure (1 kase - 220g)": (320, 6.5, 62.0, 5.0, 32.0, 45),
    "[Türk Tatlı] İrmik Helvası (1 porsiyon - 120g)": (370, 5.2, 52.0, 15.5, 28.0, 85),
    "[Türk Tatlı] Lokma / Tulumba Tatlısı (3 adet)": (290, 3.2, 45.0, 11.0, 26.0, 120),

    # --- DÜNYA MUTFAĞI: İTALYAN ---
    "[İtalyan] Margherita Pizza (2 dilim - 220g)": (540, 22.0, 64.0, 21.0, 6.0, 980),
    "[İtalyan] Karışık / Pepperoni Pizza (2 dilim - 240g)": (640, 27.0, 65.0, 29.0, 6.5, 1240),
    "[İtalyan] Spaghetti Bolognese (1 tabak - 320g)": (490, 24.0, 58.0, 17.5, 7.0, 720),
    "[İtalyan] Fettuccine Alfredo (Kremalı Tavuklu - 320g)": (620, 29.0, 56.0, 31.0, 4.5, 840),
    "[İtalyan] Penne Arrabbiata (1 tabak - 300g)": (390, 12.0, 64.0, 9.5, 6.5, 610),
    "[İtalyan] Kıymalı Lazanya (1 dilim - 260g)": (460, 24.0, 36.0, 24.0, 6.0, 790),
    "[İtalyan] Mantarlı Risotto (1 porsiyon - 280g)": (420, 11.0, 58.0, 15.5, 2.5, 680),
    "[İtalyan] Tiramisu (1 dilim - 130g)": (360, 6.0, 38.0, 20.5, 24.0, 95),

    # --- DÜNYA MUTFAĞI: UZAK DOĞU & ASYA ---
    "[Asya] Sushi - California Roll (6 parça - 180g)": (265, 9.5, 38.0, 8.0, 5.5, 580),
    "[Asya] Sushi - Somon Nigiri / Maki (6 parça)": (290, 16.0, 40.0, 6.5, 4.5, 520),
    "[Asya] Sebzeli / Tavuklu Noodle (1 porsiyon - 300g)": (430, 19.0, 56.0, 14.0, 6.5, 940),
    "[Asya] Ramen Çorbası (Etli/Tavuklu - 1 büyük kase)": (480, 24.0, 54.0, 18.0, 4.0, 1350),
    "[Asya] Tatlı Ekşi Soslu Tavuk (1 porsiyon - 250g)": (410, 24.0, 44.0, 15.0, 22.0, 780),
    "[Asya] Buharda Basmati / Yasemin Pilavı (1 kase)": (205, 4.2, 45.0, 0.5, 0.1, 10),
    "[Asya] Pad Thai (Karidesli / Tavuklu - 300g)": (470, 22.0, 58.0, 16.5, 11.0, 890),
    "[Asya] Kimchi / Edamame (1 kase - 120g)": (110, 9.5, 9.0, 4.0, 2.0, 380),

    # --- DÜNYA MUTFAĞI: AMERİKAN & FAST FOOD ---
    "[Amerikan] Klasik Cheeseburger (1 adet - 220g)": (530, 28.0, 42.0, 27.5, 7.5, 960),
    "[Amerikan] Tavuk Burger (1 adet - 200g)": (450, 23.0, 44.0, 20.0, 6.0, 840),
    "[Amerikan] Patates Kızartması (Orta Boy - 115g)": (340, 4.0, 43.0, 16.5, 0.4, 290),
    "[Amerikan] Çıtır Tavuk Nugget (6 adet - 110g)": (290, 16.0, 18.0, 17.0, 0.5, 580),
    "[Amerikan] Hot Dog / Sosisli Sandviç (1 adet)": (360, 14.0, 34.0, 18.5, 5.0, 790),
    "[Amerikan] Pankek & Akçaağaç Şurubu (3 adet)": (380, 8.5, 62.0, 10.5, 24.0, 420),
    "[Amerikan] Cheesecake (1 dilim - 130g)": (410, 7.0, 36.0, 26.5, 25.0, 230),
    "[Amerikan] Çikolatalı Brownie (1 dilim - 80g)": (340, 4.5, 42.0, 17.5, 28.0, 150),
    "[Amerikan] Donut (Çikolatalı / Glazürlü - 1 adet)": (270, 3.5, 33.0, 14.0, 16.0, 240),

    # --- DÜNYA MUTFAĞI: MEKSİKA, FRANSIZ, HİNT & ORTA DOĞU ---
    "[Meksika] Tavuklu Fajita (Tortilla ile - 1 porsiyon)": (470, 34.0, 42.0, 18.0, 4.5, 760),
    "[Meksika] Etli Burrito (1 adet - 280g)": (560, 27.0, 62.0, 22.0, 4.0, 940),
    "[Meksika] Taco (Kıymalı / Tavuklu - 2 adet)": (380, 21.0, 34.0, 17.5, 2.5, 640),
    "[Meksika] Guacamole Avokado Sos (3 yemek kaşığı)": (110, 1.5, 6.0, 9.5, 0.6, 180),
    "[Fransız] Tereyağlı Kruvasan (1 adet - 65g)": (270, 5.2, 30.0, 14.5, 6.0, 260),
    "[Fransız] Krep / Crepe (Sade - 1 adet)": (140, 4.5, 18.0, 5.2, 3.0, 150),
    "[Fransız] Ratatouille Sebze Yemeği (1 porsiyon)": (165, 3.5, 18.0, 9.0, 8.5, 290),
    "[Hint] Köri Soslu Tavuk / Chicken Tikka Masala": (440, 31.0, 16.0, 28.0, 6.0, 740),
    "[Hint] Mercimekli Dal & Naan Ekmeği (1 porsiyon)": (430, 16.0, 64.0, 11.5, 4.0, 620),
    "[Orta Doğu] Falafel (4 adet - 120g)": (310, 12.0, 32.0, 15.0, 1.5, 480),
    "[Orta Doğu] Şavurma / Shawarma (1 dürüm)": (490, 29.0, 46.0, 20.5, 3.0, 850),
    "[Akdeniz] Izgara Somon Fileto (180g)": (370, 36.0, 0.0, 24.0, 0.0, 110),
    "[Akdeniz] Izgara Levrek / Çipura (1 orta boy - 220g)": (285, 42.0, 0.0, 12.5, 0.0, 165),
    "[Akdeniz] Ton Balıklı Salata (1 kase)": (260, 26.0, 9.0, 13.0, 3.5, 420),
    "[Akdeniz] Sezar Salata (Izgara Tavuklu - 1 kase)": (360, 28.0, 14.0, 21.0, 3.0, 640),

    # --- MEYVELER, KURUYEMİŞLER & SAĞLIKLI ATIŞTIRMALIKLAR ---
    "[Meyve] Muz (1 orta boy - 120g)": (105, 1.3, 27.0, 0.4, 14.0, 1),
    "[Meyve] Elma (1 orta boy - 150g)": (78, 0.4, 21.0, 0.2, 15.5, 1),
    "[Meyve] Portakal / Mandalina (1 büyük boy)": (65, 1.2, 16.0, 0.2, 12.0, 0),
    "[Meyve] Çilek (1 kase - 150g)": (48, 1.0, 11.5, 0.4, 7.2, 1),
    "[Meyve] Karpuz / Kavun (1 dilim - 200g)": (62, 1.2, 15.5, 0.3, 12.5, 2),
    "[Meyve] Hurma (3 adet - 25g)": (70, 0.6, 18.5, 0.1, 16.0, 1),
    "[Kuruyemiş] Çiğ Badem (1 avuç - 25g)": (145, 5.3, 5.4, 12.5, 1.1, 0),
    "[Kuruyemiş] Ceviz İçi (4 tam adet - 25g)": (164, 3.8, 3.4, 16.3, 0.7, 1),
    "[Kuruyemiş] Çiğ Fındık / Kaju (1 avuç - 25g)": (152, 4.0, 5.5, 13.8, 1.2, 2),
    "[Kuruyemiş] Fıstık Ezmesi (Şekersiz - 1 yemek kaşığı)": (95, 4.0, 3.2, 8.0, 1.2, 5),
    "[Atıştırmalık] Bitter Çikolata (%70+ Kakao - 20g)": (115, 1.6, 9.0, 8.2, 5.5, 4),

    # --- İÇECEKLER ---
    "[İçecek] Ayran (1 su bardağı - 200ml)": (75, 4.0, 6.0, 3.8, 6.0, 280),
    "[İçecek] Sade Kefir (1 su bardağı - 200ml)": (110, 6.5, 9.0, 5.2, 8.0, 95),
    "[İçecek] Süt (Yarım Yağlı - 200ml)": (95, 6.6, 9.6, 3.2, 9.6, 88),
    "[İçecek] Sade Türk Kahvesi / Filtre Kahve (Şekersiz)": (5, 0.3, 0.5, 0.0, 0.0, 2),
    "[İçecek] Sütlü Latte / Flat White (Şekersiz - 240ml)": (120, 6.5, 9.5, 6.0, 9.0, 85),
    "[İçecek] Şekersiz Çay / Bitki Çayı (1 fincan)": (2, 0.0, 0.4, 0.0, 0.0, 1),
    "[İçecek] Taze Sıkılmış Portakal Suyu (200ml)": (90, 1.4, 21.0, 0.4, 17.0, 2),
    "[İçecek] Şalgam Suyu (1 su bardağı - 200ml)": (12, 0.5, 2.2, 0.1, 0.5, 980),
    "[İçecek] Kola / Gazlı Şekerli İçecek (1 kutu - 330ml)": (139, 0.0, 35.0, 0.0, 35.0, 15),
    "[İçecek] Şekersiz / Zero Gazlı İçecek (330ml)": (1, 0.0, 0.0, 0.0, 0.0, 35),
    "[İçecek] Soğuk Çay / Ice Tea (1 kutu - 330ml)": (98, 0.0, 24.0, 0.0, 23.5, 20),
    "[İçecek] Sade Maden Suyu (1 şişe - 200ml)": (0, 0.0, 0.0, 0.0, 0.0, 25),
}


# ==========================================
# 3. BARKOD SORGULAMA (API + GÖRÜNTÜDEN OKUMA)
# ==========================================
def gorselden_barkod_coz(dosya_yolu: str):
    try:
        pil_mod = importlib.import_module("PIL.Image")
        pyzbar_mod = importlib.import_module("pyzbar.pyzbar")
        img = pil_mod.open(dosya_yolu)
        sonuclar = pyzbar_mod.decode(img)
        if sonuclar:
            return sonuclar[0].data.decode("utf-8")
    except Exception:
        pass

    try:
        cv2_mod = importlib.import_module("cv2")
        img = cv2_mod.imread(dosya_yolu)
        detector = cv2_mod.barcode.BarcodeDetector()
        ok, decoded_info, _, _ = detector.detectAndDecode(img)
        if ok and decoded_info:
            for kod in decoded_info:
                if kod:
                    return kod
    except Exception:
        pass

    return None


def barkod_sorgula_api(barkod: str):
    url = f"https://world.openfoodfacts.org/api/v0/product/{barkod.strip()}.json"
    req = urllib.request.Request(url, headers={"User-Agent": "FiTrack-HealthApp/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
            if data.get("status") == 1:
                p = data["product"]
                n = p.get("nutriments", {})
                tuz_100g = float(n.get("salt_100g", 0))
                sodyum_100g_mg = round(float(n.get("sodium_100g", tuz_100g / 2.5)) * 1000, 1)
                return {
                    "bulundu": True,
                    "ad": p.get("product_name_tr") or p.get("product_name") or "Bilinmeyen Ürün",
                    "marka": p.get("brands", "Marka Belirtilmemiş"),
                    "kalori": round(float(n.get("energy-kcal_100g", 0)), 1),
                    "seker": round(float(n.get("sugars_100g", 0)), 1),
                    "karb": round(float(n.get("carbohydrates_100g", 0)), 1),
                    "yag": round(float(n.get("fat_100g", 0)), 1),
                    "doymus_yag": round(float(n.get("saturated-fat_100g", 0)), 1),
                    "protein": round(float(n.get("proteins_100g", 0)), 1),
                    "tuz": round(tuz_100g, 2),
                    "sodyum_mg": sodyum_100g_mg,
                }
            return {"bulundu": False, "hata": "Ürün veritabanında bulunamadı. Barkod numarasını kontrol edin."}
    except Exception as ex:
        return {"bulundu": False, "hata": f"İnternet bağlantı hatası: {ex}"}


# ==========================================
# 4. PDF RAPOR OLUŞTURMA (DSÖ ANALİZLİ)
# ==========================================
def turkce_temizle(metin: str) -> str:
    donusum = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return str(metin).translate(donusum)


def pdf_rapor_olustur(tarih_str: str):
    hedef = who_hedefleri_hesapla()
    vki_b = hedef["vki_bilgi"]
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "SELECT ogun_tipi, besin_adi, kalori, protein, karbonhidrat, yag, seker, sodyum_mg FROM ogunler WHERE tarih = ?",
        (tarih_str,),
    )
    ogun_kayitlari = cur.fetchall()

    cur.execute(
        "SELECT su_ml, egzersiz_dk, yakilan_kalori, egzersiz_notu FROM gunluk_aktivite WHERE tarih = ?",
        (tarih_str,),
    )
    akt = cur.fetchone() or (0, 0, 0, "")
    conn.close()

    top_kal = round(sum(x[2] for x in ogun_kayitlari), 1)
    top_prot = round(sum(x[3] for x in ogun_kayitlari), 1)
    top_karb = round(sum(x[4] for x in ogun_kayitlari), 1)
    top_yag = round(sum(x[5] for x in ogun_kayitlari), 1)
    top_seker = round(sum(x[6] for x in ogun_kayitlari), 1)
    top_sodyum = round(sum(x[7] for x in ogun_kayitlari), 1)
    skor = gunluk_dso_skoru_hesapla(top_kal, top_prot, top_seker, top_sodyum, akt[0], hedef)

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 15)
    pdf.cell(0, 10, turkce_temizle(f"FiTrack - DSO (WHO) Saglik ve Beslenme Analiz Raporu ({tarih_str})"), ln=True, align="C")
    pdf.ln(3)

    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 8, turkce_temizle(f"1. Gunluk DSO Uyum Puani: {skor['puan']} / 100 ({skor['durum']})"), ln=True)
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 7, turkce_temizle(f"Danisan: {hedef['ad']} | Yas: {hedef['yas']} | Cinsiyet: {hedef['cinsiyet']} | Boy: {hedef['boy_cm']} cm | Kilo: {hedef['kilo_kg']} kg"), ln=True)
    pdf.cell(0, 7, turkce_temizle(f"VKI (BMI): {vki_b['vki']} kg/m2 -> DSO Sinifi: {vki_b['kategori']} (Ideal: {vki_b['ideal_aralik']})"), ln=True)
    pdf.multi_cell(0, 6, turkce_temizle(f"DSO Klinik Yorumu: {vki_b['yorum']}"))
    pdf.ln(3)

    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 8, turkce_temizle("2. Kisiye Ozel DSO Gunluk Hedefler ve Gerceklesen Degerler"), ln=True)
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 7, turkce_temizle(f"Enerji: {top_kal} / {hedef['kalori']} kcal | Yakilan Egzersiz: {akt[2]} kcal ({akt[1]} dk)"), ln=True)
    pdf.cell(0, 7, turkce_temizle(f"Protein: {top_prot}g / {hedef['protein']}g | Karbonhidrat: {top_karb}g / {hedef['karbonhidrat']}g | Yag: {top_yag}g / {hedef['yag']}g"), ln=True)
    pdf.cell(0, 7, turkce_temizle(f"Serbest Seker: {top_seker}g (DSO Ust Sinir: {hedef['seker_sinir']}g) | Sodyum: {top_sodyum}mg (DSO Ust Sinir: 2000mg)"), ln=True)
    pdf.cell(0, 7, turkce_temizle(f"Su Tuketimi: {akt[0]} ml / {hedef['su_ml']} ml"), ln=True)
    pdf.ln(4)

    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 8, turkce_temizle("3. Secili Tarihteki Ogun Kayitlari"), ln=True)
    pdf.set_font("Arial", "", 9)
    if not ogun_kayitlari:
        pdf.cell(0, 7, turkce_temizle("Bu tarih icin kayitli ogun bulunmamaktadir."), ln=True)
    else:
        for ogun, besin, kal, prot, karb, yag, sek, sod in ogun_kayitlari:
            satir = f"[{ogun}] {besin} -> {kal} kcal | P:{prot}g K:{karb}g Y:{yag}g Seker:{sek}g Sodyum:{sod}mg"
            pdf.cell(0, 6, turkce_temizle(satir), ln=True)

    dosya_adi = f"FiTrack_DSO_Rapor_{tarih_str}.pdf"
    pdf.output(dosya_adi)
    return os.path.abspath(dosya_adi)


# ==========================================
# 5. GÖRSEL YARDIMCI BİLEŞENLER
# ==========================================
def sekme_gorsel_banner(baslik: str, alt_baslik: str, sol_ikon, sag_buyuk_ikon, renk1: str, renk2: str):
    return ft.Container(
        padding=ic_bosluk_simetrik(20, 14),
        border_radius=14,
        gradient=ft.LinearGradient(
            begin=ALIGN_CENTER_LEFT,
            end=ALIGN_CENTER_RIGHT,
            colors=[renk1, renk2],
        ),
        shadow=ft.BoxShadow(blur_radius=8, color="#1A000000", offset=ft.Offset(0, 3)),
        content=ft.Row([
            ft.Row([
                ft.Container(
                    padding=10,
                    border_radius=12,
                    bgcolor="#33FFFFFF",
                    content=ft.Icon(sol_ikon, color=RENK_BEYAZ, size=28),
                ),
                ft.Column([
                    ft.Text(baslik, size=18, weight=FONT_BOLD, color=RENK_BEYAZ),
                    ft.Text(alt_baslik, size=12, color="#F1F8E9"),
                ], spacing=2),
            ], expand=True),
            ft.Icon(sag_buyuk_ikon, color="#4DFFFFFF", size=48),
        ], alignment=MAIN_SPACE_BETWEEN),
    )


def makro_karti_olustur(baslik: str, mevcut: float, hedef: float, birim: str, alt_not: str, ikon, ana_renk: str, acik_renk: str):
    oran = min(mevcut / max(hedef, 1), 1.0)
    return ft.Container(
        width=215,
        padding=14,
        border_radius=14,
        bgcolor=RENK_BEYAZ,
        border=kenarlik_yap(1.5, acik_renk),
        shadow=ft.BoxShadow(blur_radius=8, color="#12000000", offset=ft.Offset(0, 3)),
        content=ft.Column([
            ft.Row([
                ft.Container(
                    padding=7,
                    border_radius=10,
                    bgcolor=acik_renk,
                    content=ft.Icon(ikon, color=ana_renk, size=20),
                ),
                ft.Text(baslik, weight=FONT_BOLD, size=14, color="#263238"),
            ]),
            ft.Text(f"{mevcut}{birim} / {hedef}{birim}", size=17, weight=FONT_BOLD, color=ana_renk),
            ft.ProgressBar(value=oran, color=ana_renk, bgcolor=acik_renk, height=8, border_radius=5),
            ft.Text(alt_not, size=11, color="#607D8B"),
        ], spacing=6),
    )


def besin_rozet_kutusu(metin: str, bg_renk: str):
    return ft.Container(
        padding=ic_bosluk_simetrik(12, 7),
        border_radius=16,
        bgcolor=bg_renk,
        content=ft.Text(metin, size=13, weight=FONT_W600, color="#1E293B"),
    )


def ogun_rozet_rengi(ogun_tipi: str):
    harita = {
        "Kahvaltı": ("#FFF3E0", "#EF6C00"),
        "Öğle Yemeği": ("#E8F5E9", "#2E7D32"),
        "Akşam Yemeği": ("#EDE7F6", "#5E35B1"),
        "Ara Öğün": ("#E1F5FE", "#0277BD"),
    }
    return harita.get(ogun_tipi, ("#ECEFF1", "#455A64"))


# ==========================================
# 6. ANA FLET UYGULAMASI
# ==========================================
def main(page: ft.Page):
    try:
        veritabani_hazirla()

        page.title = "FiTrack - DSÖ (WHO) Referanslı Akıllı Sağlık & Beslenme Sistemi"
        page.theme_mode = THEME_LIGHT
        page.bgcolor = RENK_ARKA_PLAN
        page.theme = ft.Theme(color_scheme_seed=RENK_ANA, use_material3=True)
        try:
            page.window.width = 1240
            page.window.height = 850
        except Exception:
            pass
        page.padding = 14

        secili_tarih = datetime.date.today()

        def tarih_str_al() -> str:
            return secili_tarih.strftime("%Y-%m-%d")

        def bilesen_ac(kontrol):
            try:
                if hasattr(page, "show_dialog"):
                    page.show_dialog(kontrol)
                    return
            except Exception:
                pass
            try:
                if hasattr(page, "open"):
                    res = page.open(kontrol)
                    if inspect.iscoroutine(res) and hasattr(page, "run_task"):
                        async def _calistir():
                            await res
                        page.run_task(_calistir)
                    return
            except Exception:
                pass
            kontrol.open = True
            page.update()

        def bilesen_kapat(kontrol):
            try:
                if hasattr(page, "pop_dialog"):
                    page.pop_dialog()
                    return
            except Exception:
                pass
            try:
                if hasattr(page, "close"):
                    res = page.close(kontrol)
                    if inspect.iscoroutine(res) and hasattr(page, "run_task"):
                        async def _calistir():
                            await res
                        page.run_task(_calistir)
                    return
            except Exception:
                pass
            kontrol.open = False
            page.update()

        def bildirim_goster(mesaj: str, renk=RENK_ANA):
            sb = ft.SnackBar(ft.Text(mesaj, color=RENK_BEYAZ, weight=FONT_W600), bgcolor=renk)
            page.snack_bar = sb
            bilesen_ac(sb)

        tarih_gosterge = ft.Text(
            value=f"{secili_tarih.strftime('%d.%m.%Y')} • Bugün",
            size=15,
            weight=FONT_BOLD,
            color=RENK_BEYAZ,
        )

        def tarih_guncelle_yeni(yeni_tarih: datetime.date):
            nonlocal secili_tarih
            secili_tarih = yeni_tarih
            etiket = " • Bugün" if secili_tarih == datetime.date.today() else " • Seçili Tarih"
            tarih_gosterge.value = f"{secili_tarih.strftime('%d.%m.%Y')}{etiket}"
            tum_ekrani_yenile()

        def bugune_don(e):
            tarih_guncelle_yeni(datetime.date.today())

        # SÜRÜM BAĞIMSIZ TARİH SEÇİCİ
        manuel_tarih_tf = ft.TextField(
            label="Tarih (YYYY-AA-GG)",
            value=tarih_str_al(),
            width=220,
            bgcolor=RENK_BEYAZ,
        )

        def manuel_tarih_uygula(e):
            try:
                parcalar = [int(x) for x in manuel_tarih_tf.value.strip().split("-")]
                yeni_t = datetime.date(parcalar[0], parcalar[1], parcalar[2])
                bilesen_kapat(tarih_sec_dialog)
                tarih_guncelle_yeni(yeni_t)
            except Exception:
                bildirim_goster("Lütfen tarihi YYYY-AA-GG formatında girin (Örn: 2026-12-22).", RENK_SEKER)

        tarih_sec_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Tarih Seçin"),
            content=ft.Column([
                ft.Row([
                    cerceveli_buton_yap("Dün", on_click=lambda _: (bilesen_kapat(tarih_sec_dialog), tarih_guncelle_yeni(datetime.date.today() - datetime.timedelta(days=1)))),
                    cerceveli_buton_yap("Bugün", on_click=lambda _: (bilesen_kapat(tarih_sec_dialog), tarih_guncelle_yeni(datetime.date.today()))),
                ]),
                manuel_tarih_tf,
            ], tight=True, spacing=10),
            actions=[
                metin_buton_yap("İptal", on_click=lambda _: bilesen_kapat(tarih_sec_dialog)),
                buton_yap("Uygula", bgcolor=RENK_ANA, color=RENK_BEYAZ, on_click=manuel_tarih_uygula),
            ],
        )

        date_picker = None
        try:
            if hasattr(ft, "DatePicker"):
                def _dp_degisti(e):
                    if date_picker and date_picker.value:
                        val = date_picker.value.date() if hasattr(date_picker.value, "date") else date_picker.value
                        tarih_guncelle_yeni(val)

                date_picker = ft.DatePicker(
                    on_change=_dp_degisti,
                    first_date=datetime.datetime(2023, 1, 1),
                    last_date=datetime.datetime(2030, 12, 31),
                )
                page.overlay.append(date_picker)
        except Exception:
            date_picker = None

        def tarih_sec_ac(e):
            if date_picker is not None:
                try:
                    bilesen_ac(date_picker)
                    return
                except Exception:
                    pass
            manuel_tarih_tf.value = tarih_str_al()
            bilesen_ac(tarih_sec_dialog)

        def ogun_veritabanina_ekle(tarih: str, ogun_tipi: str, besin_adi: str, kalori: float, protein: float, karb: float, yag: float, seker: float = 0.0, sodyum_mg: float = 0.0, yenile=True):
            conn = sqlite3.connect(DB_NAME)
            conn.execute(
                """INSERT INTO ogunler (tarih, ogun_tipi, besin_adi, kalori, protein, karbonhidrat, yag, seker, sodyum_mg)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (tarih, ogun_tipi, besin_adi, kalori, protein, karb, yag, seker, sodyum_mg),
            )
            conn.commit()
            conn.close()
            if yenile:
                tum_ekrani_yenile()

        # ==========================================
        # SEKME 1: GÜNLÜK ÖZET, DSÖ SKORU & ÖĞÜN DAĞILIMI
        # ==========================================
        ozet_kart_alani = ft.Column(spacing=14)

        def ozet_sekmesini_guncelle():
            ozet_kart_alani.controls.clear()
            hedef = who_hedefleri_hesapla()
            vki_b = hedef["vki_bilgi"]
            t_str = tarih_str_al()

            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("SELECT ogun_tipi, kalori, protein, karbonhidrat, yag, seker, sodyum_mg FROM ogunler WHERE tarih = ?", (t_str,))
            satirlar = cur.fetchall()
            cur.execute("SELECT su_ml, egzersiz_dk, yakilan_kalori FROM gunluk_aktivite WHERE tarih = ?", (t_str,))
            akt = cur.fetchone() or (0, 0, 0)
            conn.close()

            top_kal = round(sum(r[1] for r in satirlar), 1)
            top_prot = round(sum(r[2] for r in satirlar), 1)
            top_karb = round(sum(r[3] for r in satirlar), 1)
            top_yag = round(sum(r[4] for r in satirlar), 1)
            top_seker = round(sum(r[5] for r in satirlar), 1)
            top_sodyum = round(sum(r[6] for r in satirlar), 1)
            net_kalori = round(top_kal - akt[2], 1)

            skor_bilgi = gunluk_dso_skoru_hesapla(top_kal, top_prot, top_seker, top_sodyum, akt[0], hedef)

            ogun_kalorileri = {
                "Kahvaltı": round(sum(r[1] for r in satirlar if r[0] == "Kahvaltı"), 1),
                "Öğle Yemeği": round(sum(r[1] for r in satirlar if r[0] == "Öğle Yemeği"), 1),
                "Akşam Yemeği": round(sum(r[1] for r in satirlar if r[0] == "Akşam Yemeği"), 1),
                "Ara Öğün": round(sum(r[1] for r in satirlar if r[0] == "Ara Öğün"), 1),
            }
            ogun_renkleri = {
                "Kahvaltı": "#EF6C00",
                "Öğle Yemeği": "#2E7D32",
                "Akşam Yemeği": "#5E35B1",
                "Ara Öğün": "#0288D1",
            }

            pasta_grafik = ft.Container(
                width=140,
                height=140,
                border_radius=70,
                bgcolor="#ECEFF1",
                border=kenarlik_yap(4, RENK_ANA),
                alignment=ALIGN_CENTER,
                content=ft.Text(
                    f"Toplam\n{top_kal} kcal" if top_kal > 0 else "Henüz\nÖğün Yok",
                    text_align=ALIGN_TEXT_CENTER,
                    color="#263238",
                    weight=FONT_BOLD,
                    size=14,
                ),
            )

            ogun_dagilim_satirlari = []
            for ad, val in ogun_kalorileri.items():
                yuzde = round((val / top_kal) * 100, 1) if top_kal > 0 else 0
                ogun_dagilim_satirlari.append(
                    ft.Column([
                        ft.Row([
                            ft.Row([
                                ft.Container(width=12, height=12, border_radius=6, bgcolor=ogun_renkleri[ad]),
                                ft.Text(ad, weight=FONT_BOLD, size=13, color="#263238"),
                            ]),
                            ft.Text(f"{val} kcal (%{yuzde})", size=13, weight=FONT_W600, color=ogun_renkleri[ad]),
                        ], alignment=MAIN_SPACE_BETWEEN),
                        ft.ProgressBar(value=yuzde / 100.0, color=ogun_renkleri[ad], bgcolor="#ECEFF1", height=7, border_radius=4),
                    ], spacing=3)
                )

            kal_oran = min(top_kal / max(hedef["kalori"], 1), 1.0)
            su_oran = min(akt[0] / max(hedef["su_ml"], 1), 1.0)

            analiz_maddeleri = []
            if top_kal == 0:
                analiz_maddeleri.append(("ℹ️ Henüz besin kaydı girilmedi.", "#455A64"))
            elif top_kal < hedef["bmr"]:
                analiz_maddeleri.append((f"⚠️ Bazal Metabolizma Altı Alım ({top_kal} < {hedef['bmr']} kcal): Kas kaybını önlemek için günlük enerjinizi en az BMR seviyesinde tutun.", "#E65100"))
            elif top_kal > hedef["kalori"]:
                analiz_maddeleri.append((f"⚠️ DSÖ Kişisel Kalori Hedefi Aşıldı (+{round(top_kal - hedef['kalori'], 1)} kcal): Egzersiz sürenizi artırarak dengeleyebilirsiniz.", "#C62828"))
            else:
                analiz_maddeleri.append((f"✅ Enerji Dengesi Uygun: Kişisel DSÖ hedefinizin ({hedef['kalori']} kcal) içindesiniz.", "#004D40"))

            if top_prot < hedef["protein"] * 0.8 and top_kal > 0:
                analiz_maddeleri.append((f"⚠️ Protein Yetersiz ({top_prot}g / {hedef['protein']}g): DSÖ'nün kilonuza göre önerdiği minimum protein miktarının altındasınız.", "#5E35B1"))
            elif top_prot >= hedef["protein"]:
                analiz_maddeleri.append((f"✅ Protein Hedefi Tamamlandı ({top_prot}g / {hedef['protein']}g).", "#004D40"))

            if top_seker > hedef["seker_sinir"]:
                analiz_maddeleri.append((f"🚨 DSÖ Serbest Şeker Sınırı Aşıldı! ({top_seker}g / Maks {hedef['seker_sinir']}g - Günlük enerjinin <%10'u kuralı)", "#C62828"))
            else:
                analiz_maddeleri.append((f"✅ Serbest Şeker Güvenli Sınırda ({top_seker}g / Maks {hedef['seker_sinir']}g).", "#004D40"))

            if top_sodyum > hedef["sodyum_sinir"]:
                analiz_maddeleri.append((f"🚨 DSÖ Sodyum Sınırı Aşıldı! ({top_sodyum} mg / Maks 2000 mg - Hipertansiyon riskine karşı tuzu azaltın)", "#C62828"))
            else:
                analiz_maddeleri.append((f"✅ Sodyum Tüketimi DSÖ Sınırında ({top_sodyum} mg / Maks 2000 mg).", "#004D40"))

            if akt[0] < hedef["su_ml"] * 0.6:
                analiz_maddeleri.append((f"💧 Su Tüketimi Düşük ({akt[0]} / {hedef['su_ml']} ml): Gün sonuna kadar hidrasyon hedefinizi tamamlayın.", "#0277BD"))

            ozet_kart_alani.controls.extend([
                sekme_gorsel_banner(
                    f"DSÖ (WHO) Kişiselleştirilmiş Sağlık Analizi ({t_str})",
                    f"Danışan: {hedef['ad']} • VKİ: {vki_b['vki']} kg/m² ({vki_b['kategori']})",
                    IKON_SETI.MONITOR_HEART_ROUNDED,
                    IKON_SETI.ANALYTICS_ROUNDED,
                    "#00796B",
                    "#26A69A",
                ),

                ft.Row([
                    ft.Container(
                        width=350,
                        padding=15,
                        border_radius=14,
                        bgcolor=skor_bilgi["arka"],
                        border=kenarlik_yap(1.5, skor_bilgi["renk"]),
                        content=ft.Row([
                            ft.Container(
                                width=76,
                                height=76,
                                border_radius=38,
                                bgcolor=skor_bilgi["renk"],
                                alignment=ALIGN_CENTER,
                                content=ft.Column([
                                    ft.Text(f"{skor_bilgi['puan']}", size=24, weight=FONT_BOLD, color=RENK_BEYAZ),
                                    ft.Text("/ 100", size=11, color=RENK_BEYAZ),
                                ], horizontal_alignment=CROSS_CENTER, alignment=MAIN_CENTER, spacing=0),
                            ),
                            ft.Column([
                                ft.Text("Günlük DSÖ Uyum Puanı", size=12, weight=FONT_BOLD, color="#455A64"),
                                ft.Text(skor_bilgi["durum"], size=16, weight=FONT_BOLD, color=skor_bilgi["renk"]),
                                ft.Text(skor_bilgi["aciklama"], size=11, color="#263238"),
                            ], expand=True, spacing=3),
                        ], spacing=12),
                    ),

                    ft.Container(
                        width=540,
                        padding=15,
                        border_radius=14,
                        bgcolor=vki_b["arka_renk"],
                        border=kenarlik_yap(1.5, vki_b["renk"]),
                        content=ft.Row([
                            ft.Container(
                                padding=12,
                                border_radius=12,
                                bgcolor=vki_b["renk"],
                                content=ft.Column([
                                    ft.Text("VKİ (BMI)", size=11, color=RENK_BEYAZ),
                                    ft.Text(f"{vki_b['vki']}", size=22, weight=FONT_BOLD, color=RENK_BEYAZ),
                                ], horizontal_alignment=CROSS_CENTER, spacing=0),
                            ),
                            ft.Column([
                                ft.Text(f"DSÖ Sınıflandırması: {vki_b['kategori']}", size=15, weight=FONT_BOLD, color=vki_b["renk"]),
                                ft.Text(vki_b["yorum"], size=12, color="#263238"),
                            ], expand=True, spacing=4),
                        ], spacing=12),
                    ),
                ], wrap=True, spacing=12),

                ft.Row([
                    ft.Column([
                        ft.Container(
                            width=430,
                            padding=15,
                            border_radius=15,
                            bgcolor=RENK_BEYAZ,
                            shadow=ft.BoxShadow(blur_radius=10, color="#14000000", offset=ft.Offset(0, 4)),
                            content=ft.Column([
                                ft.Row([
                                    ft.Icon(IKON_SETI.LOCAL_FIRE_DEPARTMENT, color="#FF6D00", size=24),
                                    ft.Text("Kişisel DSÖ Enerji Hedefi", size=15, weight=FONT_BOLD, color="#1E293B"),
                                ]),
                                ft.Text(f"{top_kal} / {hedef['kalori']} kcal", size=21, weight=FONT_BOLD, color=RENK_ANA_KOYU),
                                ft.ProgressBar(value=kal_oran, color="#FF6D00", bgcolor="#FFE0B2", height=10, border_radius=6),
                                ft.Text(f"BMR: {hedef['bmr']} kcal • Yakılan: {akt[2]} kcal • Net: {net_kalori} kcal", size=12, color="#546E7A", weight=FONT_W600),
                            ], spacing=5),
                        ),
                        ft.Container(
                            width=430,
                            padding=15,
                            border_radius=15,
                            bgcolor=RENK_BEYAZ,
                            shadow=ft.BoxShadow(blur_radius=10, color="#14000000", offset=ft.Offset(0, 4)),
                            content=ft.Column([
                                ft.Row([
                                    ft.Icon(IKON_SETI.WATER_DROP, color=RENK_SU, size=24),
                                    ft.Text("Kişisel Hidrasyon Hedefi", size=15, weight=FONT_BOLD, color="#1E293B"),
                                ]),
                                ft.Text(f"{akt[0]} / {hedef['su_ml']} ml", size=21, weight=FONT_BOLD, color="#0277BD"),
                                ft.ProgressBar(value=su_oran, color=RENK_SU, bgcolor="#B3E5FC", height=10, border_radius=6),
                                ft.Text(f"Kilo Bazlı (35 ml/kg) • Kalan: {max(0, hedef['su_ml'] - akt[0])} ml", size=12, color="#546E7A", weight=FONT_W600),
                            ], spacing=5),
                        ),
                    ], spacing=12),

                    ft.Container(
                        width=460,
                        padding=16,
                        border_radius=15,
                        bgcolor=RENK_BEYAZ,
                        shadow=ft.BoxShadow(blur_radius=10, color="#14000000", offset=ft.Offset(0, 4)),
                        content=ft.Column([
                            ft.Row([
                                ft.Icon(IKON_SETI.PIE_CHART_ROUNDED, color=RENK_PROTEIN, size=24),
                                ft.Text("Öğün Bazlı Kalori Dağılımı", size=16, weight=FONT_BOLD, color="#1E293B"),
                            ]),
                            ft.Row([
                                pasta_grafik,
                                ft.Column(ogun_dagilim_satirlari, expand=True, spacing=8),
                            ], spacing=16),
                        ], spacing=10),
                    ),
                ], wrap=True, spacing=14, vertical_alignment=CROSS_START),

                ft.Row([
                    makro_karti_olustur("Protein", top_prot, hedef["protein"], "g", "DSÖ: ≥0.83g/kg (%15)", IKON_SETI.FITNESS_CENTER, RENK_PROTEIN, "#EDE7F6"),
                    makro_karti_olustur("Karbonhidrat", top_karb, hedef["karbonhidrat"], "g", "DSÖ: Enerjinin %55'i", IKON_SETI.GRAIN, RENK_KARB, "#FFF3E0"),
                    makro_karti_olustur("Toplam Yağ", top_yag, hedef["yag"], "g", "DSÖ: Enerjinin <%30'u", IKON_SETI.ECO, RENK_YAG, "#E8F5E9"),
                    makro_karti_olustur("Serbest Şeker", top_seker, hedef["seker_sinir"], "g", "DSÖ Sınır: <%10 Enerji", IKON_SETI.CAKE, RENK_SEKER, "#FFEBEE"),
                    makro_karti_olustur("Sodyum (Tuz)", top_sodyum, hedef["sodyum_sinir"], "mg", "DSÖ Üst Sınır: <2000mg", IKON_SETI.GAVEL, RENK_SODYUM, "#E0F7FA"),
                ], wrap=True, spacing=12),

                ft.Container(
                    padding=14,
                    border_radius=12,
                    bgcolor=RENK_BEYAZ,
                    border=kenarlik_yap(1.5, "#B2DFDB"),
                    content=ft.Column([
                        ft.Text("📋 DSÖ (WHO) Günlük Beslenme ve Sağlık Değerlendirmesi", weight=FONT_BOLD, size=15, color=RENK_ANA_KOYU),
                        *[ft.Text(m, weight=FONT_W600, size=13, color=r) for m, r in analiz_maddeleri],
                    ], spacing=6),
                ),

                ft.Row([
                    buton_yap(
                        "DSÖ Analizli PDF Raporunu Oluştur",
                        ikon=IKON_SETI.PICTURE_AS_PDF,
                        bgcolor="#D32F2F",
                        color=RENK_BEYAZ,
                        height=45,
                        on_click=lambda _: bildirim_goster(f"PDF kaydedildi: {pdf_rapor_olustur(tarih_str_al())}", "#D32F2F"),
                    ),
                ]),
            ])

        # ==========================================
        # SEKME 2: ÖĞÜN & BESİN KAYDI (KIRMIZI ETİKET UYARILI)
        # ==========================================
        ogun_tipi_dd = ft.Dropdown(
            label="Hangi Öğün?",
            value="Kahvaltı",
            width=185,
            bgcolor=RENK_BEYAZ,
            options=[
                ft.dropdown.Option("Kahvaltı"),
                ft.dropdown.Option("Öğle Yemeği"),
                ft.dropdown.Option("Akşam Yemeği"),
                ft.dropdown.Option("Ara Öğün"),
            ],
        )

        ogun_giris_satirlari = []
        satir_gorunumleri = []
        satir_renkleri = ["#00897B", "#5E35B1", "#FB8C00", "#039BE5", "#2E7D32"]

        def besin_listesini_filtrele(e):
            aranan = (yemek_arama_tf.value or "").strip().lower()
            uygun_secenekler = [
                ft.dropdown.Option(k)
                for k in HAZIR_BESINLER.keys()
                if aranan in k.lower()
            ]
            if not uygun_secenekler:
                uygun_secenekler = [ft.dropdown.Option(k) for k in HAZIR_BESINLER.keys()]

            for s in ogun_giris_satirlari:
                mevcut_secim = s["hazir"].value
                s["hazir"].options = uygun_secenekler
                if mevcut_secim and any(opt.key == mevcut_secim for opt in uygun_secenekler):
                    s["hazir"].value = mevcut_secim
                else:
                    s["hazir"].value = None
            page.update()

        yemek_arama_tf = ft.TextField(
            label=f"Yemek / Besin Ara ({len(HAZIR_BESINLER)} Türk & Dünya Lezzeti)",
            hint_text="Örn: İskender, Mantı, Sushi, Pizza, Menemen, Baklava...",
            prefix_icon=IKON_SETI.SEARCH,
            width=360,
            bgcolor=RENK_BEYAZ,
            on_change=besin_listesini_filtrele,
        )

        for idx in range(5):
            hazir_dd = ft.Dropdown(
                label=f"{idx + 1}. Türk & Dünya Yemeği Seç",
                width=285,
                bgcolor=RENK_BEYAZ,
                options=[ft.dropdown.Option(k) for k in HAZIR_BESINLER.keys()],
            )
            pors_tf = ft.TextField(label="Pors.", value="1", width=60, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
            ozel_ad = ft.TextField(label="Veya Özel Besin", width=155, bgcolor=RENK_BEYAZ)
            ozel_kal = ft.TextField(label="Kalori", width=70, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
            ozel_prot = ft.TextField(label="Prot(g)", width=68, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
            ozel_karb = ft.TextField(label="Karb(g)", width=68, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
            ozel_yag = ft.TextField(label="Yağ(g)", width=68, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
            ozel_sod = ft.TextField(label="Sod(mg)", width=74, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)

            ogun_giris_satirlari.append({
                "hazir": hazir_dd,
                "porsiyon": pors_tf,
                "ozel_ad": ozel_ad,
                "ozel_kal": ozel_kal,
                "ozel_prot": ozel_prot,
                "ozel_karb": ozel_karb,
                "ozel_yag": ozel_yag,
                "ozel_sod": ozel_sod,
            })

            satir_gorunumleri.append(
                ft.Container(
                    padding=8,
                    border_radius=10,
                    bgcolor="#F8FAFC",
                    border=kenarlik_yap(1, "#E2E8F0"),
                    content=ft.Row([
                        ft.Container(
                            width=26,
                            height=26,
                            border_radius=13,
                            bgcolor=satir_renkleri[idx],
                            alignment=ALIGN_CENTER,
                            content=ft.Text(str(idx + 1), color=RENK_BEYAZ, weight=FONT_BOLD, size=13),
                        ),
                        hazir_dd,
                        pors_tf,
                        ft.Text("veya", color="#94A3B8", size=12, italic=True),
                        ozel_ad,
                        ozel_kal,
                        ozel_prot,
                        ozel_karb,
                        ozel_yag,
                        ozel_sod,
                    ], wrap=True, spacing=6),
                )
            )

        ogun_listesi_kolon = ft.Column(spacing=8)

        def bes_satir_toplu_kaydet(e):
            eklenen_sayisi = 0
            kirmizi_etiket_sayisi = 0
            t_str = tarih_str_al()
            secilen_ogun = ogun_tipi_dd.value

            for s in ogun_giris_satirlari:
                if s["hazir"].value and s["hazir"].value in HAZIR_BESINLER:
                    carpan = float(s["porsiyon"].value or 1)
                    kal, prot, karb, yag, sek, sod = HAZIR_BESINLER[s["hazir"].value]
                    trafik = trafik_isigi_analizi(kal * carpan, yag * carpan, sek * carpan, sod * carpan)
                    if "🔴" in trafik["etiket"]:
                        kirmizi_etiket_sayisi += 1
                    ogun_veritabanina_ekle(
                        t_str,
                        secilen_ogun,
                        f"{s['hazir'].value} x{carpan}",
                        round(kal * carpan, 1),
                        round(prot * carpan, 1),
                        round(karb * carpan, 1),
                        round(yag * carpan, 1),
                        round(sek * carpan, 1),
                        round(sod * carpan, 1),
                        yenile=False,
                    )
                    eklenen_sayisi += 1

                elif s["ozel_ad"].value and s["ozel_kal"].value:
                    kal_v = float(s["ozel_kal"].value or 0)
                    yag_v = float(s["ozel_yag"].value or 0)
                    sod_v = float(s["ozel_sod"].value or 0)
                    trafik = trafik_isigi_analizi(kal_v, yag_v, 0.0, sod_v)
                    if "🔴" in trafik["etiket"]:
                        kirmizi_etiket_sayisi += 1
                    ogun_veritabanina_ekle(
                        t_str,
                        secilen_ogun,
                        s["ozel_ad"].value,
                        kal_v,
                        float(s["ozel_prot"].value or 0),
                        float(s["ozel_karb"].value or 0),
                        yag_v,
                        0.0,
                        sod_v,
                        yenile=False,
                    )
                    eklenen_sayisi += 1

                s["hazir"].value = None
                s["porsiyon"].value = "1"
                s["ozel_ad"].value = ""
                s["ozel_kal"].value = ""
                s["ozel_prot"].value = ""
                s["ozel_karb"].value = ""
                s["ozel_yag"].value = ""
                s["ozel_sod"].value = ""

            if eklenen_sayisi == 0:
                bildirim_goster("Lütfen 5 alandan en az birini doldurun.", RENK_SEKER)
                return

            tum_ekrani_yenile()
            if kirmizi_etiket_sayisi > 0:
                bildirim_goster(f"⚠️ {eklenen_sayisi} besin kaydedildi ({kirmizi_etiket_sayisi} tanesi 🔴 Kırmızı Etiketli yüksek yağ/şeker/sodyum içeriyor)!", "#C62828")
            else:
                bildirim_goster(f"✅ {secilen_ogun} öğününe {eklenen_sayisi} besin kaydedildi!")

        def satirlari_temizle(e):
            yemek_arama_tf.value = ""
            besin_listesini_filtrele(None)
            for s in ogun_giris_satirlari:
                s["hazir"].value = None
                s["porsiyon"].value = "1"
                s["ozel_ad"].value = ""
                s["ozel_kal"].value = ""
                s["ozel_prot"].value = ""
                s["ozel_karb"].value = ""
                s["ozel_yag"].value = ""
                s["ozel_sod"].value = ""
            page.update()

        def ogun_listesini_guncelle():
            ogun_listesi_kolon.controls.clear()
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute(
                "SELECT id, ogun_tipi, besin_adi, kalori, protein, karbonhidrat, yag, seker, sodyum_mg FROM ogunler WHERE tarih = ? ORDER BY id DESC",
                (tarih_str_al(),),
            )
            kayitlar = cur.fetchall()
            conn.close()

            if not kayitlar:
                ogun_listesi_kolon.controls.append(
                    ft.Container(
                        padding=15,
                        border_radius=10,
                        bgcolor=RENK_BEYAZ,
                        content=ft.Text("Seçili tarih için henüz öğün kaydı yok.", italic=True, color="#607D8B"),
                    )
                )
                return

            for oid, otip, bad, kal, prot, karb, yag, sek, sod in kayitlar:
                rozet_bg, rozet_fg = ogun_rozet_rengi(otip)
                trafik = trafik_isigi_analizi(kal, yag, sek, sod)

                def sil_fn(sil_id=oid):
                    def _sil(e):
                        c = sqlite3.connect(DB_NAME)
                        c.execute("DELETE FROM ogunler WHERE id = ?", (sil_id,))
                        c.commit()
                        c.close()
                        tum_ekrani_yenile()
                    return _sil

                ogun_listesi_kolon.controls.append(
                    ft.Container(
                        padding=12,
                        border_radius=12,
                        bgcolor=RENK_BEYAZ,
                        shadow=ft.BoxShadow(blur_radius=6, color="#10000000", offset=ft.Offset(0, 2)),
                        content=ft.Row([
                            ft.Container(
                                padding=ic_bosluk_simetrik(10, 5),
                                border_radius=8,
                                bgcolor=rozet_bg,
                                content=ft.Text(otip, color=rozet_fg, weight=FONT_BOLD, size=12),
                            ),
                            ft.Column([
                                ft.Text(bad, weight=FONT_BOLD, color="#263238"),
                                ft.Text(f"{kal} kcal | P:{prot}g K:{karb}g Y:{yag}g Şeker:{sek}g Sod:{sod}mg", color="#546E7A", size=12),
                            ], expand=True, spacing=2),
                            ft.Container(
                                padding=ic_bosluk_simetrik(10, 5),
                                border_radius=8,
                                bgcolor=trafik["bg"],
                                content=ft.Text(trafik["etiket"], color=trafik["fg"], weight=FONT_BOLD, size=11),
                            ),
                            ft.IconButton(icon=IKON_SETI.DELETE_ROUNDED, icon_color=RENK_SEKER, on_click=sil_fn()),
                        ], wrap=True),
                    )
                )

        # ==========================================
        # SEKME 3: YEMEK ŞABLONU / TABAK OLUŞTURUCU (REÇETE MODÜLÜ)
        # ==========================================
        sablon_ad_tf = ft.TextField(
            label="Tabak / Menü Şablonu Adı (Örn: Yulaflı Kahvaltı Tabağı veya Tavuk & Bulgur Menü)",
            width=360,
            bgcolor=RENK_BEYAZ,
        )
        sablon_ogun_dd = ft.Dropdown(
            label="Varsayılan Öğün",
            value="Kahvaltı",
            width=165,
            bgcolor=RENK_BEYAZ,
            options=[
                ft.dropdown.Option("Kahvaltı"),
                ft.dropdown.Option("Öğle Yemeği"),
                ft.dropdown.Option("Akşam Yemeği"),
                ft.dropdown.Option("Ara Öğün"),
            ],
        )

        sablon_satirlari = []
        sablon_satir_gorunumleri = []
        for i in range(5):
            s_besin = ft.Dropdown(
                label=f"Tabak Malzemesi {i + 1}",
                width=310,
                bgcolor=RENK_BEYAZ,
                options=[ft.dropdown.Option(k) for k in HAZIR_BESINLER.keys()],
            )
            s_pors = ft.TextField(label="Porsiyon", value="1", width=85, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
            sablon_satirlari.append((s_besin, s_pors))
            sablon_satir_gorunumleri.append(ft.Row([s_besin, s_pors], wrap=True))

        sablon_onizleme_text = ft.Text("Tabak malzemelerini seçtiğinizde toplam kalori ve makrolar otomatik hesaplanır.", size=13, weight=FONT_W600, color=RENK_ANA_KOYU)
        favori_liste_kolon = ft.Column(spacing=10)

        def sablon_ozeti_hesapla():
            top_kal = top_prot = top_karb = top_yag = top_sek = top_sod = 0.0
            parcalar = []
            for b_dd, p_tf in sablon_satirlari:
                if b_dd.value and b_dd.value in HAZIR_BESINLER:
                    carpan = float(p_tf.value or 1)
                    kal, prot, karb, yag, sek, sod = HAZIR_BESINLER[b_dd.value]
                    top_kal += kal * carpan
                    top_prot += prot * carpan
                    top_karb += karb * carpan
                    top_yag += yag * carpan
                    top_sek += sek * carpan
                    top_sod += sod * carpan
                    kisa_ad = b_dd.value.split("] ")[-1]
                    parcalar.append(f"{kisa_ad} (x{carpan})")
            return {
                "kal": round(top_kal, 1),
                "prot": round(top_prot, 1),
                "karb": round(top_karb, 1),
                "yag": round(top_yag, 1),
                "sek": round(top_sek, 1),
                "sod": round(top_sod, 1),
                "icerik": " + ".join(parcalar),
            }

        def sablon_onizle_tiklandi(e):
            ozet = sablon_ozeti_hesapla()
            if not ozet["icerik"]:
                sablon_onizleme_text.value = "⚠️ Önce tabağa en az 1 besin seçin."
            else:
                sablon_onizleme_text.value = f"🍽️ Tabak İçeriği: {ozet['icerik']}\n📊 Toplam: {ozet['kal']} kcal | P: {ozet['prot']}g | K: {ozet['karb']}g | Y: {ozet['yag']}g | Şeker: {ozet['sek']}g | Sodyum: {ozet['sod']}mg"
            page.update()

        def tabak_sablonu_kaydet(e):
            ozet = sablon_ozeti_hesapla()
            if not sablon_ad_tf.value or not ozet["icerik"]:
                bildirim_goster("Lütfen tabak şablonuna bir isim verin ve en az 1 besin seçin.", RENK_SEKER)
                return

            conn = sqlite3.connect(DB_NAME)
            conn.execute(
                """INSERT INTO favoriler (ad, varsayilan_ogun, kalori, protein, karbonhidrat, yag, seker, sodyum_mg, icerik_ozeti)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    sablon_ad_tf.value,
                    sablon_ogun_dd.value,
                    ozet["kal"],
                    ozet["prot"],
                    ozet["karb"],
                    ozet["yag"],
                    ozet["sek"],
                    ozet["sod"],
                    ozet["icerik"],
                ),
            )
            conn.commit()
            conn.close()

            sablon_ad_tf.value = ""
            for b_dd, p_tf in sablon_satirlari:
                b_dd.value = None
                p_tf.value = "1"
            sablon_onizleme_text.value = "Tabak malzemelerini seçtiğinizde toplam kalori ve makrolar otomatik hesaplanır."
            favorileri_yukle()
            bildirim_goster("🍽️ Yemek şablonu / tabağınız kaydedildi!", "#F57F17")

        def favorileri_yukle():
            favori_liste_kolon.controls.clear()
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("SELECT id, ad, varsayilan_ogun, kalori, protein, karbonhidrat, yag, seker, sodyum_mg, icerik_ozeti FROM favoriler ORDER BY id DESC")
            satirlar = cur.fetchall()
            conn.close()

            if not satirlar:
                favori_liste_kolon.controls.append(
                    ft.Container(
                        padding=15,
                        border_radius=10,
                        bgcolor=RENK_BEYAZ,
                        content=ft.Text("Henüz kayıtlı yemek şablonunuz yok. Yukarıdan birden fazla besini birleştirip kendi tabağınızı oluşturabilirsiniz.", italic=True, color="#607D8B"),
                    )
                )
                return

            for fid, ad, ogun, kal, prot, karb, yag, sek, sod, icerik in satirlar:
                trafik = trafik_isigi_analizi(kal, yag, sek, sod)

                def tek_tik_ekle(f_ad=ad, f_ogun=ogun, f_kal=kal, f_prot=prot, f_karb=karb, f_yag=yag, f_sek=sek, f_sod=sod):
                    def _ekle(e):
                        ogun_veritabanina_ekle(tarih_str_al(), f_ogun, f"[Şablon] {f_ad}", f_kal, f_prot, f_karb, f_yag, f_sek, f_sod)
                        bildirim_goster(f"⭐ '{f_ad}' seçili tarihe ({tarih_str_al()}) eklendi!", "#F57F17")
                    return _ekle

                def fav_sil(sil_id=fid):
                    def _sil(e):
                        c = sqlite3.connect(DB_NAME)
                        c.execute("DELETE FROM favoriler WHERE id = ?", (sil_id,))
                        c.commit()
                        c.close()
                        favorileri_yukle()
                        page.update()
                    return _sil

                favori_liste_kolon.controls.append(
                    ft.Container(
                        padding=14,
                        border_radius=12,
                        bgcolor=RENK_BEYAZ,
                        border=kenarlik_yap(1.5, "#FFE082"),
                        shadow=ft.BoxShadow(blur_radius=6, color="#10000000", offset=ft.Offset(0, 2)),
                        content=ft.Row([
                            ft.Container(
                                padding=10,
                                border_radius=10,
                                bgcolor="#FFF8E1",
                                content=ft.Icon(IKON_SETI.DINNER_DINING_ROUNDED, color=RENK_FAVORI, size=28),
                            ),
                            ft.Column([
                                ft.Text(f"{ad} ({ogun})", weight=FONT_BOLD, size=15, color="#263238"),
                                ft.Text(f"İçerik: {icerik}" if icerik else "Özel Menü Şablonu", size=12, color="#607D8B"),
                                ft.Text(f"🔥 {kal} kcal | P: {prot}g | K: {karb}g | Y: {yag}g | Şeker: {sek}g | Sodyum: {sod}mg", size=12, weight=FONT_W600, color="#455A64"),
                            ], expand=True, spacing=2),
                            ft.Container(
                                padding=ic_bosluk_simetrik(8, 4),
                                border_radius=8,
                                bgcolor=trafik["bg"],
                                content=ft.Text(trafik["etiket"], color=trafik["fg"], weight=FONT_BOLD, size=11),
                            ),
                            buton_yap(
                                "Seçili Güne Ekle",
                                ikon=IKON_SETI.FLASH_ON,
                                bgcolor=RENK_ANA,
                                color=RENK_BEYAZ,
                                on_click=tek_tik_ekle(),
                            ),
                            ft.IconButton(icon=IKON_SETI.DELETE_OUTLINE, icon_color=RENK_SEKER, on_click=fav_sil()),
                        ], wrap=True),
                    )
                )

        # ==========================================
        # SEKME 4: TELEFON KAMERASI & BARKOD ANALİZİ
        # ==========================================
        bulunan_urun_verisi = {}
        barkod_no_tf = ft.TextField(
            label="Barkod Numarası (8 veya 13 hane)",
            hint_text="Ürün paketindeki barkod numarasını yazın (Örn: 869...)",
            bgcolor=RENK_BEYAZ,
            keyboard_type=KB_NUMBER,
            width=300,
        )
        barkod_gramaj_tf = ft.TextField(label="Miktar (g/ml)", value="100", width=140, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
        barkod_ogun_dd = ft.Dropdown(
            label="Eklenecek Öğün",
            value="Ara Öğün",
            width=165,
            bgcolor=RENK_BEYAZ,
            options=[
                ft.dropdown.Option("Kahvaltı"),
                ft.dropdown.Option("Öğle Yemeği"),
                ft.dropdown.Option("Akşam Yemeği"),
                ft.dropdown.Option("Ara Öğün"),
            ],
        )
        barkod_sonuc_kutusu = ft.Container(visible=False, padding=18, border_radius=14, bgcolor=RENK_BEYAZ)
        barkod_onizleme_img = ft.Image(
            src=BOS_PNG_DATA_URI,
            width=180,
            height=110,
            fit=FIT_CONTAIN,
            visible=False,
            border_radius=10,
        )

        def barkod_sorguyu_calistir():
            nonlocal bulunan_urun_verisi
            if not barkod_no_tf.value:
                bildirim_goster("Lütfen barkod numarasını girin.", RENK_SEKER)
                return

            barkod_sonuc_kutusu.visible = True
            barkod_sonuc_kutusu.content = ft.Row([
                ft.ProgressRing(width=24, height=24, color=RENK_PROTEIN),
                ft.Text("Open Food Facts veritabanından ürün sorgulanıyor...", weight=FONT_W600),
            ])
            page.update()

            sonuc = barkod_sorgula_api(barkod_no_tf.value)
            if not sonuc["bulundu"]:
                barkod_sonuc_kutusu.border = kenarlik_yap(1.5, RENK_SEKER)
                barkod_sonuc_kutusu.content = ft.Text(sonuc["hata"], color=RENK_SEKER, weight=FONT_BOLD)
                page.update()
                return

            bulunan_urun_verisi = sonuc
            trafik = trafik_isigi_analizi(sonuc["kalori"], sonuc["yag"], sonuc["seker"], sonuc["sodyum_mg"])

            barkod_sonuc_kutusu.border = kenarlik_yap(1.5, trafik["fg"])
            barkod_sonuc_kutusu.content = ft.Column([
                ft.Text(f"📦 {sonuc['marka']} - {sonuc['ad']} (100g Değerleri)", size=18, weight=FONT_BOLD, color="#1E293B"),
                ft.Container(
                    padding=10,
                    border_radius=8,
                    bgcolor=trafik["bg"],
                    content=ft.Text(f"DSÖ Trafik Işığı Analizi: {trafik['etiket']}", color=trafik["fg"], weight=FONT_BOLD, size=14),
                ),
                ft.Row([
                    besin_rozet_kutusu(f"🔥 {sonuc['kalori']} kcal", "#FFF3E0"),
                    besin_rozet_kutusu(f"🍬 Şeker: {sonuc['seker']}g", "#FFEBEE"),
                    besin_rozet_kutusu(f"🥑 Yağ: {sonuc['yag']}g (Doymuş: {sonuc['doymus_yag']}g)", "#E8F5E9"),
                    besin_rozet_kutusu(f"💪 Protein: {sonuc['protein']}g", "#EDE7F6"),
                    besin_rozet_kutusu(f"🧂 Sodyum: {sonuc['sodyum_mg']}mg", "#E0F7FA"),
                ], wrap=True),
                ft.Divider(),
                ft.Row([
                    barkod_gramaj_tf,
                    barkod_ogun_dd,
                    buton_yap(
                        "Seçili Tarihin Öğününe Ekle",
                        ikon=IKON_SETI.ADD_CIRCLE,
                        bgcolor=RENK_PROTEIN,
                        color=RENK_BEYAZ,
                        height=46,
                        on_click=barkod_urunu_kaydet,
                    ),
                ], wrap=True),
            ], spacing=10)
            page.update()

        def gorsel_yolundan_coz(dosya_yolu: str):
            if not dosya_yolu or not os.path.exists(dosya_yolu):
                bildirim_goster("Dosya bulunamadı. Barkod numarasını doğrudan kutuya yazıp Sorgula'ya basabilirsiniz.", "#EF6C00")
                return
            barkod_onizleme_img.src = dosya_yolu
            barkod_onizleme_img.visible = True
            page.update()

            okunan_kod = gorselden_barkod_coz(dosya_yolu)
            if okunan_kod:
                barkod_no_tf.value = okunan_kod
                bildirim_goster(f"📸 Barkod okundu: {okunan_kod}", RENK_PROTEIN)
                barkod_sorguyu_calistir()
            else:
                bildirim_goster("Fotoğraf yüklendi! Barkod net okunamadıysa rakamları kutuya yazıp Sorgula'ya basın.", "#EF6C00")
                page.update()

        # SÜRÜM BAĞIMSIZ DOSYA SEÇİCİ
        kamera_picker = None
        try:
            if hasattr(ft, "FilePicker"):
                def _fp_sonuc(e):
                    files = getattr(e, "files", None)
                    if files:
                        gorsel_yolundan_coz(files[0].path)

                kamera_picker = ft.FilePicker(on_result=_fp_sonuc)
                page.overlay.append(kamera_picker)
        except Exception:
            kamera_picker = None

        dosya_yolu_tf = ft.TextField(label="Fotoğraf Dosya Yolu (Opsiyonel)", width=260, bgcolor=RENK_BEYAZ)
        dosya_sec_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Barkod Fotoğrafı Yolu"),
            content=ft.Column([
                ft.Text("Cihazınızda yerel dosya seçici bu Flet sürümünde kapalıysa barkod rakamlarını doğrudan girmeniz en hızlı yöntemdir."),
                dosya_yolu_tf,
            ], tight=True, spacing=8),
            actions=[
                metin_buton_yap("Kapat", on_click=lambda _: bilesen_kapat(dosya_sec_dialog)),
                buton_yap("Fotoğraftan Oku", bgcolor=RENK_PROTEIN, color=RENK_BEYAZ, on_click=lambda _: (bilesen_kapat(dosya_sec_dialog), gorsel_yolundan_coz(dosya_yolu_tf.value.strip()))),
            ],
        )

        def kamera_sec_tiklandi(e):
            if kamera_picker is not None:
                try:
                    res = kamera_picker.pick_files(allow_multiple=False, file_type=FILE_TYPE_IMAGE)
                    if inspect.iscoroutine(res) and hasattr(page, "run_task"):
                        async def _calistir():
                            await res
                        page.run_task(_calistir)
                    return
                except Exception:
                    pass
            bilesen_ac(dosya_sec_dialog)

        def barkod_urunu_kaydet(e):
            if not bulunan_urun_verisi:
                return
            gram = float(barkod_gramaj_tf.value or 100)
            oran = gram / 100.0
            ogun_veritabanina_ekle(
                tarih_str_al(),
                barkod_ogun_dd.value,
                f"{bulunan_urun_verisi['ad']} ({gram}g)",
                round(bulunan_urun_verisi["kalori"] * oran, 1),
                round(bulunan_urun_verisi["protein"] * oran, 1),
                round(bulunan_urun_verisi["karb"] * oran, 1),
                round(bulunan_urun_verisi["yag"] * oran, 1),
                round(bulunan_urun_verisi["seker"] * oran, 1),
                round(bulunan_urun_verisi["sodyum_mg"] * oran, 1),
            )
            bildirim_goster(f"{bulunan_urun_verisi['ad']} seçili tarihe eklendi!", RENK_PROTEIN)

        # ==========================================
        # SEKME 5: SU & EGZERSİZ TAKİBİ
        # ==========================================
        su_durum_text = ft.Text(size=18, weight=FONT_BOLD, color="#0277BD")
        egzersiz_dk_tf = ft.TextField(label="Egzersiz Süresi (dk)", value="30", width=165, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
        egzersiz_tip_dd = ft.Dropdown(
            label="Aktivite Türü (DSÖ MET Bazlı)",
            value="Tempolu Yürüyüş (4.3 MET)",
            width=265,
            bgcolor=RENK_BEYAZ,
            options=[
                ft.dropdown.Option("Tempolu Yürüyüş (4.3 MET)"),
                ft.dropdown.Option("Mat Pilates / Esneme (3.0 MET)"),
                ft.dropdown.Option("Koşu / Kardiyo (8.0 MET)"),
                ft.dropdown.Option("Bisiklet (6.0 MET)"),
                ft.dropdown.Option("Kuvvet Antrenmanı (5.0 MET)"),
            ],
        )
        egzersiz_durum_text = ft.Text(size=16, weight=FONT_W600, color="#2E7D32")

        MET_DEGERLERI = {
            "Tempolu Yürüyüş (4.3 MET)": 4.3,
            "Mat Pilates / Esneme (3.0 MET)": 3.0,
            "Koşu / Kardiyo (8.0 MET)": 8.0,
            "Bisiklet (6.0 MET)": 6.0,
            "Kuvvet Antrenmanı (5.0 MET)": 5.0,
        }

        def su_ekle(miktar_ml: int):
            t_str = tarih_str_al()
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("SELECT su_ml, egzersiz_dk, yakilan_kalori, egzersiz_notu FROM gunluk_aktivite WHERE tarih = ?", (t_str,))
            row = cur.fetchone()
            if row:
                yeni_su = max(0, row[0] + miktar_ml)
                cur.execute("UPDATE gunluk_aktivite SET su_ml = ? WHERE tarih = ?", (yeni_su, t_str))
            else:
                cur.execute("INSERT INTO gunluk_aktivite (tarih, su_ml) VALUES (?, ?)", (t_str, max(0, miktar_ml)))
            conn.commit()
            conn.close()
            tum_ekrani_yenile()

        def egzersiz_kaydet_tiklandi(e):
            t_str = tarih_str_al()
            hedef = who_hedefleri_hesapla()
            dk = float(egzersiz_dk_tf.value or 0)
            met = MET_DEGERLERI.get(egzersiz_tip_dd.value, 4.0)
            yakilan = round((met * 3.5 * hedef["kilo_kg"] / 200.0) * dk, 1)

            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("SELECT su_ml, egzersiz_dk, yakilan_kalori FROM gunluk_aktivite WHERE tarih = ?", (t_str,))
            row = cur.fetchone()
            if row:
                cur.execute(
                    "UPDATE gunluk_aktivite SET egzersiz_dk = ?, yakilan_kalori = ?, egzersiz_notu = ? WHERE tarih = ?",
                    (row[1] + int(dk), round(row[2] + yakilan, 1), egzersiz_tip_dd.value, t_str),
                )
            else:
                cur.execute(
                    "INSERT INTO gunluk_aktivite (tarih, su_ml, egzersiz_dk, yakilan_kalori, egzersiz_notu) VALUES (?, 0, ?, ?, ?)",
                    (t_str, int(dk), yakilan, egzersiz_tip_dd.value),
                )
            conn.commit()
            conn.close()
            tum_ekrani_yenile()
            bildirim_goster(f"🏃 {int(dk)} dk egzersiz ({yakilan} kcal) kaydedildi!", RENK_YAG)

        def aktivite_sekmesini_guncelle():
            t_str = tarih_str_al()
            hedef = who_hedefleri_hesapla()
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("SELECT su_ml, egzersiz_dk, yakilan_kalori, egzersiz_notu FROM gunluk_aktivite WHERE tarih = ?", (t_str,))
            row = cur.fetchone() or (0, 0, 0, "")
            conn.close()
            su_durum_text.value = f"💧 Seçili Tarih Su Tüketimi: {row[0]} ml / {hedef['su_ml']} ml"
            egzersiz_durum_text.value = f"🏃 Toplam Egzersiz: {row[1]} dakika  •  Yakılan Enerji: {row[2]} kcal"

        # ==========================================
        # SEKME 6: PROFİL, DSÖ VKİ HESAPLAYICI & SIFIRLAMA
        # ==========================================
        mevcut_p = who_hedefleri_hesapla()
        p_ad = ft.TextField(label="Ad Soyad", value=mevcut_p["ad"], width=220, bgcolor=RENK_BEYAZ)
        p_yas = ft.TextField(label="Yaş", value=str(mevcut_p["yas"]), width=110, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
        p_cinsiyet = ft.Dropdown(
            label="Cinsiyet",
            value=mevcut_p["cinsiyet"],
            width=140,
            bgcolor=RENK_BEYAZ,
            options=[ft.dropdown.Option("Kadın"), ft.dropdown.Option("Erkek")],
        )
        p_boy = ft.TextField(label="Boy (cm)", value=str(mevcut_p["boy_cm"]), width=120, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
        p_kilo = ft.TextField(label="Kilo (kg)", value=str(mevcut_p["kilo_kg"]), width=120, bgcolor=RENK_BEYAZ, keyboard_type=KB_NUMBER)
        p_aktivite = ft.Dropdown(
            label="Fiziksel Aktivite Düzeyi",
            value=str(mevcut_p["aktivite_katsayi"]),
            width=280,
            bgcolor=RENK_BEYAZ,
            options=[
                ft.dropdown.Option("1.2", "Hareketsiz (Masa başı)"),
                ft.dropdown.Option("1.375", "Hafif Aktif (Haftada 1-3 gün)"),
                ft.dropdown.Option("1.55", "Orta Aktif (Haftada 3-5 gün)"),
                ft.dropdown.Option("1.725", "Çok Aktif (Haftada 6-7 gün)"),
            ],
        )

        profil_vki_sonuc_kutusu = ft.Container(padding=14, border_radius=12)

        def profil_vki_kutusunu_guncelle():
            h = who_hedefleri_hesapla()
            vb = h["vki_bilgi"]
            profil_vki_sonuc_kutusu.bgcolor = vb["arka_renk"]
            profil_vki_sonuc_kutusu.border = kenarlik_yap(1.5, vb["renk"])
            profil_vki_sonuc_kutusu.content = ft.Column([
                ft.Text(f"📊 DSÖ (WHO) VKİ Sonucunuz: {vb['vki']} kg/m²  —  {vb['kategori']}", size=16, weight=FONT_BOLD, color=vb["renk"]),
                ft.Text(vb["yorum"], size=13, color="#263238"),
                ft.Text(
                    f"🎯 Size Özel DSÖ Günlük Hedefler:  Enerji: {h['kalori']} kcal  |  Protein: {h['protein']}g  |  Karb: {h['karbonhidrat']}g  |  Yağ: {h['yag']}g  |  Sodyum: <{h['sodyum_sinir']}mg  |  Su: {h['su_ml']}ml",
                    size=13,
                    weight=FONT_BOLD,
                    color=RENK_ANA_KOYU,
                ),
            ], spacing=6)

        def profil_kaydet_tiklandi(e):
            conn = sqlite3.connect(DB_NAME)
            conn.execute(
                """UPDATE profil SET ad = ?, yas = ?, cinsiyet = ?, boy_cm = ?, kilo_kg = ?, aktivite_katsayi = ? WHERE id = 1""",
                (
                    p_ad.value,
                    int(p_yas.value or 22),
                    p_cinsiyet.value,
                    float(p_boy.value or 165),
                    float(p_kilo.value or 65),
                    float(p_aktivite.value or 1.375),
                ),
            )
            conn.commit()
            conn.close()
            tum_ekrani_yenile()
            bildirim_goster("✅ Profil kaydedildi ve DSÖ VKİ / makro hedefleriniz hesaplandı!")

        def sadece_profili_sifirla(e):
            conn = sqlite3.connect(DB_NAME)
            conn.execute("""
                UPDATE profil SET ad = 'Kullanıcı', yas = 22, cinsiyet = 'Kadın', boy_cm = 165, kilo_kg = 65, aktivite_katsayi = 1.375 WHERE id = 1
            """)
            conn.commit()
            conn.close()

            p_ad.value = "Kullanıcı"
            p_yas.value = "22"
            p_cinsiyet.value = "Kadın"
            p_boy.value = "165"
            p_kilo.value = "65"
            p_aktivite.value = "1.375"
            bilesen_kapat(onay_dialog)
            tum_ekrani_yenile()
            bildirim_goster("🔄 Profil bilgileri varsayılan değerlere sıfırlandı!", "#EF6C00")

        def tum_verileri_sifirla(e):
            conn = sqlite3.connect(DB_NAME)
            conn.execute("DELETE FROM ogunler")
            conn.execute("DELETE FROM gunluk_aktivite")
            conn.execute("DELETE FROM favoriler")
            conn.execute("""
                UPDATE profil SET ad = 'Kullanıcı', yas = 22, cinsiyet = 'Kadın', boy_cm = 165, kilo_kg = 65, aktivite_katsayi = 1.375 WHERE id = 1
            """)
            conn.commit()
            conn.close()

            p_ad.value = "Kullanıcı"
            p_yas.value = "22"
            p_cinsiyet.value = "Kadın"
            p_boy.value = "165"
            p_kilo.value = "65"
            p_aktivite.value = "1.375"
            bilesen_kapat(onay_dialog)
            tum_ekrani_yenile()
            bildirim_goster("🗑️ Profil, öğünler, su ve favori kayıtlarının tümü sıfırlandı!", RENK_SEKER)

        onay_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Sıfırlama İşlemini Onayla"),
            content=ft.Text("Sadece profil bilgilerini mi sıfırlamak istersiniz, yoksa tüm öğün, su ve favori geçmişini de mi temizlemek istersiniz?"),
            actions=[
                metin_buton_yap("İptal", on_click=lambda _: bilesen_kapat(onay_dialog)),
                buton_yap("Sadece Profili Sıfırla", bgcolor="#EF6C00", color=RENK_BEYAZ, on_click=sadece_profili_sifirla),
                buton_yap("Tüm Verileri Sıfırla", bgcolor=RENK_SEKER, color=RENK_BEYAZ, on_click=tum_verileri_sifirla),
            ],
        )

        # ==========================================
        # SEKME İÇERİKLERİ & SÜRÜM BAĞIMSIZ NAVİGASYON
        # ==========================================
        sekme_icerikleri = [
            ft.Column([ozet_kart_alani], spacing=12),
            ft.Column([
                sekme_gorsel_banner(
                    "Türk & Dünya Mutfağı Öğün Girişi + Trafik Işığı",
                    "Arayın, 5 besine kadar tek tıkla kaydedin; Kırmızı/Sarı/Yeşil DSÖ etiketi otomatik analiz edilsin",
                    IKON_SETI.RESTAURANT_ROUNDED,
                    IKON_SETI.PUBLIC_ROUNDED,
                    "#EF6C00",
                    "#FFA726",
                ),
                ft.Container(
                    padding=15,
                    border_radius=14,
                    bgcolor=RENK_BEYAZ,
                    content=ft.Column([
                        ft.Row([
                            ogun_tipi_dd,
                            yemek_arama_tf,
                        ], wrap=True, spacing=12),
                        *satir_gorunumleri,
                        ft.Row([
                            buton_yap(
                                "Seçili Öğüne Tümünü Kaydet",
                                ikon=IKON_SETI.CHECK_CIRCLE,
                                bgcolor=RENK_ANA,
                                color=RENK_BEYAZ,
                                height=46,
                                on_click=bes_satir_toplu_kaydet,
                            ),
                            cerceveli_buton_yap(
                                "Satırları & Aramayı Temizle",
                                ikon=IKON_SETI.CLEAR_ALL,
                                on_click=satirlari_temizle,
                            ),
                        ], wrap=True),
                    ], spacing=10),
                ),
                ogun_listesi_kolon,
            ], spacing=12),
            ft.Column([
                sekme_gorsel_banner(
                    "Yemek Şablonu & Tabak Oluşturucu (Reçete Modülü)",
                    "Birden fazla besini birleştirip kendi tabağınızı oluşturun, makrolar otomatik hesaplansın",
                    IKON_SETI.DINNER_DINING_ROUNDED,
                    IKON_SETI.STAR_ROUNDED,
                    "#F57F17",
                    "#FBC02D",
                ),
                ft.Container(
                    padding=15,
                    border_radius=14,
                    bgcolor=RENK_BEYAZ,
                    content=ft.Column([
                        ft.Text("🍽️ Yeni Tabak / Menü Şablonu Oluştur", size=16, weight=FONT_BOLD, color="#1E293B"),
                        ft.Row([sablon_ad_tf, sablon_ogun_dd], wrap=True),
                        ft.Column(sablon_satir_gorunumleri, spacing=6),
                        ft.Container(
                            padding=10,
                            border_radius=10,
                            bgcolor="#E0F2F1",
                            content=sablon_onizleme_text,
                        ),
                        ft.Row([
                            cerceveli_buton_yap("Tabak Makrolarını Hesapla", ikon=IKON_SETI.CALCULATE, on_click=sablon_onizle_tiklandi),
                            buton_yap("Tabak Şablonunu Kaydet", ikon=IKON_SETI.SAVE, bgcolor="#F57F17", color=RENK_BEYAZ, height=44, on_click=tabak_sablonu_kaydet),
                        ], wrap=True),
                    ], spacing=10),
                ),
                favori_liste_kolon,
            ], spacing=12),
            ft.Column([
                sekme_gorsel_banner(
                    "Barkod Analizi & Besin Etiketi Okuyucu",
                    "Ürün barkod numarasını girin veya fotoğraftan okutun; Trafik Işığı uyarısı ve değerler gelsin",
                    IKON_SETI.QR_CODE_SCANNER_ROUNDED,
                    IKON_SETI.CAMERA_ALT_ROUNDED,
                    "#4527A0",
                    "#7E57C2",
                ),
                ft.Container(
                    padding=15,
                    border_radius=14,
                    bgcolor=RENK_BEYAZ,
                    content=ft.Column([
                        ft.Row([
                            barkod_no_tf,
                            buton_yap("Barkodu Sorgula", ikon=IKON_SETI.SEARCH, bgcolor=RENK_PROTEIN, color=RENK_BEYAZ, height=48, on_click=lambda _: barkod_sorguyu_calistir()),
                            cerceveli_buton_yap("Fotoğraftan Barkod Oku", ikon=IKON_SETI.CAMERA_ENHANCE, height=48, on_click=kamera_sec_tiklandi, kenar_renk=RENK_PROTEIN, yazi_renk=RENK_PROTEIN),
                            barkod_onizleme_img,
                        ], wrap=True),
                    ], spacing=12),
                ),
                barkod_sonuc_kutusu,
            ], spacing=12),
            ft.Column([
                sekme_gorsel_banner(
                    "Hidrasyon & Fiziksel Aktivite Takibi",
                    "Günlük su hedefi ve DSÖ MET katsayılı kalori yakım hesaplayıcı",
                    IKON_SETI.DIRECTIONS_RUN_ROUNDED,
                    IKON_SETI.WATER_DROP_ROUNDED,
                    "#0277BD",
                    "#29B6F6",
                ),
                ft.Container(
                    padding=18,
                    border_radius=14,
                    bgcolor=RENK_BEYAZ,
                    content=ft.Column([
                        su_durum_text,
                        ft.Row([
                            buton_yap("+200 ml (1 Bardak)", ikon=IKON_SETI.LOCAL_DRINK, bgcolor=RENK_SU, color=RENK_BEYAZ, on_click=lambda _: su_ekle(200)),
                            buton_yap("+500 ml (1 Şişe)", ikon=IKON_SETI.WATER_DROP, bgcolor="#0277BD", color=RENK_BEYAZ, on_click=lambda _: su_ekle(500)),
                            cerceveli_buton_yap("-200 ml Geri Al", on_click=lambda _: su_ekle(-200), kenar_renk=RENK_SU, yazi_renk="#0277BD"),
                        ], wrap=True),
                    ], spacing=12),
                ),
                ft.Container(
                    padding=18,
                    border_radius=14,
                    bgcolor=RENK_BEYAZ,
                    content=ft.Column([
                        ft.Text("🏃 Egzersiz Kaydı (DSÖ MET Hesaplama)", size=17, weight=FONT_BOLD, color="#1E293B"),
                        ft.Row([
                            egzersiz_tip_dd,
                            egzersiz_dk_tf,
                            buton_yap("Egzersiz Ekle", ikon=IKON_SETI.ADD_CIRCLE, bgcolor=RENK_YAG, color=RENK_BEYAZ, height=46, on_click=egzersiz_kaydet_tiklandi),
                        ], wrap=True),
                        egzersiz_durum_text,
                    ], spacing=12),
                ),
            ], spacing=15),
            ft.Column([
                sekme_gorsel_banner(
                    "Kullanıcı Profili, DSÖ VKİ & Sıfırlama",
                    "Bilgilerinizi girin; normal mi obezite sınırında mı olduğunuz ve kişisel DSÖ hedefleriniz anında hesaplansın",
                    IKON_SETI.ACCOUNT_CIRCLE_ROUNDED,
                    IKON_SETI.HEALTH_AND_SAFETY_ROUNDED,
                    "#2E7D32",
                    "#66BB6A",
                ),
                ft.Container(
                    padding=18,
                    border_radius=14,
                    bgcolor=RENK_BEYAZ,
                    content=ft.Column([
                        ft.Row([p_ad, p_yas, p_cinsiyet], wrap=True),
                        ft.Row([p_boy, p_kilo, p_aktivite], wrap=True),
                        ft.Row([
                            buton_yap(
                                "Kaydet ve DSÖ Analizini Hesapla",
                                ikon=IKON_SETI.CHECK_CIRCLE,
                                bgcolor=RENK_ANA,
                                color=RENK_BEYAZ,
                                height=46,
                                on_click=profil_kaydet_tiklandi,
                            ),
                            cerceveli_buton_yap(
                                "Profili / Verileri Sıfırla",
                                ikon=IKON_SETI.RESTART_ALT,
                                style=ft.ButtonStyle(color=RENK_SEKER, side=ft.BorderSide(1.5, RENK_SEKER)),
                                height=46,
                                on_click=lambda _: bilesen_ac(onay_dialog),
                                kenar_renk=RENK_SEKER,
                                yazi_renk=RENK_SEKER,
                            ),
                        ], wrap=True),
                        profil_vki_sonuc_kutusu,
                    ], spacing=15),
                ),
            ], spacing=14),
        ]

        aktif_sekme_idx = 0
        sekme_tanimlari = [
            ("DSÖ Analiz & Özet", IKON_SETI.DASHBOARD_ROUNDED),
            ("Öğün Ekle (5'li)", IKON_SETI.RESTAURANT_MENU_ROUNDED),
            ("Tabak & Şablonlar", IKON_SETI.DINNER_DINING_ROUNDED),
            ("Barkod Analizi", IKON_SETI.QR_CODE_SCANNER_ROUNDED),
            ("Su & Egzersiz", IKON_SETI.FITNESS_CENTER_ROUNDED),
            ("Profil & DSÖ VKİ", IKON_SETI.PERSON_ROUNDED),
        ]

        sekme_butonlari = []
        aktif_icerik_kutusu = ft.Container(
            expand=True,
            padding=10,
            content=ft.Column([sekme_icerikleri[0]], scroll=SCROLL_AUTO, expand=True),
        )

        def sekme_degistir(yeni_idx: int):
            nonlocal aktif_sekme_idx
            aktif_sekme_idx = yeni_idx
            for i, btn in enumerate(sekme_butonlari):
                secili = i == aktif_sekme_idx
                btn.bgcolor = RENK_ANA if secili else RENK_BEYAZ
                btn.border = kenarlik_yap(1.5, RENK_ANA if secili else "#CFD8DC")
                btn.content.controls[0].color = RENK_BEYAZ if secili else "#455A64"
                btn.content.controls[1].color = RENK_BEYAZ if secili else "#263238"
            aktif_icerik_kutusu.content = ft.Column([sekme_icerikleri[aktif_sekme_idx]], scroll=SCROLL_AUTO, expand=True)
            page.update()

        for idx, (baslik, ikon) in enumerate(sekme_tanimlari):
            secili_mi = idx == 0
            buton_kutu = ft.Container(
                padding=ic_bosluk_simetrik(14, 10),
                border_radius=12,
                bgcolor=RENK_ANA if secili_mi else RENK_BEYAZ,
                border=kenarlik_yap(1.5, RENK_ANA if secili_mi else "#CFD8DC"),
                on_click=lambda _, hedef_idx=idx: sekme_degistir(hedef_idx),
                content=ft.Row([
                    ft.Icon(ikon, size=18, color=RENK_BEYAZ if secili_mi else "#455A64"),
                    ft.Text(baslik, size=13, weight=FONT_BOLD, color=RENK_BEYAZ if secili_mi else "#263238"),
                ], spacing=6),
            )
            sekme_butonlari.append(buton_kutu)

        sekme_cubugu = ft.Container(
            padding=ic_bosluk_simetrik(4, 4),
            content=ft.Row(sekme_butonlari, wrap=True, spacing=8),
        )

        # ==========================================
        # TÜM EKRANI YENİLEME
        # ==========================================
        def tum_ekrani_yenile():
            ozet_sekmesini_guncelle()
            ogun_listesini_guncelle()
            aktivite_sekmesini_guncelle()
            favorileri_yukle()
            profil_vki_kutusunu_guncelle()
            page.update()

        ust_tarih_bari = ft.Container(
            padding=ic_bosluk_simetrik(18, 12),
            border_radius=14,
            gradient=ft.LinearGradient(
                begin=ALIGN_CENTER_LEFT,
                end=ALIGN_CENTER_RIGHT,
                colors=["#00695C", "#00897B", "#26A69A"],
            ),
            shadow=ft.BoxShadow(blur_radius=10, color="#22000000", offset=ft.Offset(0, 4)),
            content=ft.Row([
                ft.Row([
                    ft.Icon(IKON_SETI.HEALTH_AND_SAFETY_ROUNDED, color=RENK_BEYAZ, size=30),
                    ft.Column([
                        ft.Text("FiTrack", size=20, weight=FONT_BOLD, color=RENK_BEYAZ),
                        ft.Text("DSÖ (WHO) Referanslı Kişisel Sağlık & Beslenme Sistemi", size=11, color="#E0F2F1"),
                    ], spacing=0),
                ]),
                ft.Row([
                    ft.Container(
                        padding=ic_bosluk_simetrik(12, 6),
                        border_radius=20,
                        bgcolor="#33FFFFFF",
                        content=ft.Row([
                            ft.Icon(IKON_SETI.CALENDAR_MONTH, color=RENK_BEYAZ, size=18),
                            tarih_gosterge,
                        ]),
                    ),
                    buton_yap(
                        "Tarih Seç",
                        ikon=IKON_SETI.EDIT_CALENDAR,
                        bgcolor=RENK_BEYAZ,
                        color=RENK_ANA_KOYU,
                        on_click=tarih_sec_ac,
                    ),
                    cerceveli_buton_yap(
                        "Bugün",
                        style=ft.ButtonStyle(color=RENK_BEYAZ, side=ft.BorderSide(1.5, RENK_BEYAZ)),
                        on_click=bugune_don,
                        kenar_renk=RENK_BEYAZ,
                        yazi_renk=RENK_BEYAZ,
                    ),
                ], wrap=True),
            ], alignment=MAIN_SPACE_BETWEEN, wrap=True),
        )

        page.add(ust_tarih_bari, sekme_cubugu, aktif_icerik_kutusu)
        tum_ekrani_yenile()

    except Exception:
        page.clean()
        page.add(
            ft.Container(
                padding=20,
                bgcolor="#FFEBEE",
                content=ft.Column([
                    ft.Text("Uygulama Başlatma Hatası:", size=18, weight=FONT_BOLD, color="#C62828"),
                    ft.Text(traceback.format_exc(), selectable=True, size=12, color="#263238"),
                ], scroll=SCROLL_AUTO),
            )
        )
        page.update()


if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)
    else:
        ft.app(target=main)