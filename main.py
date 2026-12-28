import datetime
import inspect
import json
import os
import re
import sqlite3
import threading
import traceback
import urllib.request
import flet as ft
from fpdf import FPDF


# ==========================================
# OTOMATİK YENİ UYGULAMA SİMGESİ (.ICO) ÜRETİCİ
# ==========================================
def uygulama_ikonu_olustur(dosya_adi: str = "fitrack_yeni.ico") -> str:
    """Yeşil-turkuaz zemin üzerinde turuncu kalori alevi ve beyaz sağlık artısı içeren .ico üretir."""
    yol = os.path.abspath(dosya_adi)
    try:
        from PIL import Image, ImageDraw

        boyut = 256
        img = Image.new("RGBA", (boyut, boyut), (0, 0, 0, 0))
        ciz = ImageDraw.Draw(img)

        ciz.ellipse((10, 10, 246, 246), fill="#00897B", outline="#E0F2F1", width=8)
        ciz.ellipse((26, 26, 230, 230), fill="#00695C")

        alev_dis = [
            (128, 44), (168, 92), (186, 134), (176, 178),
            (148, 204), (108, 204), (80, 178), (70, 134), (88, 92)
        ]
        ciz.polygon(alev_dis, fill="#FF6D00")
        ciz.ellipse((74, 114, 182, 206), fill="#FF6D00")
        ciz.ellipse((94, 132, 162, 198), fill="#FFB300")

        ciz.rounded_rectangle((120, 142, 136, 188), radius=4, fill="#FFFFFF")
        ciz.rounded_rectangle((105, 157, 151, 173), radius=4, fill="#FFFFFF")

        img.save(yol, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    except Exception:
        pass
    return yol


# ==========================================
# SESLİ ASİSTAN & GELİŞMİŞ BARKOD OKUYUCU (FOTOĞRAF + CANLI KAMERA)
# ==========================================
def sesli_uyari_soyle(mesaj: str):
    """Uygulama arayüzünü dondurmadan arka planda sesli uyarı verir."""
    def _konus():
        try:
            import pyttsx3
            motor = pyttsx3.init()
            motor.setProperty("rate", 165)
            for ses in motor.getProperty("voices"):
                ad_ve_id = f"{ses.name} {ses.id}".lower()
                if "turkish" in ad_ve_id or "tr" in ad_ve_id or "tolga" in ad_ve_id or "yelda" in ad_ve_id:
                    motor.setProperty("voice", ses.id)
                    break
            motor.say(mesaj)
            motor.runAndWait()
            motor.stop()
        except Exception:
            try:
                import winsound
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            except Exception:
                pass

    threading.Thread(target=_konus, daemon=True).start()


def goruntuden_barkod_coz_cv(goruntu) -> str:
    """OpenCV ve varsa pyzbar kullanarak tek bir BGR karesinden barkod numarasını çözer."""
    if goruntu is None:
        return ""

    # 1) Varsa pyzbar ile hızlı ve yüksek toleranslı okuma
    try:
        from pyzbar.pyzbar import decode as pyzbar_decode
        for obj in pyzbar_decode(goruntu):
            kod = obj.data.decode("utf-8", errors="ignore").strip()
            if kod:
                return kod
    except Exception:
        pass

    # 2) OpenCV BarcodeDetector (normal, gri tonlama, kontrastlı ve döndürülmüş)
    try:
        import cv2
        dedektor = cv2.barcode.BarcodeDetector()
        gri = cv2.cvtColor(goruntu, cv2.COLOR_BGR2GRAY)
        kontrast = cv2.equalizeHist(gri)

        adaylar = [
            goruntu,
            gri,
            kontrast,
            cv2.rotate(gri, cv2.ROTATE_90_CLOCKWISE),
            cv2.rotate(gri, cv2.ROTATE_90_COUNTERCLOCKWISE),
        ]
        for img_test in adaylar:
            sonuc = dedektor.detectAndDecode(img_test)
            decoded_info = sonuc[1] if len(sonuc) == 4 else sonuc[0]
            if decoded_info:
                for kod in decoded_info:
                    temiz_kod = str(kod).strip()
                    if temiz_kod:
                        return temiz_kod
    except Exception:
        pass

    return ""


def fotograftan_barkod_oku(dosya_yolu: str):
    """Seçilen fotoğraftaki barkod çizgilerini tarayıp barkod numarasını döndürür."""
    try:
        import cv2
        import numpy as np

        veri = np.fromfile(dosya_yolu, dtype=np.uint8)
        goruntu = cv2.imdecode(veri, cv2.IMREAD_COLOR)
        if goruntu is None:
            return {"basarili": False, "hata": "Görsel dosyası okunamadı."}

        kod = goruntuden_barkod_coz_cv(goruntu)
        if kod:
            return {"basarili": True, "barkod": kod}

        return {"basarili": False, "hata": "Fotoğrafta net bir barkod algılanamadı. Barkodun düz ve net göründüğü bir fotoğraf seçin."}
    except ImportError:
        return {"basarili": False, "hata": "OpenCV yüklü değil. Terminalde 'pip install opencv-python' çalıştırın."}
    except Exception as ex:
        return {"basarili": False, "hata": f"Barkod tarama hatası: {ex}"}


def canli_kameradan_barkod_tara(on_bulundu, on_durum, durdur_olayi: threading.Event):
    """Bilgisayar/cihaz kamerasını açıp canlı olarak barkod okur; barkod yakalanınca pencereyi kapatır."""
    try:
        import cv2
    except ImportError:
        on_durum("kamera_yok", "Canlı kamera için OpenCV gerekli. Fotoğraf/Kamera seçici açılıyor...")
        return

    cap = cv2.VideoCapture(0)
    if not cap or not cap.isOpened():
        on_durum("kamera_yok", "Doğrudan kamera akışı açılamadı. Telefon kamerası / galeri seçici açılıyor...")
        return

    on_durum("aktif", "📷 Kamera açık! Barkodu kameraya yaklaştırın (Çıkmak için ESC veya Q tuşuna basın)...")
    bulunan_kod = ""

    try:
        while not durdur_olayi.is_set():
            ok, kare = cap.read()
            if not ok or kare is None:
                break

            kod = goruntuden_barkod_coz_cv(kare)
            if kod:
                bulunan_kod = kod
                break

            # Ekranda kullanıcıya rehber çerçeve çiz
            h, w = kare.shape[:2]
            x1, y1 = int(w * 0.15), int(h * 0.30)
            x2, y2 = int(w * 0.85), int(h * 0.70)
            cv2.rectangle(kare, (x1, y1), (x2, y2), (0, 200, 150), 3)
            cv2.putText(kare, "Barkodu cerceve icine hizalayin (ESC: Kapat)", (x1, max(25, y1 - 12)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 230, 180), 2)

            try:
                cv2.imshow("FiTrack - Canli Barkod Okuyucu", kare)
                tus = cv2.waitKey(1) & 0xFF
                if tus in (27, ord("q"), ord("Q")):
                    break
            except Exception:
                # Headless / mobil ortamda cv2.imshow yoksa arka planda yakalamaya devam et
                pass
    finally:
        cap.release()
        try:
            cv2.destroyAllWindows()
        except Exception:
            pass

    if bulunan_kod:
        on_bulundu(bulunan_kod)
    else:
        on_durum("iptal", "Kamera taraması kapatıldı.")


def masaustu_dosya_sec_dialog() -> str:
    """Masaüstü ortamlarında yedek dosya seçici açar."""
    try:
        import tkinter as tk
        from tkinter import filedialog

        kok = tk.Tk()
        kok.withdraw()
        kok.attributes("-topmost", True)
        secilen = filedialog.askopenfilename(
            title="Barkod Fotoğrafı Seçin",
            filetypes=[("Görsel Dosyaları", "*.jpg *.jpeg *.png *.bmp *.webp"), ("Tüm Dosyalar", "*.*")],
        )
        kok.destroy()
        return secilen or ""
    except Exception:
        return ""


# ==========================================
# FLET SÜRÜM UYUMLULUK KATMANI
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

SCROLL_AUTO = guvenli_enum(["ScrollMode"], "AUTO", "auto")
THEME_LIGHT = guvenli_enum(["ThemeMode"], "LIGHT", "light")
FONT_BOLD = guvenli_enum(["FontWeight"], "BOLD", "bold")
FONT_W600 = guvenli_enum(["FontWeight"], "W_600", "w600")
MAIN_SPACE_BETWEEN = guvenli_enum(["MainAxisAlignment"], "SPACE_BETWEEN", "spaceBetween")
MAIN_CENTER = guvenli_enum(["MainAxisAlignment"], "CENTER", "center")
CROSS_CENTER = guvenli_enum(["CrossAxisAlignment"], "CENTER", "center")
KB_NUMBER = guvenli_enum(["KeyboardType"], "NUMBER", "number")


def zarif_input(label: str, value: str = "", width=None, expand=False, keyboard_type=None, hint_text=None, prefix_icon=None, on_change=None, on_submit=None):
    tf = ft.TextField(
        label=label, value=value, width=width, expand=expand,
        keyboard_type=keyboard_type, hint_text=hint_text,
        prefix_icon=prefix_icon,
        bgcolor=RENK_BEYAZ, dense=True, text_size=13,
        label_style=ft.TextStyle(size=11, color="#546E7A"),
        hint_style=ft.TextStyle(size=12, color="#90A4AE"),
        border_radius=10, border_color="#CFD8DC", focused_border_color="#00897B",
        content_padding=ic_bosluk_simetrik(10, 9),
    )
    if on_change is not None:
        tf.on_change = on_change
    if on_submit is not None:
        tf.on_submit = on_submit
    return tf


def zarif_dropdown(label: str, options: list, value=None, width=None, expand=False, on_change=None):
    dd = ft.Dropdown(
        label=label, value=value, options=options, width=width, expand=expand,
        bgcolor=RENK_BEYAZ, dense=True, text_size=13,
        label_style=ft.TextStyle(size=11, color="#546E7A"),
        border_radius=10, border_color="#CFD8DC", focused_border_color="#00897B",
        content_padding=ic_bosluk_simetrik(10, 8),
    )
    if on_change is not None:
        if hasattr(dd, "on_select"):
            dd.on_select = on_change
        if hasattr(dd, "on_change"):
            dd.on_change = on_change
    return dd


def buton_yap(metin: str, ikon=None, bgcolor: str = "#00897B", color: str = "#FFFFFF", height=None, on_click=None):
    icerik = []
    if ikon is not None:
        icerik.append(ft.Icon(ikon, color=color, size=16))
    icerik.append(ft.Text(metin, color=color, weight=FONT_BOLD, size=12))
    return ft.Container(
        padding=ic_bosluk_simetrik(13, 8), height=height, border_radius=10,
        bgcolor=bgcolor, alignment=ALIGN_CENTER, on_click=on_click,
        shadow=ft.BoxShadow(blur_radius=4, color="#1A000000", offset=ft.Offset(0, 2)),
        content=ft.Row(icerik, tight=True, spacing=5, alignment=MAIN_CENTER),
    )


def cerceveli_buton_yap(metin: str, ikon=None, height=None, on_click=None, kenar_renk: str = "#00897B", yazi_renk: str = "#00897B"):
    icerik = []
    if ikon is not None:
        icerik.append(ft.Icon(ikon, color=yazi_renk, size=16))
    icerik.append(ft.Text(metin, color=yazi_renk, weight=FONT_BOLD, size=12))
    return ft.Container(
        padding=ic_bosluk_simetrik(12, 8), height=height, border_radius=10,
        bgcolor="transparent", border=kenarlik_yap(1.3, kenar_renk),
        alignment=ALIGN_CENTER, on_click=on_click,
        content=ft.Row(icerik, tight=True, spacing=5, alignment=MAIN_CENTER),
    )


def metin_buton_yap(metin: str, on_click=None, renk: str = "#455A64"):
    return ft.Container(
        padding=ic_bosluk_simetrik(10, 7), border_radius=8, on_click=on_click,
        content=ft.Text(metin, color=renk, weight=FONT_BOLD, size=12),
    )


DB_NAME = "who_fitrack.db"
RENK_ARKA_PLAN = "#F4F7FA"
RENK_ANA = "#00897B"
RENK_ANA_KOYU = "#005B4F"
RENK_PROTEIN = "#5E35B1"
RENK_KARB = "#FB8C00"
RENK_YAG = "#2E7D32"
RENK_SEKER = "#E53935"
RENK_SODYUM = "#00ACC1"
RENK_SU = "#039BE5"


# ==========================================
# 1. VERİTABANI & DSÖ ANALİZ HESAPLAMALARI
# ==========================================
def veritabani_hazirla():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS profil (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        ad TEXT, yas INTEGER, cinsiyet TEXT, boy_cm REAL, kilo_kg REAL, aktivite_katsayi REAL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS ogunler (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tarih TEXT NOT NULL, ogun_tipi TEXT NOT NULL, besin_adi TEXT NOT NULL,
        kalori REAL DEFAULT 0, protein REAL DEFAULT 0, karbonhidrat REAL DEFAULT 0,
        yag REAL DEFAULT 0, seker REAL DEFAULT 0, sodyum_mg REAL DEFAULT 0)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS gunluk_aktivite (
        tarih TEXT PRIMARY KEY, su_ml INTEGER DEFAULT 0,
        egzersiz_dk INTEGER DEFAULT 0, yakilan_kalori REAL DEFAULT 0, egzersiz_notu TEXT DEFAULT '')""")
    cur.execute("""CREATE TABLE IF NOT EXISTS favoriler (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ad TEXT NOT NULL, varsayilan_ogun TEXT NOT NULL,
        kalori REAL DEFAULT 0, protein REAL DEFAULT 0, karbonhidrat REAL DEFAULT 0,
        yag REAL DEFAULT 0, seker REAL DEFAULT 0, sodyum_mg REAL DEFAULT 0, icerik_ozeti TEXT DEFAULT '')""")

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
        cur.execute("INSERT INTO profil VALUES (1, 'Kullanıcı', 22, 'Kadın', 165, 65, 1.375)")
    conn.commit()
    conn.close()


def dso_vki_analizi(boy_cm: float, kilo_kg: float):
    boy_m = max(boy_cm / 100.0, 0.5)
    vki = round(kilo_kg / (boy_m ** 2), 1)
    ideal_min = round(18.5 * (boy_m ** 2), 1)
    ideal_max = round(24.9 * (boy_m ** 2), 1)
    aralik = f"{ideal_min} - {ideal_max} kg"

    if vki < 18.5:
        return {"vki": vki, "kategori": "Zayıf (Düşük Kilolu)", "renk": "#0288D1", "arka_renk": "#E1F5FE",
                "kalori_fark": 300, "ideal_aralik": aralik,
                "yorum": f"DSÖ sınırına (18.5-24.9) göre zayıf aralıktasınız. Sağlıklı artış için +300 kcal önerilir. İdeal: {aralik}."}
    elif vki < 25.0:
        return {"vki": vki, "kategori": "Normal Kilolu (DSÖ Sağlıklı Aralık)", "renk": "#2E7D32", "arka_renk": "#E8F5E9",
                "kalori_fark": 0, "ideal_aralik": aralik,
                "yorum": f"Tebrikler! DSÖ normal VKİ aralığındasınız (18.5-24.9). Mevcut dengenizi koruyun. İdeal: {aralik}."}
    elif vki < 30.0:
        return {"vki": vki, "kategori": "Fazla Kilolu (Pre-Obezite)", "renk": "#EF6C00", "arka_renk": "#FFF3E0",
                "kalori_fark": -400, "ideal_aralik": aralik,
                "yorum": f"DSÖ sınırına (25.0-29.9) göre pre-obezite aralığındasınız. Günlük -400 kcal açık ve haftada 150 dk yürüyüş önerilir. İdeal: {aralik}."}
    elif vki < 35.0:
        return {"vki": vki, "kategori": "1. Derece Obezite (DSÖ Sınıf I)", "renk": "#D84315", "arka_renk": "#FBE9E7",
                "kalori_fark": -500, "ideal_aralik": aralik,
                "yorum": f"DSÖ 1. Derece Obezite sınırındasınız. Günlük -500 kcal açık, şeker (<%5) ve sodyum (<2000 mg) kontrolü önerilir. İdeal: {aralik}."}
    elif vki < 40.0:
        return {"vki": vki, "kategori": "2. Derece Obezite (DSÖ Sınıf II)", "renk": "#C62828", "arka_renk": "#FFEBEE",
                "kalori_fark": -600, "ideal_aralik": aralik,
                "yorum": f"DSÖ 2. Derece Obezite sınırındasınız. Uzman eşliğinde -600 kcal dengeli plan önerilir. İdeal: {aralik}."}
    else:
        return {"vki": vki, "kategori": "3. Derece Obezite (Sınıf III)", "renk": "#8E0000", "arka_renk": "#FFCDD2",
                "kalori_fark": -700, "ideal_aralik": aralik,
                "yorum": f"DSÖ 3. Derece Obezite (≥40) sınırındasınız. Klinik takip önerilir. İdeal: {aralik}."}


def who_hedefleri_hesapla():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT ad, yas, cinsiyet, boy_cm, kilo_kg, aktivite_katsayi FROM profil WHERE id = 1")
    ad, yas, cinsiyet, boy, kilo, katsayi = cur.fetchone()
    conn.close()

    vki_bilgi = dso_vki_analizi(boy, kilo)
    bmr = (10 * kilo) + (6.25 * boy) - (5 * yas) + (5 if cinsiyet == "Erkek" else -161)
    idame_kalori = round(bmr * katsayi)
    gunluk_kalori = max(1200, idame_kalori + vki_bilgi["kalori_fark"])

    return {
        "ad": ad, "yas": yas, "cinsiyet": cinsiyet, "boy_cm": boy, "kilo_kg": kilo,
        "aktivite_katsayi": katsayi, "bmr": round(bmr), "idame_kalori": idame_kalori,
        "kalori": gunluk_kalori,
        "protein": round(max(kilo * 0.83, (gunluk_kalori * 0.15) / 4), 1),
        "karbonhidrat": round((gunluk_kalori * 0.55) / 4, 1),
        "yag": round((gunluk_kalori * 0.30) / 9, 1),
        "seker_sinir": round((gunluk_kalori * 0.10) / 4, 1),
        "sodyum_sinir": 2000,
        "su_ml": round(kilo * 35),
        "vki_bilgi": vki_bilgi,
    }


def gunluk_toplam_kalori_getir(tarih_str: str) -> float:
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(SUM(kalori), 0) FROM ogunler WHERE tarih = ?", (tarih_str,))
    toplam = float(cur.fetchone()[0] or 0)
    conn.close()
    return round(toplam, 1)


def trafik_isigi_analizi(kalori: float, yag: float, seker: float, sodyum_mg: float):
    uyarilar, kirmizi, sari = [], 0, 0
    if sodyum_mg >= 700:
        kirmizi += 1; uyarilar.append("Yüksek Sodyum")
    elif sodyum_mg >= 350:
        sari += 1; uyarilar.append("Orta Sodyum")

    if seker >= 15:
        kirmizi += 1; uyarilar.append("Yüksek Şeker")
    elif seker >= 7:
        sari += 1; uyarilar.append("Orta Şeker")

    if yag >= 20:
        kirmizi += 1; uyarilar.append("Yüksek Yağ")
    elif yag >= 10:
        sari += 1; uyarilar.append("Orta Yağ")

    if kirmizi > 0:
        return {"etiket": f"🔴 Kırmızı ({', '.join(uyarilar)})", "bg": "#FFEBEE", "fg": "#C62828"}
    elif sari > 0:
        return {"etiket": f"🟡 Sarı ({', '.join(uyarilar)})", "bg": "#FFF8E1", "fg": "#EF6C00"}
    return {"etiket": "🟢 Yeşil (DSÖ Dengeli)", "bg": "#E8F5E9", "fg": "#2E7D32"}


def gunluk_dso_skoru_hesapla(top_kal: float, top_prot: float, top_seker: float, top_sodyum: float, su_ml: int, hedef: dict):
    if top_kal == 0 and su_ml == 0:
        return {"puan": 0, "durum": "Veri Bekleniyor", "renk": "#607D8B", "arka": "#ECEFF1",
                "aciklama": "Bugün henüz öğün veya su kaydı girilmedi."}

    puan = 0
    if top_kal > 0:
        sapma = abs(top_kal - hedef["kalori"]) / max(hedef["kalori"], 1)
        puan += 30 if sapma <= 0.12 else (20 if sapma <= 0.25 else 10)
    puan += round(min(top_prot / max(hedef["protein"], 1), 1.0) * 20)
    puan += 20 if top_seker <= hedef["seker_sinir"] else (10 if top_seker <= hedef["seker_sinir"] * 1.3 else 0)
    puan += 15 if top_sodyum <= hedef["sodyum_sinir"] else (7 if top_sodyum <= 2600 else 0)
    puan += round(min(su_ml / max(hedef["su_ml"], 1), 1.0) * 15)
    puan = min(100, max(0, puan))

    if puan >= 80:
        return {"puan": puan, "durum": "Mükemmel DSÖ Uyumu", "renk": "#2E7D32", "arka": "#E8F5E9",
                "aciklama": "Enerji, makro, düşük şeker/sodyum ve su hedefleriniz DSÖ standartlarıyla tam uyumlu."}
    elif puan >= 55:
        return {"puan": puan, "durum": "İyi / Geliştirilebilir", "renk": "#EF6C00", "arka": "#FFF3E0",
                "aciklama": "Genel dengeniz iyi; eksik protein veya su hedefini tamamlayarak 80 üzerine çıkabilirsiniz."}
    return {"puan": puan, "durum": "Dikkat Gerektiriyor", "renk": "#C62828", "arka": "#FFEBEE",
            "aciklama": "Kalori dengesi, aşırı şeker/sodyum veya düşük su tüketimi nedeniyle skor düşük."}


def gunluk_seri_hesapla():
    hedef = who_hedefleri_hesapla()
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    bugun = datetime.date.today()
    seri = 0

    for gun_farki in range(0, 60):
        kontrol_tarih = bugun - datetime.timedelta(days=gun_farki)
        t_str = kontrol_tarih.strftime("%Y-%m-%d")
        cur.execute("SELECT COALESCE(SUM(kalori),0), COALESCE(SUM(protein),0), COALESCE(SUM(seker),0), COALESCE(SUM(sodyum_mg),0) FROM ogunler WHERE tarih = ?", (t_str,))
        kal, prot, sek, sod = cur.fetchone()
        cur.execute("SELECT COALESCE(su_ml, 0) FROM gunluk_aktivite WHERE tarih = ?", (t_str,))
        row = cur.fetchone()
        su = row[0] if row else 0

        if kal == 0 and su == 0:
            if gun_farki == 0:
                continue
            break

        skor = gunluk_dso_skoru_hesapla(kal, prot, sek, sod, su, hedef)["puan"]
        if skor >= 55:
            seri += 1
        else:
            if gun_farki == 0:
                continue
            break

    conn.close()
    if seri >= 7:
        return {"seri": seri, "unvan": "Efsanevi DSÖ Disiplini", "renk": "#D84315"}
    elif seri >= 3:
        return {"seri": seri, "unvan": "Harika İvme", "renk": "#EF6C00"}
    elif seri >= 1:
        return {"seri": seri, "unvan": "Seri Başladı", "renk": "#2E7D32"}
    return {"seri": seri, "unvan": "Yeni Seri Başlat", "renk": "#546E7A"}


# ==========================================
# 2. TÜRK & DÜNYA MUTFAĞI BESİN VERİTABANI (140 ÇEŞİT)
# ==========================================
HAZIR_BESINLER = {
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
    "[Türk Çorba] Kırmızı Mercimek Çorbası (1 kase - 250ml)": (135, 7.8, 20.0, 2.6, 1.5, 390),
    "[Türk Çorba] Ezogelin Çorbası (1 kase - 250ml)": (145, 7.2, 22.5, 3.0, 2.0, 420),
    "[Türk Çorba] Tarhana Çorbası (1 kase - 250ml)": (150, 5.5, 23.0, 3.8, 2.2, 460),
    "[Türk Çorba] Yayla Çorbası (1 kase - 250ml)": (140, 6.0, 17.5, 5.0, 3.0, 370),
    "[Türk Çorba] Tavuk Suyu / Şehriye Çorbası (1 kase)": (125, 8.5, 14.0, 3.8, 1.0, 440),
    "[Türk Çorba] İşkembe / Kelle Paça Çorbası (1 kase)": (260, 22.0, 6.0, 16.5, 0.5, 620),
    "[Türk Çorba] Domates Çorbası (1 kase)": (115, 2.8, 16.5, 4.2, 5.5, 410),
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
    "[Pilav & Makarna] Tereyağlı Pirinç Pilavı (1 porsiyon - 150g)": (245, 4.2, 41.0, 7.0, 0.4, 340),
    "[Pilav & Makarna] Bulgur Pilavı (1 porsiyon - 150g)": (185, 5.5, 35.0, 2.5, 0.8, 260),
    "[Pilav & Makarna] Sade Haşlanmış Makarna (1 tabak - 180g)": (230, 8.0, 45.0, 1.5, 1.0, 180),
    "[Pilav & Makarna] Soslu / Kıymalı Makarna (1 tabak)": (360, 16.0, 46.0, 12.0, 3.5, 480),
    "[Salata] Çoban Salata (Zeytinyağlı - 1 kase)": (110, 1.8, 8.5, 7.5, 4.5, 140),
    "[Salata] Mevsim Salata (1 kase)": (95, 1.5, 7.0, 7.0, 3.0, 90),
    "[Salata] Cacık (1 kase - 200g)": (95, 5.2, 7.5, 4.8, 6.5, 210),
    "[Salata] Ev Yapımı Yoğurt (1 kase - 150g)": (92, 5.3, 7.0, 4.8, 7.0, 70),
    "[Salata] Humus (3 yemek kaşığı - 90g)": (160, 6.5, 14.0, 9.0, 0.8, 290),
    "[Türk Tatlı] Fıstıklı Baklava (2 dilim - 90g)": (390, 6.5, 46.0, 20.0, 28.0, 140),
    "[Türk Tatlı] Künefe (1 porsiyon - 160g)": (520, 11.0, 62.0, 25.5, 36.0, 290),
    "[Türk Tatlı] Fırın Sütlaç (1 kase - 200g)": (285, 6.8, 48.0, 7.2, 29.0, 95),
    "[Türk Tatlı] Kazandibi / Tavukgöğsü (1 porsiyon)": (260, 6.2, 44.0, 6.5, 27.0, 110),
    "[Türk Tatlı] Güllaç (1 dilim - 150g)": (245, 5.8, 41.0, 6.2, 25.0, 65),
    "[Türk Tatlı] Trileçe (1 dilim - 140g)": (330, 6.5, 47.0, 12.5, 31.0, 130),
    "[Türk Tatlı] Aşure (1 kase - 220g)": (320, 6.5, 62.0, 5.0, 32.0, 45),
    "[Türk Tatlı] İrmik Helvası (1 porsiyon - 120g)": (370, 5.2, 52.0, 15.5, 28.0, 85),
    "[Türk Tatlı] Lokma / Tulumba Tatlısı (3 adet)": (290, 3.2, 45.0, 11.0, 26.0, 120),
    "[İtalyan] Margherita Pizza (2 dilim - 220g)": (540, 22.0, 64.0, 21.0, 6.0, 980),
    "[İtalyan] Karışık / Pepperoni Pizza (2 dilim - 240g)": (640, 27.0, 65.0, 29.0, 6.5, 1240),
    "[İtalyan] Spaghetti Bolognese (1 tabak - 320g)": (490, 24.0, 58.0, 17.5, 7.0, 720),
    "[İtalyan] Fettuccine Alfredo (Kremalı Tavuklu - 320g)": (620, 29.0, 56.0, 31.0, 4.5, 840),
    "[İtalyan] Penne Arrabbiata (1 tabak - 300g)": (390, 12.0, 64.0, 9.5, 6.5, 610),
    "[İtalyan] Kıymalı Lazanya (1 dilim - 260g)": (460, 24.0, 36.0, 24.0, 6.0, 790),
    "[İtalyan] Mantarlı Risotto (1 porsiyon - 280g)": (420, 11.0, 58.0, 15.5, 2.5, 680),
    "[İtalyan] Tiramisu (1 dilim - 130g)": (360, 6.0, 38.0, 20.5, 24.0, 95),
    "[Asya] Sushi - California Roll (6 parça - 180g)": (265, 9.5, 38.0, 8.0, 5.5, 580),
    "[Asya] Sushi - Somon Nigiri / Maki (6 parça)": (290, 16.0, 40.0, 6.5, 4.5, 520),
    "[Asya] Sebzeli / Tavuklu Noodle (1 porsiyon - 300g)": (430, 19.0, 56.0, 14.0, 6.5, 940),
    "[Asya] Ramen Çorbası (Etli/Tavuklu - 1 büyük kase)": (480, 24.0, 54.0, 18.0, 4.0, 1350),
    "[Asya] Tatlı Ekşi Soslu Tavuk (1 porsiyon - 250g)": (410, 24.0, 44.0, 15.0, 22.0, 780),
    "[Asya] Buharda Basmati / Yasemin Pilavı (1 kase)": (205, 4.2, 45.0, 0.5, 0.1, 10),
    "[Asya] Pad Thai (Karidesli / Tavuklu - 300g)": (470, 22.0, 58.0, 16.5, 11.0, 890),
    "[Asya] Kimchi / Edamame (1 kase - 120g)": (110, 9.5, 9.0, 4.0, 2.0, 380),
    "[Amerikan] Klasik Cheeseburger (1 adet - 220g)": (530, 28.0, 42.0, 27.5, 7.5, 960),
    "[Amerikan] Tavuk Burger (1 adet - 200g)": (450, 23.0, 44.0, 20.0, 6.0, 840),
    "[Amerikan] Patates Kızartması (Orta Boy - 115g)": (340, 4.0, 43.0, 16.5, 0.4, 290),
    "[Amerikan] Çıtır Tavuk Nugget (6 adet - 110g)": (290, 16.0, 18.0, 17.0, 0.5, 580),
    "[Amerikan] Hot Dog / Sosisli Sandviç (1 adet)": (360, 14.0, 34.0, 18.5, 5.0, 790),
    "[Amerikan] Pankek & Akçaağaç Şurubu (3 adet)": (380, 8.5, 62.0, 10.5, 24.0, 420),
    "[Amerikan] Cheesecake (1 dilim - 130g)": (410, 7.0, 36.0, 26.5, 25.0, 230),
    "[Amerikan] Çikolatalı Brownie (1 dilim - 80g)": (340, 4.5, 42.0, 17.5, 28.0, 150),
    "[Amerikan] Donut (Çikolatalı / Glazürlü - 1 adet)": (270, 3.5, 33.0, 14.0, 16.0, 240),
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
# OTOMATİK METİNDEN KALORİ & MAKRO ÇÖZÜMLEYİCİ
# ==========================================
def _tek_parca_besin_coz(parca: str):
    temiz = parca.strip().lower()
    if not temiz:
        return None

    carpan = 1.0
    sayi_eslesme = re.search(r"(\d+(?:[.,]\d+)?)", temiz)
    if sayi_eslesme:
        try:
            bulunan_sayi = float(sayi_eslesme.group(1).replace(",", "."))
            if "gr" in temiz or "gram" in temiz or (len(sayi_eslesme.group(1)) >= 2 and bulunan_sayi >= 25):
                carpan = round(bulunan_sayi / 100.0, 2)
            elif 0.1 <= bulunan_sayi <= 20:
                carpan = bulunan_sayi
        except Exception:
            pass

    yasakli_kelimeler = {
        "adet", "dilim", "kase", "porsiyon", "tabak", "bardak", "gram", "gr",
        "yemek", "kasigi", "kaşığı", "tatli", "tatlı", "orta", "boy", "buyuk", "büyük", "kucuk", "küçük"
    }
    temiz_kelimeler = [
        k for k in re.findall(r"[a-zçğıöşü]+", temiz)
        if len(k) >= 3 and k not in yasakli_kelimeler
    ]

    en_iyi_anahtar = None
    en_yuksek_skor = 0

    for anahtar in HAZIR_BESINLER.keys():
        temiz_anahtar = anahtar.split("] ")[-1].split("(")[0].strip().lower()
        skor = 0
        if temiz_anahtar in temiz:
            skor += 6
        for w in temiz_kelimeler:
            if w in temiz_anahtar:
                skor += 3
        if skor > en_yuksek_skor:
            en_yuksek_skor = skor
            en_iyi_anahtar = anahtar

    if en_iyi_anahtar and en_yuksek_skor > 0:
        kal, prot, karb, yag, sek, sod = HAZIR_BESINLER[en_iyi_anahtar]
        kisa_ad = en_iyi_anahtar.split("] ")[-1].split("(")[0].strip()
        return {
            "eslesti": True,
            "eslesen_ad": kisa_ad,
            "kalori": round(kal * carpan, 1),
            "protein": round(prot * carpan, 1),
            "karb": round(karb * carpan, 1),
            "yag": round(yag * carpan, 1),
            "seker": round(sek * carpan, 1),
            "sodyum": round(sod * carpan, 1),
        }

    if any(k in temiz for k in ("tatlı", "tatli", "pasta", "kek", "çikolata", "cikolata", "kurabiye", "helva", "dondurma", "baklava", "künefe")):
        baz = (320, 4.5, 44.0, 14.0, 24.0, 110)
    elif any(k in temiz for k in ("salata", "sebze", "haşlama", "haslama", "brokoli", "kabak", "ıspanak", "ispanak", "domates", "salatalık")):
        baz = (90, 3.0, 10.0, 4.5, 3.0, 160)
    elif any(k in temiz for k in ("tavuk", "et", "köfte", "kofte", "balık", "balik", "kebap", "biftek", "ciğer", "ciger", "sucuk", "pastırma", "yumurta")):
        baz = (280, 24.0, 4.0, 18.0, 0.8, 440)
    elif any(k in temiz for k in ("çorba", "corba")):
        baz = (140, 6.5, 19.0, 4.0, 2.0, 410)
    elif any(k in temiz for k in ("pilav", "makarna", "börek", "borek", "ekmek", "sandviç", "sandvic", "tost", "poğaça", "pogaca", "simit")):
        baz = (260, 8.0, 40.0, 8.0, 2.0, 390)
    elif any(k in temiz for k in ("meyve", "muz", "elma", "armut", "üzüm", "uzum", "kiraz", "şeftali", "seftali", "çilek", "cilek", "portakal")):
        baz = (85, 1.0, 21.0, 0.3, 14.0, 2)
    elif any(k in temiz for k in ("kahve", "çay", "cay", "su", "soda", "maden suyu")):
        baz = (10, 0.3, 1.5, 0.2, 0.5, 10)
    else:
        baz = (210, 8.5, 25.0, 8.0, 3.0, 290)

    return {
        "eslesti": False,
        "eslesen_ad": parca.strip(),
        "kalori": round(baz[0] * carpan, 1),
        "protein": round(baz[1] * carpan, 1),
        "karb": round(baz[2] * carpan, 1),
        "yag": round(baz[3] * carpan, 1),
        "seker": round(baz[4] * carpan, 1),
        "sodyum": round(baz[5] * carpan, 1),
    }


def metinden_besin_hesapla(metin: str, varsayilan_carpan: float = 1.0):
    ham = (metin or "").strip()
    if not ham:
        return None

    parcalar = [p.strip() for p in re.split(r",|\+|&|\bve\b|\bile\b", ham, flags=re.IGNORECASE) if p.strip()]
    if not parcalar:
        parcalar = [ham]

    top_kal = top_prot = top_karb = top_yag = top_sek = top_sod = 0.0
    adlar = []
    hepsi_eslesti = True

    for p in parcalar:
        cozum = _tek_parca_besin_coz(p)
        if cozum:
            top_kal += cozum["kalori"]
            top_prot += cozum["protein"]
            top_karb += cozum["karb"]
            top_yag += cozum["yag"]
            top_sek += cozum["seker"]
            top_sod += cozum["sodyum"]
            adlar.append(cozum["eslesen_ad"])
            if not cozum["eslesti"]:
                hepsi_eslesti = False

    return {
        "eslesti": hepsi_eslesti,
        "eslesen_ad": " + ".join(adlar),
        "kalori": round(top_kal * varsayilan_carpan, 1),
        "protein": round(top_prot * varsayilan_carpan, 1),
        "karb": round(top_karb * varsayilan_carpan, 1),
        "yag": round(top_yag * varsayilan_carpan, 1),
        "seker": round(top_sek * varsayilan_carpan, 1),
        "sodyum": round(top_sod * varsayilan_carpan, 1),
    }


# ==========================================
# 3. BARKOD SORGULAMA & PDF RAPOR
# ==========================================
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
                return {
                    "bulundu": True,
                    "ad": p.get("product_name_tr") or p.get("product_name") or "Bilinmeyen Ürün",
                    "marka": p.get("brands", "Marka Belirtilmemiş"),
                    "kalori": round(float(n.get("energy-kcal_100g", 0)), 1),
                    "seker": round(float(n.get("sugars_100g", 0)), 1),
                    "karb": round(float(n.get("carbohydrates_100g", 0)), 1),
                    "yag": round(float(n.get("fat_100g", 0)), 1),
                    "protein": round(float(n.get("proteins_100g", 0)), 1),
                    "sodyum_mg": round(float(n.get("sodium_100g", tuz_100g / 2.5)) * 1000, 1),
                }
            return {"bulundu": False, "hata": f"Barkod ({barkod}) veritabanında bulunamadı."}
    except Exception as ex:
        return {"bulundu": False, "hata": f"Bağlantı hatası: {ex}"}


def turkce_temizle(metin: str) -> str:
    return str(metin).translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU"))


def pdf_rapor_olustur(tarih_str: str):
    hedef = who_hedefleri_hesapla()
    vki_b = hedef["vki_bilgi"]
    seri_b = gunluk_seri_hesapla()
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT ogun_tipi, besin_adi, kalori, protein, karbonhidrat, yag, seker, sodyum_mg FROM ogunler WHERE tarih = ?", (tarih_str,))
    ogun_kayitlari = cur.fetchall()
    cur.execute("SELECT su_ml, egzersiz_dk, yakilan_kalori FROM gunluk_aktivite WHERE tarih = ?", (tarih_str,))
    akt = cur.fetchone() or (0, 0, 0)
    conn.close()

    top_kal = round(sum(x[2] for x in ogun_kayitlari), 1)
    top_prot = round(sum(x[3] for x in ogun_kayitlari), 1)
    top_seker = round(sum(x[6] for x in ogun_kayitlari), 1)
    top_sodyum = round(sum(x[7] for x in ogun_kayitlari), 1)
    skor = gunluk_dso_skoru_hesapla(top_kal, top_prot, top_seker, top_sodyum, akt[0], hedef)

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, turkce_temizle(f"FiTrack - DSO Saglik ve Beslenme Raporu ({tarih_str})"), ln=True, align="C")
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 7, turkce_temizle(f"DSO Uyum Puani: {skor['puan']}/100 ({skor['durum']}) | Seri: {seri_b['seri']} Gun | VKI: {vki_b['vki']}"), ln=True)
    pdf.cell(0, 7, turkce_temizle(f"Danisan: {hedef['ad']} | Enerji: {top_kal}/{hedef['kalori']} kcal | Protein: {top_prot}/{hedef['protein']}g | Su: {akt[0]}/{hedef['su_ml']} ml"), ln=True)
    pdf.ln(3)
    for ogun, besin, kal, prot, karb, yag, sek, sod in ogun_kayitlari:
        pdf.cell(0, 6, turkce_temizle(f"[{ogun}] {besin} -> {kal} kcal | P:{prot}g K:{karb}g Y:{yag}g"), ln=True)
    dosya_adi = f"FiTrack_DSO_Rapor_{tarih_str}.pdf"
    pdf.output(dosya_adi)
    return os.path.abspath(dosya_adi)


# ==========================================
# 4. GÖRSEL YARDIMCI BİLEŞENLER
# ==========================================
def sekme_gorsel_banner(baslik: str, alt_baslik: str, sol_ikon, renk1: str, renk2: str):
    return ft.Container(
        padding=ic_bosluk_simetrik(14, 10), border_radius=12,
        gradient=ft.LinearGradient(begin=ALIGN_CENTER_LEFT, end=ALIGN_CENTER_RIGHT, colors=[renk1, renk2]),
        shadow=ft.BoxShadow(blur_radius=6, color="#14000000", offset=ft.Offset(0, 2)),
        content=ft.Row([
            ft.Container(padding=8, border_radius=10, bgcolor="#2EFFFFFF", content=ft.Icon(sol_ikon, color=RENK_BEYAZ, size=20)),
            ft.Column([
                ft.Text(baslik, size=14, weight=FONT_BOLD, color=RENK_BEYAZ),
                ft.Text(alt_baslik, size=11, color="#F1F8E9"),
            ], expand=True, spacing=1),
        ], spacing=10),
    )


def makro_karti_olustur(baslik: str, mevcut: float, hedef: float, birim: str, alt_not: str, ikon, ana_renk: str, acik_renk: str):
    oran = min(mevcut / max(hedef, 1), 1.0)
    return ft.Container(
        width=160, padding=11, border_radius=12, bgcolor=RENK_BEYAZ, border=kenarlik_yap(1.3, acik_renk),
        content=ft.Column([
            ft.Row([
                ft.Container(padding=5, border_radius=8, bgcolor=acik_renk, content=ft.Icon(ikon, color=ana_renk, size=16)),
                ft.Text(baslik, weight=FONT_BOLD, size=12, color="#263238"),
            ], spacing=6),
            ft.Text(f"{mevcut}{birim} / {hedef}{birim}", size=14, weight=FONT_BOLD, color=ana_renk),
            ft.ProgressBar(value=oran, color=ana_renk, bgcolor=acik_renk, height=6, border_radius=4),
            ft.Text(alt_not, size=10, color="#607D8B"),
        ], spacing=4),
    )


def besin_rozet_kutusu(metin: str, bg_renk: str):
    return ft.Container(padding=ic_bosluk_simetrik(10, 6), border_radius=14, bgcolor=bg_renk,
                        content=ft.Text(metin, size=11, weight=FONT_W600, color="#1E293B"))


def ogun_rozet_rengi(ogun_tipi: str):
    return {"Kahvaltı": ("#FFF3E0", "#EF6C00"), "Öğle Yemeği": ("#E8F5E9", "#2E7D32"),
            "Akşam Yemeği": ("#EDE7F6", "#5E35B1"), "Ara Öğün": ("#E1F5FE", "#0277BD")}.get(ogun_tipi, ("#ECEFF1", "#455A64"))


# ==========================================
# 5. ANA FLET UYGULAMASI
# ==========================================
def main(page: ft.Page):
    try:
        ikon_yolu = uygulama_ikonu_olustur("fitrack_yeni.ico")
        veritabani_hazirla()
        page.title = "FiTrack - Beslenme ve Kalori Yakım Takibi"
        if hasattr(page, "window") and hasattr(page.window, "icon"):
            page.window.icon = ikon_yolu
        page.theme_mode = THEME_LIGHT
        page.bgcolor = RENK_ARKA_PLAN
        page.theme = ft.Theme(color_scheme_seed=RENK_ANA, use_material3=True)
        page.scroll = SCROLL_AUTO
        page.padding = 0

        secili_tarih = datetime.date.today()
        yenile_fonksiyonlari = []

        sesli_asistan_aktif = {"durum": True}

        def sesli_switch_degisti(e):
            sesli_asistan_aktif["durum"] = bool(e.control.value)
            if sesli_asistan_aktif["durum"]:
                sesli_uyari_soyle("Sesli asistan uyarıları aktif.")
            bildirim_goster("🔊 Sesli kalori asistanı açıldı." if sesli_asistan_aktif["durum"] else "🔇 Sesli kalori asistanı kapatıldı.")

        sesli_uyari_switch = ft.Switch(value=True, active_color="#FF6D00", scale=0.75)
        sesli_uyari_switch.on_change = sesli_switch_degisti

        def kalori_asimi_kontrol_et(tarih_str: str):
            hedef = who_hedefleri_hesapla()
            top_kal = gunluk_toplam_kalori_getir(tarih_str)
            limit = hedef["kalori"]
            if top_kal > limit:
                asim = round(top_kal - limit, 1)
                if sesli_asistan_aktif["durum"]:
                    sesli_uyari_soyle(
                        f"Dikkat! Günlük kalori hedefinizi {int(asim)} kilokalori aştınız. "
                        f"Toplam alımınız {int(top_kal)} kilokalori oldu."
                    )
                return True, asim, top_kal, limit
            return False, 0.0, top_kal, limit

        def tum_ekrani_yenile():
            for fn in yenile_fonksiyonlari:
                fn()
            page.update()

        def tarih_str_al() -> str:
            return secili_tarih.strftime("%Y-%m-%d")

        def bilesen_ac(kontrol):
            try:
                if hasattr(page, "show_dialog"):
                    page.show_dialog(kontrol); return
            except Exception:
                pass
            try:
                if hasattr(page, "open"):
                    res = page.open(kontrol)
                    if inspect.iscoroutine(res) and hasattr(page, "run_task"):
                        async def _c(): await res
                        page.run_task(_c)
                    return
            except Exception:
                pass
            kontrol.open = True
            page.update()

        def bilesen_kapat(kontrol):
            try:
                if hasattr(page, "pop_dialog"):
                    page.pop_dialog(); return
            except Exception:
                pass
            try:
                if hasattr(page, "close"):
                    res = page.close(kontrol)
                    if inspect.iscoroutine(res) and hasattr(page, "run_task"):
                        async def _c(): await res
                        page.run_task(_c)
                    return
            except Exception:
                pass
            kontrol.open = False
            page.update()

        def bildirim_goster(mesaj: str, renk=RENK_ANA):
            sb = ft.SnackBar(ft.Text(mesaj, color=RENK_BEYAZ, weight=FONT_W600, size=12), bgcolor=renk)
            page.snack_bar = sb
            bilesen_ac(sb)

        tarih_gosterge = ft.Text(value=f"{secili_tarih.strftime('%d.%m.%Y')} • Bugün", size=11, weight=FONT_BOLD, color=RENK_BEYAZ)
        ust_seri_yazi = ft.Text("🔥 0 Gün Seri", size=11, weight=FONT_BOLD, color=RENK_BEYAZ)

        def ust_seri_guncelle():
            sb = gunluk_seri_hesapla()
            ust_seri_yazi.value = f"🔥 {sb['seri']} Gün Seri"

        yenile_fonksiyonlari.append(ust_seri_guncelle)

        def tarih_guncelle_yeni(yeni_tarih: datetime.date):
            nonlocal secili_tarih
            secili_tarih = yeni_tarih
            etiket = " • Bugün" if secili_tarih == datetime.date.today() else ""
            tarih_gosterge.value = f"{secili_tarih.strftime('%d.%m.%Y')}{etiket}"
            tum_ekrani_yenile()

        manuel_tarih_tf = zarif_input("Tarih (YYYY-AA-GG)", value=tarih_str_al(), width=210)

        def manuel_tarih_uygula(e):
            try:
                p = [int(x) for x in manuel_tarih_tf.value.strip().split("-")]
                bilesen_kapat(tarih_sec_dialog)
                tarih_guncelle_yeni(datetime.date(p[0], p[1], p[2]))
            except Exception:
                bildirim_goster("Lütfen YYYY-AA-GG formatında girin.", RENK_SEKER)

        tarih_sec_dialog = ft.AlertDialog(
            modal=True, title=ft.Text("Tarih Seçin", size=16, weight=FONT_BOLD),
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

        def ogun_veritabanina_ekle(tarih: str, ogun_tipi: str, besin_adi: str, kalori: float, protein: float, karb: float, yag: float, seker: float = 0.0, sodyum_mg: float = 0.0, yenile=True):
            conn = sqlite3.connect(DB_NAME)
            conn.execute("INSERT INTO ogunler (tarih, ogun_tipi, besin_adi, kalori, protein, karbonhidrat, yag, seker, sodyum_mg) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (tarih, ogun_tipi, besin_adi, kalori, protein, karb, yag, seker, sodyum_mg))
            conn.commit()
            conn.close()
            if yenile:
                tum_ekrani_yenile()

        # SEKME 1: ÖZET
        ozet_kart_alani = ft.Column(spacing=10)

        def ozet_sekmesini_guncelle():
            ozet_kart_alani.controls.clear()
            hedef = who_hedefleri_hesapla()
            vki_b = hedef["vki_bilgi"]
            seri_b = gunluk_seri_hesapla()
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
            skor = gunluk_dso_skoru_hesapla(top_kal, top_prot, top_seker, top_sodyum, akt[0], hedef)

            ogun_kal = {k: round(sum(r[1] for r in satirlar if r[0] == k), 1) for k in ("Kahvaltı", "Öğle Yemeği", "Akşam Yemeği", "Ara Öğün")}
            ogun_renk = {"Kahvaltı": "#EF6C00", "Öğle Yemeği": "#2E7D32", "Akşam Yemeği": "#5E35B1", "Ara Öğün": "#0288D1"}

            ogun_satirlari = []
            for ad, val in ogun_kal.items():
                yz = round((val / top_kal) * 100, 1) if top_kal > 0 else 0
                ogun_satirlari.append(ft.Column([
                    ft.Row([ft.Text(ad, weight=FONT_BOLD, size=11, color="#263238"),
                            ft.Text(f"{val} kcal (%{yz})", size=11, weight=FONT_W600, color=ogun_renk[ad])], alignment=MAIN_SPACE_BETWEEN),
                    ft.ProgressBar(value=yz / 100.0, color=ogun_renk[ad], bgcolor="#ECEFF1", height=5, border_radius=3),
                ], spacing=2))

            ozet_kart_alani.controls.extend([
                sekme_gorsel_banner(f"DSÖ Sağlık Analizi ({t_str})", f"Danışan: {hedef['ad']} • VKİ: {vki_b['vki']} kg/m²",
                                    IKON_SETI.LOCAL_FIRE_DEPARTMENT, "#00796B", "#26A69A"),
                ft.Container(
                    padding=13, border_radius=12, bgcolor=skor["arka"], border=kenarlik_yap(1.3, skor["renk"]),
                    content=ft.Row([
                        ft.Container(width=58, height=58, border_radius=29, bgcolor=skor["renk"], alignment=ALIGN_CENTER,
                                     content=ft.Column([ft.Text(f"{skor['puan']}", size=18, weight=FONT_BOLD, color=RENK_BEYAZ),
                                                        ft.Text("/100", size=9, color=RENK_BEYAZ)], horizontal_alignment=CROSS_CENTER, spacing=0)),
                        ft.Column([
                            ft.Text("DSÖ Uyum Puanı", size=11, weight=FONT_BOLD, color="#455A64"),
                            ft.Container(
                                padding=ic_bosluk_simetrik(8, 3), border_radius=12, bgcolor=seri_b["renk"],
                                content=ft.Text(f"🔥 {seri_b['seri']} Günlük Seri • {seri_b['unvan']}", size=10, weight=FONT_BOLD, color=RENK_BEYAZ),
                            ),
                            ft.Text(skor["durum"], size=14, weight=FONT_BOLD, color=skor["renk"]),
                            ft.Text(skor["aciklama"], size=11, color="#263238"),
                        ], expand=True, spacing=3),
                    ], spacing=10),
                ),
                ft.Container(
                    padding=13, border_radius=12, bgcolor=vki_b["arka_renk"], border=kenarlik_yap(1.3, vki_b["renk"]),
                    content=ft.Row([
                        ft.Container(padding=9, border_radius=10, bgcolor=vki_b["renk"],
                                     content=ft.Column([ft.Text("VKİ", size=10, color=RENK_BEYAZ),
                                                        ft.Text(f"{vki_b['vki']}", size=17, weight=FONT_BOLD, color=RENK_BEYAZ)], horizontal_alignment=CROSS_CENTER, spacing=0)),
                        ft.Column([ft.Text(f"DSÖ: {vki_b['kategori']}", size=13, weight=FONT_BOLD, color=vki_b["renk"]),
                                   ft.Text(vki_b["yorum"], size=11, color="#263238")], expand=True, spacing=2),
                    ], spacing=10),
                ),
                ft.Container(
                    padding=13, border_radius=12, bgcolor=RENK_BEYAZ,
                    content=ft.Column([
                        ft.Row([ft.Icon(IKON_SETI.LOCAL_FIRE_DEPARTMENT, color="#FF6D00", size=20),
                                ft.Text("Kişisel DSÖ Enerji Hedefi", size=13, weight=FONT_BOLD, color="#1E293B")]),
                        ft.Text(f"{top_kal} / {hedef['kalori']} kcal", size=18, weight=FONT_BOLD, color=RENK_ANA_KOYU),
                        ft.ProgressBar(value=min(top_kal / max(hedef["kalori"], 1), 1.0), color="#FF6D00", bgcolor="#FFE0B2", height=8, border_radius=4),
                        ft.Text(f"BMR: {hedef['bmr']} kcal • Yakılan: {akt[2]} kcal • Net: {round(top_kal - akt[2], 1)} kcal", size=11, color="#546E7A"),
                    ], spacing=4),
                ),
                ft.Container(
                    padding=13, border_radius=12, bgcolor=RENK_BEYAZ,
                    content=ft.Column([
                        ft.Row([ft.Icon(IKON_SETI.WATER_DROP, color=RENK_SU, size=20),
                                ft.Text("Hidrasyon Hedefi", size=13, weight=FONT_BOLD, color="#1E293B")]),
                        ft.Text(f"{akt[0]} / {hedef['su_ml']} ml", size=18, weight=FONT_BOLD, color="#0277BD"),
                        ft.ProgressBar(value=min(akt[0] / max(hedef["su_ml"], 1), 1.0), color=RENK_SU, bgcolor="#B3E5FC", height=8, border_radius=4),
                    ], spacing=4),
                ),
                ft.Container(
                    padding=13, border_radius=12, bgcolor=RENK_BEYAZ,
                    content=ft.Column([
                        ft.Text("Öğün Bazlı Kalori Dağılımı", size=13, weight=FONT_BOLD, color="#1E293B"),
                        *ogun_satirlari,
                    ], spacing=6),
                ),
                ft.Row([
                    makro_karti_olustur("Protein", top_prot, hedef["protein"], "g", "DSÖ: ≥0.83g/kg", IKON_SETI.FITNESS_CENTER, RENK_PROTEIN, "#EDE7F6"),
                    makro_karti_olustur("Karbonhidrat", top_karb, hedef["karbonhidrat"], "g", "DSÖ: %55", IKON_SETI.GRAIN, RENK_KARB, "#FFF3E0"),
                    makro_karti_olustur("Toplam Yağ", top_yag, hedef["yag"], "g", "DSÖ: <%30", IKON_SETI.ECO, RENK_YAG, "#E8F5E9"),
                    makro_karti_olustur("Serbest Şeker", top_seker, hedef["seker_sinir"], "g", "DSÖ: <%10", IKON_SETI.CAKE, RENK_SEKER, "#FFEBEE"),
                    makro_karti_olustur("Sodyum", top_sodyum, hedef["sodyum_sinir"], "mg", "DSÖ: <2000mg", IKON_SETI.GAVEL, RENK_SODYUM, "#E0F7FA"),
                ], wrap=True, spacing=8),
                buton_yap("DSÖ PDF Raporu Oluştur", ikon=IKON_SETI.PICTURE_AS_PDF, bgcolor="#D32F2F", color=RENK_BEYAZ, height=40,
                          on_click=lambda _: bildirim_goster(f"PDF kaydedildi: {pdf_rapor_olustur(tarih_str_al())}", "#D32F2F")),
            ])

        yenile_fonksiyonlari.append(ozet_sekmesini_guncelle)

        # ==========================================
        # SEKME 2: ÖĞÜN EKLE (CANLI OTOMATİK KALORİ ÖLÇER)
        # ==========================================
        ogun_tipi_dd = zarif_dropdown("Öğün Seçimi", value="Kahvaltı", expand=True,
                                      options=[ft.dropdown.Option(x) for x in ("Kahvaltı", "Öğle Yemeği", "Akşam Yemeği", "Ara Öğün")])
        ogun_giris_satirlari, satir_gorunumleri = [], []
        satir_renkleri = ["#00897B", "#5E35B1", "#FB8C00", "#039BE5", "#2E7D32"]

        canli_toplam_kalori_yazi = ft.Text("🔥 Seçili/Yazılı Toplam: 0 kcal", size=12, weight=FONT_BOLD, color="#00695C")

        def canli_toplami_guncelle():
            toplam = 0.0
            for s in ogun_giris_satirlari:
                try:
                    v = float((s["ozel_kal"].value or "0").replace(",", "."))
                    toplam += v
                except Exception:
                    pass
            canli_toplam_kalori_yazi.value = f"🔥 Seçili/Yazılı Anlık Toplam: {round(toplam, 1)} kcal"

        def besin_listesini_filtrele(e):
            aranan = (yemek_arama_tf.value or "").strip().lower()
            secenekler = [ft.dropdown.Option(k) for k in HAZIR_BESINLER.keys() if aranan in k.lower()]
            if not secenekler:
                secenekler = [ft.dropdown.Option(k) for k in HAZIR_BESINLER.keys()]
            for s in ogun_giris_satirlari:
                mevcut = s["hazir"].value
                s["hazir"].options = secenekler
                s["hazir"].value = mevcut if (mevcut and any(o.key == mevcut for o in secenekler)) else None
            page.update()

        yemek_arama_tf = zarif_input(f"Hazır Listede Ara ({len(HAZIR_BESINLER)} Çeşit)", hint_text="İskender, Mantı, Menemen...",
                                     prefix_icon=IKON_SETI.SEARCH, expand=True, on_change=besin_listesini_filtrele)

        for idx in range(5):
            satir_veri = {}

            def satir_hesapla_ve_guncelle(sv=satir_veri, kaynak="yazi"):
                try:
                    c = float((sv["porsiyon"].value or "1").replace(",", "."))
                    if c <= 0:
                        c = 1.0
                except Exception:
                    c = 1.0

                secili_hazir = sv["hazir"].value
                yazilan_metin = (sv["ozel_ad"].value or "").strip()

                if kaynak == "hazir" and secili_hazir and secili_hazir in HAZIR_BESINLER:
                    kal, prot, karb, yag, sek, sod = HAZIR_BESINLER[secili_hazir]
                    sv["ozel_kal"].value = str(round(kal * c, 1))
                    sv["ozel_prot"].value = str(round(prot * c, 1))
                    sv["ozel_karb"].value = str(round(karb * c, 1))
                    sv["ozel_yag"].value = str(round(yag * c, 1))
                    sv["ozel_sod"].value = str(round(sod * c, 1))
                    kisa = secili_hazir.split("] ")[-1]
                    sv["bilgi"].value = f"✅ Hazır Menü ({c}x): {kisa} → {round(kal * c, 1)} kcal"
                    sv["bilgi"].color = "#00695C"
                elif kaynak == "porsiyon" and secili_hazir and secili_hazir in HAZIR_BESINLER and not yazilan_metin:
                    kal, prot, karb, yag, sek, sod = HAZIR_BESINLER[secili_hazir]
                    sv["ozel_kal"].value = str(round(kal * c, 1))
                    sv["ozel_prot"].value = str(round(prot * c, 1))
                    sv["ozel_karb"].value = str(round(karb * c, 1))
                    sv["ozel_yag"].value = str(round(yag * c, 1))
                    sv["ozel_sod"].value = str(round(sod * c, 1))
                    kisa = secili_hazir.split("] ")[-1]
                    sv["bilgi"].value = f"✅ Hazır Menü ({c}x): {kisa} → {round(kal * c, 1)} kcal"
                    sv["bilgi"].color = "#00695C"
                elif yazilan_metin:
                    if kaynak == "yazi":
                        sv["hazir"].value = None
                    sonuc = metinden_besin_hesapla(yazilan_metin, c)
                    if sonuc:
                        sv["ozel_kal"].value = str(sonuc["kalori"])
                        sv["ozel_prot"].value = str(sonuc["protein"])
                        sv["ozel_karb"].value = str(sonuc["karb"])
                        sv["ozel_yag"].value = str(sonuc["yag"])
                        sv["ozel_sod"].value = str(sonuc["sodyum"])
                        etiket = "✅ Otomatik Ölçüldü" if sonuc["eslesti"] else "⚡ Akıllı Kalori Tahmini"
                        sv["bilgi"].value = f"{etiket}: {sonuc['eslesen_ad']} → {sonuc['kalori']} kcal"
                        sv["bilgi"].color = "#00695C" if sonuc["eslesti"] else "#EF6C00"
                else:
                    sv["ozel_kal"].value = ""
                    sv["ozel_prot"].value = ""
                    sv["ozel_karb"].value = ""
                    sv["ozel_yag"].value = ""
                    sv["ozel_sod"].value = ""
                    sv["bilgi"].value = "💡 Listeden seçin veya yemek adını yazın; kalorisi anında ölçülür."
                    sv["bilgi"].color = "#546E7A"

                canli_toplami_guncelle()
                page.update()

            hazir_dd = zarif_dropdown(
                f"{idx + 1}. Hazır Yemek Seç", expand=True,
                options=[ft.dropdown.Option(k) for k in HAZIR_BESINLER.keys()],
                on_change=lambda e, fn=satir_hesapla_ve_guncelle: fn(kaynak="hazir"),
            )
            pors_tf = zarif_input(
                "Adet", value="1", width=64, keyboard_type=KB_NUMBER,
                on_change=lambda e, fn=satir_hesapla_ve_guncelle: fn(kaynak="porsiyon"),
            )
            ozel_ad = zarif_input(
                "Yediğiniz Besini Yazın (Otomatik Kalori Ölçer)",
                hint_text="Örn: 2 yumurta ve 1 dilim ekmek, menemen, tavuk pilav...",
                expand=True,
                on_change=lambda e, fn=satir_hesapla_ve_guncelle: fn(kaynak="yazi"),
                on_submit=lambda e, fn=satir_hesapla_ve_guncelle: fn(kaynak="yazi"),
            )
            ozel_kal = zarif_input("Kcal", width=74, keyboard_type=KB_NUMBER, on_change=lambda e: (canli_toplami_guncelle(), page.update()))
            ozel_prot = zarif_input("Prot(g)", width=64, keyboard_type=KB_NUMBER)
            ozel_karb = zarif_input("Karb(g)", width=64, keyboard_type=KB_NUMBER)
            ozel_yag = zarif_input("Yağ(g)", width=62, keyboard_type=KB_NUMBER)
            ozel_sod = zarif_input("Sod(mg)", width=72, keyboard_type=KB_NUMBER)
            oto_bilgi_lbl = ft.Text("💡 Listeden seçin veya yemek adını yazın; kalorisi anında ölçülür.", size=11, weight=FONT_W600, color="#546E7A")

            satir_veri.update({
                "hazir": hazir_dd, "porsiyon": pors_tf, "ozel_ad": ozel_ad, "ozel_kal": ozel_kal,
                "ozel_prot": ozel_prot, "ozel_karb": ozel_karb, "ozel_yag": ozel_yag,
                "ozel_sod": ozel_sod, "bilgi": oto_bilgi_lbl
            })
            ogun_giris_satirlari.append(satir_veri)

            satir_gorunumleri.append(ft.Container(
                padding=10, border_radius=12, bgcolor="#F8FAFC", border=kenarlik_yap(1, "#E2E8F0"),
                content=ft.Column([
                    ft.Row([
                        ft.Container(width=22, height=22, border_radius=11, bgcolor=satir_renkleri[idx], alignment=ALIGN_CENTER,
                                     content=ft.Text(str(idx + 1), color=RENK_BEYAZ, weight=FONT_BOLD, size=11)),
                        hazir_dd, pors_tf,
                    ], spacing=6),
                    ozel_ad,
                    oto_bilgi_lbl,
                    ft.Row([ozel_kal, ozel_prot, ozel_karb, ozel_yag, ozel_sod], spacing=5),
                ], spacing=6),
            ))

        ogun_listesi_kolon = ft.Column(spacing=8)

        def bes_satir_toplu_kaydet(e):
            eklenen, kirmizi = 0, 0
            t_str, secilen_ogun = tarih_str_al(), ogun_tipi_dd.value
            for s in ogun_giris_satirlari:
                try:
                    c = float((s["porsiyon"].value or "1").replace(",", "."))
                    if c <= 0:
                        c = 1.0
                except Exception:
                    c = 1.0

                secili_h = s["hazir"].value
                yazilan_ad = (s["ozel_ad"].value or "").strip()

                if not secili_h and not yazilan_ad:
                    continue

                if secili_h and secili_h in HAZIR_BESINLER:
                    kal, prot, karb, yag, sek, sod = HAZIR_BESINLER[secili_h]
                    kal_v = float((s["ozel_kal"].value or "").replace(",", ".")) if (s["ozel_kal"].value or "").strip() else round(kal * c, 1)
                    prot_v = float((s["ozel_prot"].value or "").replace(",", ".")) if (s["ozel_prot"].value or "").strip() else round(prot * c, 1)
                    karb_v = float((s["ozel_karb"].value or "").replace(",", ".")) if (s["ozel_karb"].value or "").strip() else round(karb * c, 1)
                    yag_v = float((s["ozel_yag"].value or "").replace(",", ".")) if (s["ozel_yag"].value or "").strip() else round(yag * c, 1)
                    sod_v = float((s["ozel_sod"].value or "").replace(",", ".")) if (s["ozel_sod"].value or "").strip() else round(sod * c, 1)
                    sek_v = round(sek * c, 1)
                    kayit_adi = f"{secili_h.split('] ')[-1]} (x{c})" if c != 1.0 else secili_h.split("] ")[-1]
                else:
                    hesap = metinden_besin_hesapla(yazilan_ad, c)
                    kal_v = float((s["ozel_kal"].value or "").replace(",", ".")) if (s["ozel_kal"].value or "").strip() else hesap["kalori"]
                    prot_v = float((s["ozel_prot"].value or "").replace(",", ".")) if (s["ozel_prot"].value or "").strip() else hesap["protein"]
                    karb_v = float((s["ozel_karb"].value or "").replace(",", ".")) if (s["ozel_karb"].value or "").strip() else hesap["karb"]
                    yag_v = float((s["ozel_yag"].value or "").replace(",", ".")) if (s["ozel_yag"].value or "").strip() else hesap["yag"]
                    sod_v = float((s["ozel_sod"].value or "").replace(",", ".")) if (s["ozel_sod"].value or "").strip() else hesap["sodyum"]
                    sek_v = hesap["seker"] if hesap else 0.0
                    kayit_adi = f"{yazilan_ad} (x{c})" if c != 1.0 else yazilan_ad

                if "🔴" in trafik_isigi_analizi(kal_v, yag_v, sek_v, sod_v)["etiket"]:
                    kirmizi += 1

                ogun_veritabanina_ekle(t_str, secilen_ogun, kayit_adi, round(kal_v, 1), round(prot_v, 1),
                                       round(karb_v, 1), round(yag_v, 1), round(sek_v, 1), round(sod_v, 1), yenile=False)
                eklenen += 1

                s["hazir"].value = None
                s["porsiyon"].value = "1"
                for k in ("ozel_ad", "ozel_kal", "ozel_prot", "ozel_karb", "ozel_yag", "ozel_sod"):
                    s[k].value = ""
                s["bilgi"].value = "💡 Listeden seçin veya yemek adını yazın; kalorisi anında ölçülür."
                s["bilgi"].color = "#546E7A"

            if eklenen == 0:
                bildirim_goster("Lütfen listeden bir yemek seçin veya adını yazın.", RENK_SEKER); return

            canli_toplami_guncelle()
            tum_ekrani_yenile()
            asildi, asim_miktari, top_kal, limit = kalori_asimi_kontrol_et(t_str)
            if asildi:
                bildirim_goster(
                    f"⚠️ Günlük DSÖ kalori hedefi (+{asim_miktari} kcal) aşıldı! ({top_kal}/{limit} kcal)",
                    "#C62828"
                )
            else:
                bildirim_goster(
                    f"✅ {eklenen} besin kaydedildi!" + (f" ({kirmizi} 🔴 Kırmızı Etiketli)" if kirmizi else ""),
                    "#C62828" if kirmizi else RENK_ANA
                )

        def satirlari_temizle(e):
            yemek_arama_tf.value = ""
            besin_listesini_filtrele(None)
            for s in ogun_giris_satirlari:
                s["hazir"].value = None; s["porsiyon"].value = "1"
                for k in ("ozel_ad", "ozel_kal", "ozel_prot", "ozel_karb", "ozel_yag", "ozel_sod"):
                    s[k].value = ""
                s["bilgi"].value = "💡 Listeden seçin veya yemek adını yazın; kalorisi anında ölçülür."
                s["bilgi"].color = "#546E7A"
            canli_toplami_guncelle()
            page.update()

        def ogun_listesini_guncelle():
            ogun_listesi_kolon.controls.clear()
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("SELECT id, ogun_tipi, besin_adi, kalori, protein, karbonhidrat, yag, seker, sodyum_mg FROM ogunler WHERE tarih = ? ORDER BY id DESC", (tarih_str_al(),))
            kayitlar = cur.fetchall()
            conn.close()
            if not kayitlar:
                ogun_listesi_kolon.controls.append(ft.Container(padding=12, border_radius=10, bgcolor=RENK_BEYAZ,
                                                               content=ft.Text("Seçili tarih için öğün kaydı yok.", italic=True, color="#607D8B", size=12)))
                return
            for oid, otip, bad, kal, prot, karb, yag, sek, sod in kayitlar:
                r_bg, r_fg = ogun_rozet_rengi(otip)
                tr = trafik_isigi_analizi(kal, yag, sek, sod)
                def sil_fn(sil_id=oid):
                    def _sil(e):
                        c = sqlite3.connect(DB_NAME); c.execute("DELETE FROM ogunler WHERE id = ?", (sil_id,)); c.commit(); c.close()
                        tum_ekrani_yenile()
                    return _sil
                ogun_listesi_kolon.controls.append(ft.Container(
                    padding=11, border_radius=12, bgcolor=RENK_BEYAZ, border=kenarlik_yap(1, "#E2E8F0"),
                    content=ft.Column([
                        ft.Row([
                            ft.Container(padding=ic_bosluk_simetrik(8, 3), border_radius=6, bgcolor=r_bg,
                                         content=ft.Text(otip, color=r_fg, weight=FONT_BOLD, size=11)),
                            ft.Container(padding=ic_bosluk_simetrik(8, 3), border_radius=6, bgcolor=tr["bg"],
                                         content=ft.Text(tr["etiket"], color=tr["fg"], weight=FONT_BOLD, size=10)),
                            ft.IconButton(icon=IKON_SETI.DELETE_ROUNDED, icon_color=RENK_SEKER, icon_size=20, on_click=sil_fn()),
                        ], alignment=MAIN_SPACE_BETWEEN),
                        ft.Text(bad, weight=FONT_BOLD, color="#263238", size=13),
                        ft.Text(f"🔥 {kal} kcal  •  P: {prot}g  •  K: {karb}g  •  Y: {yag}g", color="#546E7A", size=11, weight=FONT_W600),
                    ], spacing=4),
                ))

        yenile_fonksiyonlari.append(ogun_listesini_guncelle)

        # SEKME 3: TABAK ŞABLONLARI
        sablon_ad_tf = zarif_input("Tabak / Menü Şablonu Adı", expand=True)
        sablon_ogun_dd = zarif_dropdown("Öğün", value="Kahvaltı", width=135,
                                        options=[ft.dropdown.Option(x) for x in ("Kahvaltı", "Öğle Yemeği", "Akşam Yemeği", "Ara Öğün")])
        sablon_satirlari, sablon_gorunumleri = [], []
        for i in range(5):
            sb_dd = zarif_dropdown(f"{i + 1}. Malzeme Seç", expand=True, options=[ft.dropdown.Option(k) for k in HAZIR_BESINLER.keys()])
            sb_p = zarif_input("Adet", value="1", width=66, keyboard_type=KB_NUMBER)
            sablon_satirlari.append((sb_dd, sb_p))
            sablon_gorunumleri.append(ft.Row([sb_dd, sb_p], spacing=6))

        sablon_onizleme_text = ft.Text("Malzemeleri seçip önizleme yapabilirsiniz.", size=11, weight=FONT_W600, color=RENK_ANA_KOYU)
        favori_liste_kolon = ft.Column(spacing=8)

        def sablon_ozeti_hesapla():
            tk = tp = tka = ty = ts = tso = 0.0
            parcalar = []
            for b_dd, p_tf in sablon_satirlari:
                if b_dd.value and b_dd.value in HAZIR_BESINLER:
                    c = float(p_tf.value or 1)
                    kal, prot, karb, yag, sek, sod = HAZIR_BESINLER[b_dd.value]
                    tk += kal * c; tp += prot * c; tka += karb * c; ty += yag * c; ts += sek * c; tso += sod * c
                    parcalar.append(f"{b_dd.value.split('] ')[-1]} (x{c})")
            return {"kal": round(tk, 1), "prot": round(tp, 1), "karb": round(tka, 1),
                    "yag": round(ty, 1), "sek": round(ts, 1), "sod": round(tso, 1), "icerik": " + ".join(parcalar)}

        def tabak_sablonu_kaydet(e):
            oz = sablon_ozeti_hesapla()
            if not sablon_ad_tf.value or not oz["icerik"]:
                bildirim_goster("Şablon adı girin ve en az 1 besin seçin.", RENK_SEKER); return
            conn = sqlite3.connect(DB_NAME)
            conn.execute("INSERT INTO favoriler (ad, varsayilan_ogun, kalori, protein, karbonhidrat, yag, seker, sodyum_mg, icerik_ozeti) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (sablon_ad_tf.value, sablon_ogun_dd.value, oz["kal"], oz["prot"], oz["karb"], oz["yag"], oz["sek"], oz["sod"], oz["icerik"]))
            conn.commit(); conn.close()
            sablon_ad_tf.value = ""
            for b_dd, p_tf in sablon_satirlari:
                b_dd.value = None; p_tf.value = "1"
            tum_ekrani_yenile()
            bildirim_goster("🍽️ Yemek şablonu kaydedildi!", "#F57F17")

        def favorileri_yukle():
            favori_liste_kolon.controls.clear()
            conn = sqlite3.connect(DB_NAME); cur = conn.cursor()
            cur.execute("SELECT id, ad, varsayilan_ogun, kalori, protein, karbonhidrat, yag, seker, sodyum_mg, icerik_ozeti FROM favoriler ORDER BY id DESC")
            satirlar = cur.fetchall(); conn.close()
            if not satirlar:
                favori_liste_kolon.controls.append(ft.Container(padding=12, border_radius=10, bgcolor=RENK_BEYAZ,
                                                               content=ft.Text("Kayıtlı yemek şablonu yok.", italic=True, color="#607D8B", size=12)))
                return
            for fid, ad, ogun, kal, prot, karb, yag, sek, sod, icerik in satirlar:
                def ekle_fn(fa=ad, fo=ogun, fk=kal, fp=prot, fka=karb, fy=yag, fs=sek, fso=sod):
                    def _e(e):
                        t_str = tarih_str_al()
                        ogun_veritabanina_ekle(t_str, fo, f"[Şablon] {fa}", fk, fp, fka, fy, fs, fso)
                        asildi, asim_miktari, top_kal, limit = kalori_asimi_kontrol_et(t_str)
                        if asildi:
                            bildirim_goster(f"⚠️ '{fa}' eklendi ancak günlük kalori hedefi (+{asim_miktari} kcal) aşıldı!", "#C62828")
                        else:
                            bildirim_goster(f"⭐ '{fa}' güne eklendi!", "#F57F17")
                    return _e
                def sil_fn(sid=fid):
                    def _s(e):
                        c = sqlite3.connect(DB_NAME); c.execute("DELETE FROM favoriler WHERE id = ?", (sid,)); c.commit(); c.close()
                        tum_ekrani_yenile()
                    return _s
                favori_liste_kolon.controls.append(ft.Container(
                    padding=11, border_radius=12, bgcolor=RENK_BEYAZ, border=kenarlik_yap(1.3, "#FFE082"),
                    content=ft.Row([
                        ft.Column([ft.Text(f"{ad} ({ogun})", weight=FONT_BOLD, size=13, color="#263238"),
                                   ft.Text(icerik, size=11, color="#607D8B"),
                                   ft.Text(f"🔥 {kal} kcal | P:{prot}g K:{karb}g Y:{yag}g", size=11, weight=FONT_W600)], expand=True, spacing=2),
                        buton_yap("Ekle", ikon=IKON_SETI.FLASH_ON, bgcolor=RENK_ANA, color=RENK_BEYAZ, on_click=ekle_fn()),
                        ft.IconButton(icon=IKON_SETI.DELETE_OUTLINE, icon_color=RENK_SEKER, icon_size=20, on_click=sil_fn()),
                    ]),
                ))

        yenile_fonksiyonlari.append(favorileri_yukle)

        # ==========================================
        # SEKME 4: AKILLI BARKOD OKUYUCU (CANLI KAMERA + FOTOĞRAF + MANUEL)
        # ==========================================
        bulunan_urun = {}
        kamera_durdur_olayi = threading.Event()
        barkod_no_tf = zarif_input("Barkod Numarası", hint_text="869... veya kameradan/fotoğraftan okutun", keyboard_type=KB_NUMBER, expand=True)
        barkod_foto_yol_tf = zarif_input("Fotoğraf Dosya Yolu (Opsiyonel)", hint_text="Örn: C:\\Users\\...\\barkod.jpg", expand=True)
        barkod_gram_tf = zarif_input("Miktar (g)", value="100", width=95, keyboard_type=KB_NUMBER)
        barkod_ogun_dd = zarif_dropdown("Öğün", value="Ara Öğün", expand=True,
                                        options=[ft.dropdown.Option(x) for x in ("Kahvaltı", "Öğle Yemeği", "Akşam Yemeği", "Ara Öğün")])
        barkod_foto_durum = ft.Text("📷 'Kameradan Tara' ile canlı barkod okutun veya 'Fotoğraf Seç' ile görsel yükleyin.", size=11, weight=FONT_W600, color="#546E7A")
        barkod_sonuc_kutusu = ft.Container(visible=False, padding=12, border_radius=12, bgcolor=RENK_BEYAZ)

        def barkod_kaydet(e):
            if not bulunan_urun:
                return
            t_str = tarih_str_al()
            oran = float(barkod_gram_tf.value or 100) / 100.0
            ogun_veritabanina_ekle(t_str, barkod_ogun_dd.value, f"{bulunan_urun['ad']} ({barkod_gram_tf.value}g)",
                                   round(bulunan_urun["kalori"] * oran, 1), round(bulunan_urun["protein"] * oran, 1),
                                   round(bulunan_urun["karb"] * oran, 1), round(bulunan_urun["yag"] * oran, 1),
                                   round(bulunan_urun["seker"] * oran, 1), round(bulunan_urun["sodyum_mg"] * oran, 1))
            asildi, asim_miktari, top_kal, limit = kalori_asimi_kontrol_et(t_str)
            if asildi:
                bildirim_goster(f"⚠️ Ürün eklendi ancak günlük kalori hedefi (+{asim_miktari} kcal) aşıldı!", "#C62828")
            else:
                bildirim_goster("✅ Ürün öğüne eklendi!", RENK_PROTEIN)

        def barkod_sorgula_tiklandi(e=None):
            nonlocal bulunan_urun
            if not barkod_no_tf.value:
                bildirim_goster("Barkod numarası girin veya kameradan okutun.", RENK_SEKER); return
            barkod_sonuc_kutusu.visible = True
            barkod_sonuc_kutusu.content = ft.Text("Veritabanında sorgulanıyor...", size=12)
            page.update()
            sonuc = barkod_sorgula_api(barkod_no_tf.value)
            if not sonuc["bulundu"]:
                barkod_sonuc_kutusu.border = kenarlik_yap(1.3, RENK_SEKER)
                barkod_sonuc_kutusu.content = ft.Text(sonuc["hata"], color=RENK_SEKER, weight=FONT_BOLD, size=12)
                page.update(); return
            bulunan_urun = sonuc
            tr = trafik_isigi_analizi(sonuc["kalori"], sonuc["yag"], sonuc["seker"], sonuc["sodyum_mg"])
            barkod_sonuc_kutusu.border = kenarlik_yap(1.3, tr["fg"])
            barkod_sonuc_kutusu.content = ft.Column([
                ft.Text(f"📦 {sonuc['marka']} - {sonuc['ad']} (100g)", weight=FONT_BOLD, size=13),
                ft.Container(padding=7, border_radius=8, bgcolor=tr["bg"], content=ft.Text(tr["etiket"], color=tr["fg"], weight=FONT_BOLD, size=11)),
                ft.Row([besin_rozet_kutusu(f"🔥 {sonuc['kalori']} kcal", "#FFF3E0"),
                        besin_rozet_kutusu(f"🍬 Şeker: {sonuc['seker']}g", "#FFEBEE"),
                        besin_rozet_kutusu(f"🧂 Sod: {sonuc['sodyum_mg']}mg", "#E0F7FA")], wrap=True),
                ft.Row([barkod_gram_tf, barkod_ogun_dd,
                        buton_yap("Ekle", ikon=IKON_SETI.ADD_CIRCLE, bgcolor=RENK_PROTEIN, color=RENK_BEYAZ, height=38, on_click=barkod_kaydet)], spacing=6),
            ], spacing=8)
            page.update()

        def gorsel_yolundan_barkod_isle(dosya_yolu: str):
            temiz_yol = (dosya_yolu or "").strip().strip('"').strip("'")
            if not temiz_yol:
                bildirim_goster("Lütfen geçerli bir fotoğraf seçin.", RENK_SEKER)
                return
            barkod_foto_yol_tf.value = temiz_yol
            barkod_foto_durum.value = f"🔍 Taranıyor: {os.path.basename(temiz_yol)}..."
            barkod_foto_durum.color = RENK_PROTEIN
            page.update()

            tarama = fotograftan_barkod_oku(temiz_yol)
            if tarama["basarili"]:
                okunan_kod = tarama["barkod"]
                barkod_no_tf.value = okunan_kod
                barkod_foto_durum.value = f"✅ Okunan barkod: {okunan_kod}"
                barkod_foto_durum.color = RENK_YAG
                page.update()
                barkod_sorgula_tiklandi()
            else:
                barkod_foto_durum.value = f"❌ {tarama['hata']}"
                barkod_foto_durum.color = RENK_SEKER
                page.update()

        # Flet yerleşik FilePicker (Mobil kamera/galeri + masaüstü uyumlu)
        flet_file_picker = None
        if hasattr(ft, "FilePicker"):
            try:
                flet_file_picker = ft.FilePicker()

                def _picker_sonucu(e):
                    files = getattr(e, "files", None)
                    if files and len(files) > 0:
                        secilen_dosya = files[0]
                        yol = getattr(secilen_dosya, "path", None)
                        if yol:
                            gorsel_yolundan_barkod_isle(yol)
                        else:
                            barkod_foto_durum.value = "⚠️ Seçilen dosyanın yerel yolu alınamadı."
                            barkod_foto_durum.color = RENK_SEKER
                            page.update()

                if hasattr(flet_file_picker, "on_result"):
                    flet_file_picker.on_result = _picker_sonucu
                page.overlay.append(flet_file_picker)
            except Exception:
                flet_file_picker = None

        def mobil_veya_masaustu_foto_sec():
            if flet_file_picker is not None and hasattr(flet_file_picker, "pick_files"):
                try:
                    ft_image = guvenli_enum(["FilePickerFileType"], "IMAGE", None)
                    res = flet_file_picker.pick_files(
                        dialog_title="Barkod Fotoğrafı Çek / Seç",
                        allow_multiple=False,
                        file_type=ft_image,
                    ) if ft_image is not None else flet_file_picker.pick_files(
                        dialog_title="Barkod Fotoğrafı Çek / Seç",
                        allow_multiple=False,
                    )
                    if inspect.iscoroutine(res) and hasattr(page, "run_task"):
                        async def _bekle_dosya():
                            secilenler = await res
                            if secilenler and len(secilenler) > 0 and getattr(secilenler[0], "path", None):
                                gorsel_yolundan_barkod_isle(secilenler[0].path)
                        page.run_task(_bekle_dosya)
                    return
                except Exception:
                    pass

            secilen_yol = masaustu_dosya_sec_dialog()
            if secilen_yol:
                gorsel_yolundan_barkod_isle(secilen_yol)
            elif barkod_foto_yol_tf.value.strip():
                gorsel_yolundan_barkod_isle(barkod_foto_yol_tf.value)
            else:
                bildirim_goster("Dosya seçilmedi. Fotoğraf yolunu aşağıdaki kutuya yazabilirsiniz.", "#EF6C00")

        def barkod_foto_buton_tiklandi(e):
            mobil_veya_masaustu_foto_sec()

        def canli_kamera_buton_tiklandi(e):
            kamera_durdur_olayi.clear()
            barkod_foto_durum.value = "📷 Kamera başlatılıyor..."
            barkod_foto_durum.color = RENK_PROTEIN
            page.update()

            def _bulundu(kod: str):
                barkod_no_tf.value = kod
                barkod_foto_durum.value = f"✅ Kameradan okunan barkod: {kod}"
                barkod_foto_durum.color = RENK_YAG
                page.update()
                barkod_sorgula_tiklandi()

            def _durum(kod_durum: str, mesaj: str):
                barkod_foto_durum.value = mesaj
                barkod_foto_durum.color = "#EF6C00" if kod_durum == "kamera_yok" else "#546E7A"
                page.update()
                if kod_durum == "kamera_yok":
                    mobil_veya_masaustu_foto_sec()

            threading.Thread(
                target=canli_kameradan_barkod_tara,
                args=(_bulundu, _durum, kamera_durdur_olayi),
                daemon=True,
            ).start()

        # SEKME 5: SU & EGZERSİZ
        su_durum_text = ft.Text(size=14, weight=FONT_BOLD, color="#0277BD")
        egzersiz_dk_tf = zarif_input("Süre (dk)", value="30", width=90, keyboard_type=KB_NUMBER)
        egzersiz_tip_dd = zarif_dropdown("Aktivite", value="Tempolu Yürüyüş (4.3 MET)", expand=True, options=[
            ft.dropdown.Option("Tempolu Yürüyüş (4.3 MET)"),
            ft.dropdown.Option("Mat Pilates / Esneme (3.0 MET)"),
            ft.dropdown.Option("Koşu / Kardiyo (8.0 MET)"),
            ft.dropdown.Option("Bisiklet (6.0 MET)"),
            ft.dropdown.Option("Kuvvet Antrenmanı (5.0 MET)"),
        ])
        egzersiz_durum_text = ft.Text(size=13, weight=FONT_W600, color="#2E7D32")
        MET_MAP = {"Tempolu Yürüyüş (4.3 MET)": 4.3, "Mat Pilates / Esneme (3.0 MET)": 3.0,
                   "Koşu / Kardiyo (8.0 MET)": 8.0, "Bisiklet (6.0 MET)": 6.0, "Kuvvet Antrenmanı (5.0 MET)": 5.0}

        def su_ekle(ml: int):
            t_str = tarih_str_al()
            conn = sqlite3.connect(DB_NAME); cur = conn.cursor()
            cur.execute("SELECT su_ml FROM gunluk_aktivite WHERE tarih = ?", (t_str,))
            row = cur.fetchone()
            if row:
                cur.execute("UPDATE gunluk_aktivite SET su_ml = ? WHERE tarih = ?", (max(0, row[0] + ml), t_str))
            else:
                cur.execute("INSERT INTO gunluk_aktivite (tarih, su_ml) VALUES (?, ?)", (t_str, max(0, ml)))
            conn.commit(); conn.close()
            tum_ekrani_yenile()

        def egzersiz_kaydet(e):
            t_str = tarih_str_al()
            hedef = who_hedefleri_hesapla()
            dk = float(egzersiz_dk_tf.value or 0)
            yakilan = round((MET_MAP.get(egzersiz_tip_dd.value, 4.0) * 3.5 * hedef["kilo_kg"] / 200.0) * dk, 1)
            conn = sqlite3.connect(DB_NAME); cur = conn.cursor()
            cur.execute("SELECT egzersiz_dk, yakilan_kalori FROM gunluk_aktivite WHERE tarih = ?", (t_str,))
            row = cur.fetchone()
            if row:
                cur.execute("UPDATE gunluk_aktivite SET egzersiz_dk = ?, yakilan_kalori = ? WHERE tarih = ?",
                            (row[0] + int(dk), round(row[1] + yakilan, 1), t_str))
            else:
                cur.execute("INSERT INTO gunluk_aktivite (tarih, su_ml, egzersiz_dk, yakilan_kalori, egzersiz_notu) VALUES (?, 0, ?, ?, ?)",
                            (t_str, int(dk), yakilan, egzersiz_tip_dd.value))
            conn.commit(); conn.close()
            tum_ekrani_yenile()
            bildirim_goster(f"🔥 {yakilan} kcal yakım kaydedildi!", RENK_YAG)

        def aktivite_guncelle():
            hedef = who_hedefleri_hesapla()
            conn = sqlite3.connect(DB_NAME); cur = conn.cursor()
            cur.execute("SELECT su_ml, egzersiz_dk, yakilan_kalori FROM gunluk_aktivite WHERE tarih = ?", (tarih_str_al(),))
            row = cur.fetchone() or (0, 0, 0); conn.close()
            su_durum_text.value = f"💧 Su: {row[0]} ml / {hedef['su_ml']} ml"
            egzersiz_durum_text.value = f"🔥 Egzersiz: {row[1]} dk  •  Yakılan: {row[2]} kcal"

        yenile_fonksiyonlari.append(aktivite_guncelle)

        # SEKME 6: PROFİL
        mp = who_hedefleri_hesapla()
        p_ad = zarif_input("Ad Soyad", value=mp["ad"], expand=True)
        p_yas = zarif_input("Yaş", value=str(mp["yas"]), width=72, keyboard_type=KB_NUMBER)
        p_cinsiyet = zarif_dropdown("Cinsiyet", value=mp["cinsiyet"], width=105, options=[ft.dropdown.Option("Kadın"), ft.dropdown.Option("Erkek")])
        p_boy = zarif_input("Boy (cm)", value=str(mp["boy_cm"]), width=90, keyboard_type=KB_NUMBER)
        p_kilo = zarif_input("Kilo (kg)", value=str(mp["kilo_kg"]), width=90, keyboard_type=KB_NUMBER)
        p_aktivite = zarif_dropdown("Aktivite Düzeyi", value=str(mp["aktivite_katsayi"]), expand=True, options=[
            ft.dropdown.Option("1.2", "Hareketsiz"), ft.dropdown.Option("1.375", "Hafif Aktif"),
            ft.dropdown.Option("1.55", "Orta Aktif"), ft.dropdown.Option("1.725", "Çok Aktif"),
        ])
        profil_vki_kutusu = ft.Container(padding=12, border_radius=12)

        def profil_guncelle():
            h = who_hedefleri_hesapla(); vb = h["vki_bilgi"]
            profil_vki_kutusu.bgcolor = vb["arka_renk"]
            profil_vki_kutusu.border = kenarlik_yap(1.3, vb["renk"])
            profil_vki_kutusu.content = ft.Column([
                ft.Text(f"📊 DSÖ VKİ: {vb['vki']} kg/m² — {vb['kategori']}", size=13, weight=FONT_BOLD, color=vb["renk"]),
                ft.Text(vb["yorum"], size=11, color="#263238"),
                ft.Text(f"BMR: {h['bmr']} kcal • Hedef: {h['kalori']} kcal • Su: {h['su_ml']} ml", size=11, weight=FONT_BOLD, color="#37474F"),
            ], spacing=4)

        yenile_fonksiyonlari.append(profil_guncelle)

        def profil_kaydet(e):
            conn = sqlite3.connect(DB_NAME)
            conn.execute("UPDATE profil SET ad=?, yas=?, cinsiyet=?, boy_cm=?, kilo_kg=?, aktivite_katsayi=? WHERE id=1",
                         (p_ad.value.strip() or "Kullanıcı", int(p_yas.value or 22), p_cinsiyet.value or "Kadın",
                          float(p_boy.value or 165), float(p_kilo.value or 65), float(p_aktivite.value or 1.375)))
            conn.commit(); conn.close()
            tum_ekrani_yenile()
            bildirim_goster("✅ Profil ve DSÖ hedefleri güncellendi!")

        def verileri_sifirla(e):
            conn = sqlite3.connect(DB_NAME)
            conn.execute("DELETE FROM ogunler"); conn.execute("DELETE FROM gunluk_aktivite")
            conn.commit(); conn.close()
            tum_ekrani_yenile()
            bildirim_goster("🗑️ Kayıtlar sıfırlandı.", RENK_SEKER)

        # SEKMELER VE NAVİGASYON
        s1 = ft.Column([ozet_kart_alani], spacing=10, visible=True)
        s2 = ft.Column([
            sekme_gorsel_banner("Öğün Girişi & Otomatik Kalori Ölçümü", "Listeden seçin veya yemek adını yazın, kalorisi anında ölçülsün", IKON_SETI.RESTAURANT_MENU_ROUNDED, "#EF6C00", "#FFA726"),
            ft.Row([ogun_tipi_dd]),
            ft.Row([yemek_arama_tf]),
            ft.Container(
                padding=ic_bosluk_simetrik(12, 8), border_radius=10, bgcolor="#E0F2F1",
                border=kenarlik_yap(1, "#80CBC4"),
                content=ft.Row([canli_toplam_kalori_yazi], alignment=MAIN_SPACE_BETWEEN),
            ),
            *satir_gorunumleri,
            ft.Row([buton_yap("Seçilenleri Kaydet", ikon=IKON_SETI.CHECK_CIRCLE, bgcolor=RENK_ANA, color=RENK_BEYAZ, height=40, on_click=bes_satir_toplu_kaydet),
                    cerceveli_buton_yap("Temizle", ikon=IKON_SETI.REFRESH, height=40, on_click=satirlari_temizle, kenar_renk="#78909C", yazi_renk="#546E7A")], spacing=8),
            ft.Divider(height=10),
            ft.Text("Seçili Tarihin Öğünleri", size=13, weight=FONT_BOLD, color="#263238"),
            ogun_listesi_kolon,
        ], spacing=8, visible=False)
        s3 = ft.Column([
            sekme_gorsel_banner("Hazır Tabak Şablonları", "Sık tükettiğiniz menüleri tek tıkla ekleyin", IKON_SETI.DINNER_DINING_ROUNDED, "#F57F17", "#FBC02D"),
            ft.Row([sablon_ad_tf, sablon_ogun_dd], spacing=6), *sablon_gorunumleri,
            ft.Container(padding=9, border_radius=10, bgcolor="#E0F2F1", content=sablon_onizleme_text),
            ft.Row([
                cerceveli_buton_yap("Önizle", ikon=IKON_SETI.CALCULATE, on_click=lambda _: (setattr(sablon_onizleme_text, "value", f"🔥 {sablon_ozeti_hesapla()['kal']} kcal | {sablon_ozeti_hesapla()['icerik']}"), page.update())),
                buton_yap("Şablonu Kaydet", ikon=IKON_SETI.BOOKMARK_ADD, bgcolor="#F57F17", color=RENK_BEYAZ, on_click=tabak_sablonu_kaydet),
            ], spacing=8),
            ft.Divider(height=10), favori_liste_kolon,
        ], spacing=8, visible=False)
        s4 = ft.Column([
            sekme_gorsel_banner("Akıllı Barkod Okuyucu", "Kameradan okutun, fotoğraf seçin veya barkod numarası girin", IKON_SETI.QR_CODE_SCANNER, "#5E35B1", "#7E57C2"),
            ft.Container(
                padding=10, border_radius=12, bgcolor=RENK_BEYAZ, border=kenarlik_yap(1.2, "#D1C4E9"),
                content=ft.Column([
                    ft.Row([
                        buton_yap("Kameradan Tara", ikon=IKON_SETI.QR_CODE_SCANNER, bgcolor="#5E35B1", color=RENK_BEYAZ, height=38, on_click=canli_kamera_buton_tiklandi),
                        buton_yap("Fotoğraf Seç", ikon=IKON_SETI.PHOTO_CAMERA, bgcolor="#00897B", color=RENK_BEYAZ, height=38, on_click=barkod_foto_buton_tiklandi),
                        cerceveli_buton_yap("Yolu Tara", ikon=IKON_SETI.DOCUMENT_SCANNER, height=38, on_click=lambda _: gorsel_yolundan_barkod_isle(barkod_foto_yol_tf.value)),
                    ], wrap=True, spacing=6),
                    barkod_foto_yol_tf,
                    barkod_foto_durum,
                ], spacing=6),
            ),
            ft.Row([barkod_no_tf, buton_yap("Sorgula", ikon=IKON_SETI.SEARCH, bgcolor=RENK_PROTEIN, color=RENK_BEYAZ, height=38, on_click=barkod_sorgula_tiklandi)], spacing=6),
            barkod_sonuc_kutusu,
        ], spacing=8, visible=False)
        s5 = ft.Column([
            sekme_gorsel_banner("Hidrasyon & Kalori Yakımı", "Günlük su ve aktivite takibi", IKON_SETI.LOCAL_FIRE_DEPARTMENT, "#0277BD", "#039BE5"),
            ft.Container(padding=12, border_radius=12, bgcolor=RENK_BEYAZ, content=ft.Column([
                su_durum_text,
                ft.Row([buton_yap("+200 ml", ikon=IKON_SETI.LOCAL_DRINK, bgcolor=RENK_SU, color=RENK_BEYAZ, on_click=lambda _: su_ekle(200)),
                        buton_yap("+500 ml", ikon=IKON_SETI.WATER_DROP, bgcolor="#0277BD", color=RENK_BEYAZ, on_click=lambda _: su_ekle(500)),
                        cerceveli_buton_yap("-200 ml", on_click=lambda _: su_ekle(-200), kenar_renk="#90A4AE", yazi_renk="#546E7A")], wrap=True, spacing=6),
            ], spacing=8)),
            ft.Container(padding=12, border_radius=12, bgcolor=RENK_BEYAZ, content=ft.Column([
                egzersiz_durum_text, ft.Row([egzersiz_tip_dd, egzersiz_dk_tf], spacing=6),
                buton_yap("Kalori Yakımı Ekle", ikon=IKON_SETI.LOCAL_FIRE_DEPARTMENT, bgcolor=RENK_YAG, color=RENK_BEYAZ, height=40, on_click=egzersiz_kaydet),
            ], spacing=8)),
        ], spacing=10, visible=False)
        s6 = ft.Column([
            sekme_gorsel_banner("Profil & DSÖ Hedef Ayarları", "Kişisel antropometrik veriler", IKON_SETI.PERSON_ROUNDED, "#37474F", "#546E7A"),
            ft.Row([p_ad, p_yas], spacing=6), ft.Row([p_cinsiyet, p_boy, p_kilo], spacing=6), ft.Row([p_aktivite]),
            buton_yap("Profili Kaydet", ikon=IKON_SETI.SAVE, bgcolor=RENK_ANA, color=RENK_BEYAZ, height=40, on_click=profil_kaydet),
            profil_vki_kutusu, ft.Divider(height=10),
            cerceveli_buton_yap("Geçmiş Verileri Sıfırla", ikon=IKON_SETI.DELETE_FOREVER, on_click=verileri_sifirla, kenar_renk=RENK_SEKER, yazi_renk=RENK_SEKER),
        ], spacing=8, visible=False)

        sekmeler = [s1, s2, s3, s4, s5, s6]
        nav_butonlari = []
        sekme_ikonlari = [("Özet", IKON_SETI.DASHBOARD_ROUNDED), ("Öğün Ekle", IKON_SETI.RESTAURANT_ROUNDED),
                          ("Tabaklar", IKON_SETI.DINNER_DINING_ROUNDED), ("Barkod", IKON_SETI.QR_CODE_SCANNER),
                          ("Aktivite", IKON_SETI.LOCAL_FIRE_DEPARTMENT), ("Profil", IKON_SETI.PERSON_ROUNDED)]

        def sekme_sec(idx: int):
            if idx != 3:
                kamera_durdur_olayi.set()
            for i, sk in enumerate(sekmeler):
                sk.visible = (i == idx)
                aktif = (i == idx)
                nav_butonlari[i].bgcolor = RENK_ANA if aktif else RENK_BEYAZ
                nav_butonlari[i].border = None if aktif else kenarlik_yap(1, "#CFD8DC")
                nav_butonlari[i].content.controls[0].color = RENK_BEYAZ if aktif else "#455A64"
                nav_butonlari[i].content.controls[1].color = RENK_BEYAZ if aktif else "#37474F"
            page.update()

        for idx, (ad, ik) in enumerate(sekme_ikonlari):
            aktif = (idx == 0)
            nav_butonlari.append(ft.Container(
                padding=ic_bosluk_simetrik(11, 7), border_radius=10,
                bgcolor=RENK_ANA if aktif else RENK_BEYAZ, border=None if aktif else kenarlik_yap(1, "#CFD8DC"),
                on_click=lambda _, i=idx: sekme_sec(i),
                content=ft.Row([ft.Icon(ik, size=15, color=RENK_BEYAZ if aktif else "#455A64"),
                                ft.Text(ad, size=11, weight=FONT_BOLD, color=RENK_BEYAZ if aktif else "#37474F")], spacing=4, tight=True),
            ))

        ust_bar = ft.Container(
            padding=ic_bosluk_simetrik(14, 12),
            border_radius=ft.BorderRadius(0, 0, 18, 18) if hasattr(ft, "BorderRadius") else None,
            gradient=ft.LinearGradient(begin=ALIGN_CENTER_LEFT, end=ALIGN_CENTER_RIGHT, colors=["#00695C", "#00897B", "#26A69A"]),
            content=ft.Column([
                ft.Row([
                    ft.Row([
                        ft.Container(width=34, height=34, border_radius=10, bgcolor="#FF6D00", alignment=ALIGN_CENTER,
                                     content=ft.Icon(IKON_SETI.LOCAL_FIRE_DEPARTMENT, color=RENK_BEYAZ, size=20)),
                        ft.Column([ft.Text("FiTrack", size=17, weight=FONT_BOLD, color=RENK_BEYAZ),
                                   ft.Text("Beslenme & Kalori Yakımı", size=10, color="#E0F2F1")], spacing=0),
                    ], spacing=8),
                    ft.Container(
                        padding=ic_bosluk_simetrik(10, 5), border_radius=14, bgcolor="#FF6D00",
                        shadow=ft.BoxShadow(blur_radius=4, color="#26000000", offset=ft.Offset(0, 2)),
                        content=ust_seri_yazi,
                    ),
                ], alignment=MAIN_SPACE_BETWEEN),
                ft.Row([
                    ft.Container(padding=ic_bosluk_simetrik(9, 6), border_radius=8, bgcolor=RENK_BEYAZ,
                                 on_click=lambda _: (setattr(manuel_tarih_tf, "value", tarih_str_al()), bilesen_ac(tarih_sec_dialog)),
                                 content=ft.Row([ft.Icon(IKON_SETI.CALENDAR_TODAY, size=13, color=RENK_ANA_KOYU),
                                                 ft.Text("Tarih Seç", size=11, weight=FONT_BOLD, color=RENK_ANA_KOYU)], spacing=4, tight=True)),
                    ft.Container(padding=ic_bosluk_simetrik(9, 6), border_radius=8, bgcolor="#2EFFFFFF",
                                 border=kenarlik_yap(1, "#80FFFFFF"), on_click=lambda _: tarih_guncelle_yeni(datetime.date.today()),
                                 content=ft.Text("Bugün", size=11, weight=FONT_BOLD, color=RENK_BEYAZ)),
                    tarih_gosterge,
                    ft.Container(
                        padding=ic_bosluk_simetrik(7, 1), border_radius=12, bgcolor="#26FFFFFF",
                        content=ft.Row([
                            ft.Icon(IKON_SETI.VOLUME_UP, color=RENK_BEYAZ, size=13),
                            ft.Text("Sesli", size=10, weight=FONT_BOLD, color=RENK_BEYAZ),
                            sesli_uyari_switch,
                        ], spacing=2, tight=True),
                    ),
                ], wrap=True, spacing=6, alignment=MAIN_SPACE_BETWEEN),
            ], spacing=10),
        )

        tum_ekrani_yenile()

        ana_govde = ft.Column([
            ust_bar,
            ft.Container(padding=ic_bosluk_simetrik(10, 6), content=ft.Row(nav_butonlari, scroll=SCROLL_AUTO, spacing=6)),
            ft.Container(padding=ic_bosluk_simetrik(12, 6), content=ft.Column(sekmeler)),
        ], spacing=4, scroll=SCROLL_AUTO, expand=True)

        if hasattr(ft, "SafeArea"):
            page.add(ft.SafeArea(content=ana_govde, expand=True))
        else:
            page.add(ft.Container(padding=ft.padding.only(top=32), content=ana_govde, expand=True))

    except Exception:
        page.add(ft.Container(padding=16, content=ft.Text(f"Başlatma Hatası:\n{traceback.format_exc()}", color="red", size=11)))


if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)
    else:
        ft.app(target=main)