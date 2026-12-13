import json
import os
import socket
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
import winsound

import pystray
import requests
from PIL import Image, ImageDraw, ImageTk

TEK_ORNEK_PORT = 54331

BG_ANA = "#0b1120"
BG_UST_BAR = "#111827"
BG_KART = "#1e293b"
BG_INPUT = "#0f172a"
BORDER_NORMAL = "#334155"
YAZI_BEYAZ = "#f8fafc"
YAZI_GRI = "#94a3b8"
YAZI_SOLUK = "#64748b"
YESIL = "#10b981"
KIRMIZI = "#ef4444"
ALTIN_RENGI = "#f59e0b"
DOLAR_RENGI = "#38bdf8"
EURO_RENGI = "#a78bfa"

APPDATA_KLASOR = os.path.join(os.getenv("LOCALAPPDATA") or os.path.expanduser("~"), "PiyasaTakip")
os.makedirs(APPDATA_KLASOR, exist_ok=True)
AYAR_DOSYASI = os.path.join(APPDATA_KLASOR, "ayarlar.json")


def kaynak_yolu(dosya_adi):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, dosya_adi)
    return os.path.join(os.path.abspath("."), dosya_adi)


def zaten_acik_mi_kontrol_et():
    soket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        soket.bind(("127.0.0.1", TEK_ORNEK_PORT))
        soket.listen(1)
        return soket
    except OSError:
        soket.close()
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as istemci:
                istemci.settimeout(1)
                istemci.connect(("127.0.0.1", TEK_ORNEK_PORT))
                istemci.sendall(b"GOSTER")
        except OSError:
            pass
        sys.exit(0)


class ErgonomikPiyasaPaneli:
    def __init__(self, root, tek_ornek_soketi):
        self.root = root
        self.tek_ornek_soketi = tek_ornek_soketi
        self.root.title("SD Piyasa Takip")
        self.root.geometry("940x640")
        self.root.configure(bg=BG_ANA)
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.tepsiye_kucult)

        self.takip_aktif = False
        self.ses_aktif = tk.BooleanVar(value=True)
        self.secili_sure = tk.StringVar(value="15 Saniye")
        self.kayitli_ayarlar = self._ayarlari_yukle()
        self.tray_icon = None

        logo_yolu = kaynak_yolu("logo.png")
        try:
            if os.path.exists(logo_yolu):
                self.icon_photo = ImageTk.PhotoImage(Image.open(logo_yolu).resize((64, 64), Image.Resampling.LANCZOS))
                self.root.iconphoto(True, self.icon_photo)
        except (OSError, tk.TclError):
            pass

        self._ust_bar_olustur()
        self._portfoy_ozet_bari_olustur()
        self._kartlar_alani_olustur()
        self._alt_durum_cubugu_olustur()
        self._sistem_tepsisi_baslat()
        threading.Thread(target=self._ikinci_acilis_dinleyicisi, daemon=True).start()
        self.root.after(200, lambda: threading.Thread(target=self._tek_sefer_guncelle, daemon=True).start())

    def _ikinci_acilis_dinleyicisi(self):
        while True:
            try:
                baglanti, _ = self.tek_ornek_soketi.accept()
                with baglanti:
                    if baglanti.recv(64) == b"GOSTER":
                        self.pencereyi_goster()
            except OSError:
                break

    def _ikon_ciz(self):
        logo_yolu = kaynak_yolu("logo.png")
        if os.path.exists(logo_yolu):
            try:
                return Image.open(logo_yolu).resize((64, 64), Image.Resampling.LANCZOS)
            except OSError:
                pass
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        cizim = ImageDraw.Draw(img)
        cizim.ellipse((4, 4, 60, 60), fill=ALTIN_RENGI, outline="#fef3c7", width=3)
        cizim.ellipse((20, 20, 44, 44), fill=BG_ANA)
        return img

    def _sistem_tepsisi_baslat(self):
        menu = pystray.Menu(
            pystray.MenuItem("Paneli Aç", self.pencereyi_goster, default=True),
            pystray.MenuItem("Çıkış", self.uygulamadan_cik),
        )
        self.tray_icon = pystray.Icon("piyasa_takip", self._ikon_ciz(), "SD Piyasa Takip", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def tepsiye_kucult(self):
        self._ayarlari_kaydet()
        self.root.withdraw()

    def pencereyi_goster(self, icon=None, item=None):
        self.root.after(0, self._pencereyi_one_getir)

    def _pencereyi_one_getir(self):
        self.root.deiconify()
        self.root.state("normal")
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(150, lambda: self.root.attributes("-topmost", False))
        self.root.focus_force()

    def uygulamadan_cik(self, icon=None, item=None):
        self.takip_aktif = False
        self._ayarlari_kaydet()
        try:
            self.tek_ornek_soketi.close()
        except OSError:
            pass
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.after(0, self.root.destroy)

    def _ust_bar_olustur(self):
        ust_bar = tk.Frame(self.root, bg=BG_UST_BAR, height=68, padx=24)
        ust_bar.pack(fill="x")
        ust_bar.pack_propagate(False)
        sol_grup = tk.Frame(ust_bar, bg=BG_UST_BAR)
        sol_grup.pack(side="left", pady=10)
        tk.Label(sol_grup, text="SD PİYASA TAKİP & PORTFÖY MERKEZİ", font=("Segoe UI", 14, "bold"), bg=BG_UST_BAR, fg=YAZI_BEYAZ).pack(anchor="w")
        tk.Label(sol_grup, text="Gram Altın • Euro • Dolar Canlı İzleme, Trend Grafiği ve Varlık Hesaplayıcı", font=("Segoe UI", 9), bg=BG_UST_BAR, fg=YAZI_GRI).pack(anchor="w")
        sag_grup = tk.Frame(ust_bar, bg=BG_UST_BAR)
        sag_grup.pack(side="right", pady=15)
        tk.Label(sag_grup, text="Sıklık:", font=("Segoe UI", 9), bg=BG_UST_BAR, fg=YAZI_GRI).pack(side="left", padx=(0, 6))
        ttk.Combobox(sag_grup, textvariable=self.secili_sure, values=["10 Saniye", "15 Saniye", "30 Saniye", "1 Dakika", "5 Dakika"], state="readonly", width=10, font=("Segoe UI", 9)).pack(side="left", padx=(0, 10))
        tk.Checkbutton(sag_grup, text="Ses", variable=self.ses_aktif, font=("Segoe UI", 9, "bold"), bg=BG_UST_BAR, fg=YAZI_BEYAZ, selectcolor=BG_INPUT, activebackground=BG_UST_BAR, activeforeground=YAZI_BEYAZ, cursor="hand2").pack(side="left", padx=(0, 10))
        self.btn_yenile = tk.Button(sag_grup, text="Güncelle", font=("Segoe UI", 9, "bold"), bg="#334155", fg=YAZI_BEYAZ, activebackground="#475569", activeforeground=YAZI_BEYAZ, relief="flat", padx=10, pady=6, cursor="hand2", command=lambda: threading.Thread(target=self._tek_sefer_guncelle, daemon=True).start())
        self.btn_yenile.pack(side="left", padx=(0, 8))
        self.btn_baslat = tk.Button(sag_grup, text="TAKİBİ BAŞLAT", font=("Segoe UI", 9, "bold"), bg=YESIL, fg="#052e16", activebackground="#059669", relief="flat", padx=14, pady=6, cursor="hand2", command=self.takibi_degistir)
        self.btn_baslat.pack(side="left")

    def _portfoy_ozet_bari_olustur(self):
        ozet_dis = tk.Frame(self.root, bg=BG_ANA, padx=28)
        ozet_dis.pack(fill="x", pady=(14, 0))
        ozet_kart = tk.Frame(ozet_dis, bg=BG_KART, padx=18, pady=10, highlightthickness=1, highlightbackground=BORDER_NORMAL)
        ozet_kart.pack(fill="x")
        tk.Label(ozet_kart, text="TOPLAM PORTFÖY DEĞERİ (CANLI):", font=("Segoe UI", 10, "bold"), bg=BG_KART, fg=YAZI_GRI).pack(side="left")
        self.lbl_toplam_portfoy = tk.Label(ozet_kart, text="0,00 ₺", font=("Segoe UI", 15, "bold"), bg=BG_KART, fg=YESIL)
        self.lbl_toplam_portfoy.pack(side="right")

    def _kartlar_alani_olustur(self):
        ana_kapsayici = tk.Frame(self.root, bg=BG_ANA, padx=20, pady=14)
        ana_kapsayici.pack(fill="both", expand=True)
        self.kartlar = {
            "GAU": self._kart_olustur(ana_kapsayici, "GAU", "GRAM ALTIN (HAS)", "GRAM / TRY", ALTIN_RENGI, 0),
            "EUR": self._kart_olustur(ana_kapsayici, "EUR", "AVRUPA PARA BİRİMİ", "EUR / TRY", EURO_RENGI, 1),
            "USD": self._kart_olustur(ana_kapsayici, "USD", "AMERİKAN DOLARI", "USD / TRY", DOLAR_RENGI, 2),
        }

    def _kart_olustur(self, ebeveyn, kod, baslik, alt_kod, vurgu_rengi, sutun):
        kart = tk.Frame(ebeveyn, bg=BG_KART, padx=16, pady=14, highlightthickness=2, highlightbackground=BORDER_NORMAL)
        kart.grid(row=0, column=sutun, padx=8, sticky="nsew")
        ebeveyn.columnconfigure(sutun, weight=1)
        tk.Frame(kart, bg=vurgu_rengi, height=3).pack(fill="x", pady=(0, 10))
        baslik_satiri = tk.Frame(kart, bg=BG_KART)
        baslik_satiri.pack(fill="x")
        tk.Label(baslik_satiri, text=baslik, font=("Segoe UI", 9, "bold"), bg=BG_KART, fg=YAZI_GRI).pack(side="left")
        tk.Label(baslik_satiri, text=alt_kod, font=("Segoe UI", 8, "bold"), bg=BG_INPUT, fg=vurgu_rengi, padx=6, pady=2).pack(side="right")
        fiyat_satiri = tk.Frame(kart, bg=BG_KART)
        fiyat_satiri.pack(fill="x", pady=(8, 6))
        lbl_fiyat = tk.Label(fiyat_satiri, text="Yükleniyor...", font=("Segoe UI", 20, "bold"), bg=BG_KART, fg=YAZI_BEYAZ)
        lbl_fiyat.pack(side="left")
        lbl_yon = tk.Label(fiyat_satiri, text="", font=("Segoe UI", 13, "bold"), bg=BG_KART, fg=YAZI_GRI)
        lbl_yon.pack(side="right", pady=(4, 0))
        grafik_canvas = tk.Canvas(kart, height=48, bg=BG_INPUT, highlightthickness=1, highlightbackground=BORDER_NORMAL)
        grafik_canvas.pack(fill="x", pady=(2, 10))
        portfoy_frame = tk.Frame(kart, bg=BG_INPUT, padx=8, pady=6)
        portfoy_frame.pack(fill="x", pady=(0, 10))
        ust_p = tk.Frame(portfoy_frame, bg=BG_INPUT)
        ust_p.pack(fill="x")
        birim_etiket = "Gram:" if kod == "GAU" else "Miktar:"
        tk.Label(ust_p, text=f"Elimdeki {birim_etiket}", font=("Segoe UI", 8, "bold"), bg=BG_INPUT, fg=YAZI_GRI).pack(side="left")
        ent_miktar = tk.Entry(ust_p, font=("Segoe UI", 9, "bold"), bg=BG_KART, fg=YAZI_BEYAZ, insertbackground=YAZI_BEYAZ, relief="flat", width=11, justify="right")
        ent_miktar.pack(side="right", ipady=2)
        ent_miktar.bind("<KeyRelease>", lambda e: self._portfoy_hesapla())
        lbl_varlik_tl = tk.Label(portfoy_frame, text="Karşılığı: 0,00 ₺", font=("Segoe UI", 8, "bold"), bg=BG_INPUT, fg=vurgu_rengi)
        lbl_varlik_tl.pack(anchor="e", pady=(4, 0))
        tk.Label(kart, text="Alt Limit (Düşerse Uyar)", font=("Segoe UI", 8, "bold"), bg=BG_KART, fg=YAZI_GRI).pack(anchor="w")
        ent_alt = tk.Entry(kart, font=("Segoe UI", 10), bg=BG_INPUT, fg=YAZI_BEYAZ, insertbackground=YAZI_BEYAZ, relief="flat", highlightthickness=1, highlightbackground=BORDER_NORMAL)
        ent_alt.pack(fill="x", pady=(3, 8), ipady=4)
        tk.Label(kart, text="Üst Limit (Çıkarsa Uyar)", font=("Segoe UI", 8, "bold"), bg=BG_KART, fg=YAZI_GRI).pack(anchor="w")
        ent_ust = tk.Entry(kart, font=("Segoe UI", 10), bg=BG_INPUT, fg=YAZI_BEYAZ, insertbackground=YAZI_BEYAZ, relief="flat", highlightthickness=1, highlightbackground=BORDER_NORMAL)
        ent_ust.pack(fill="x", pady=(3, 10), ipady=4)
        if kod in self.kayitli_ayarlar:
            ayar = self.kayitli_ayarlar[kod]
            ent_alt.insert(0, ayar.get("alt", ""))
            ent_ust.insert(0, ayar.get("ust", ""))
            ent_miktar.insert(0, ayar.get("miktar", ""))
        kart_alt = tk.Frame(kart, bg=BG_KART)
        kart_alt.pack(fill="x")
        lbl_kart_durum = tk.Label(kart_alt, text="Alarm Beklemede", font=("Segoe UI", 8), bg=BG_KART, fg=YAZI_SOLUK)
        lbl_kart_durum.pack(side="left")
        tk.Button(kart_alt, text="Sıfırla", font=("Segoe UI", 8), bg=BG_INPUT, fg=YAZI_GRI, activebackground=BORDER_NORMAL, activeforeground=YAZI_BEYAZ, relief="flat", padx=8, pady=2, cursor="hand2", command=lambda k=kod: self._alarm_sifirla(k)).pack(side="right")
        return {"frame": kart, "fiyat_label": lbl_fiyat, "yon_label": lbl_yon, "canvas": grafik_canvas, "miktar_entry": ent_miktar, "varlik_label": lbl_varlik_tl, "alt_entry": ent_alt, "ust_entry": ent_ust, "durum_label": lbl_kart_durum, "gecmis": [], "guncel_fiyat": None, "onceki_fiyat": None, "alarm_caldi": False}

    def _mini_grafik_ciz(self, kart):
        canvas = kart["canvas"]
        veriler = kart["gecmis"]
        canvas.delete("all")
        genislik = max(canvas.winfo_width(), 240)
        yukseklik = 48
        pad_x, pad_y = 8, 8
        if len(veriler) < 2:
            canvas.create_text(genislik // 2, yukseklik // 2, text="Trend verisi toplanıyor...", fill=YAZI_SOLUK, font=("Segoe UI", 8))
            return
        min_v, max_v = min(veriler), max(veriler)
        aralik = max_v - min_v if max_v != min_v else 1.0
        adim_x = (genislik - 2 * pad_x) / (len(veriler) - 1)
        noktalar = [(pad_x + i * adim_x, yukseklik - pad_y - ((deger - min_v) / aralik) * (yukseklik - 2 * pad_y)) for i, deger in enumerate(veriler)]
        cizgi_rengi = YESIL if veriler[-1] >= veriler[0] else KIRMIZI
        for ilk, son in zip(noktalar, noktalar[1:]):
            canvas.create_line(*ilk, *son, fill=cizgi_rengi, width=2, smooth=True)
        son_x, son_y = noktalar[-1]
        canvas.create_oval(son_x - 3, son_y - 3, son_x + 3, son_y + 3, fill=YAZI_BEYAZ, outline=cizgi_rengi, width=1.5)

    def _portfoy_hesapla(self):
        toplam_tl = 0.0
        for kart in self.kartlar.values():
            fiyat = kart["guncel_fiyat"]
            miktar = self._sayi_oku(kart["miktar_entry"].get())
            tutar = fiyat * miktar if fiyat is not None and miktar is not None and miktar > 0 else 0.0
            toplam_tl += tutar
            kart["varlik_label"].config(text=f"Karşılığı: {tutar:,.2f} ₺")
        self.lbl_toplam_portfoy.config(text=f"{toplam_tl:,.2f} ₺")

    def _alt_durum_cubugu_olustur(self):
        alt_bar = tk.Frame(self.root, bg=BG_UST_BAR, height=36, padx=24)
        alt_bar.pack(fill="x", side="bottom")
        alt_bar.pack_propagate(False)
        self.lbl_sistem_durum = tk.Label(alt_bar, text="Hazır • Pencereyi kapattığınızda sistem tepsisinde çalışmaya devam eder.", font=("Segoe UI", 9), bg=BG_UST_BAR, fg=YAZI_GRI)
        self.lbl_sistem_durum.pack(side="left", pady=7)
        self.lbl_son_saat = tk.Label(alt_bar, text="Son Güncelleme: --:--:--", font=("Segoe UI", 9), bg=BG_UST_BAR, fg=YAZI_SOLUK)
        self.lbl_son_saat.pack(side="right", pady=7)

    def _alarm_sifirla(self, kod):
        kart = self.kartlar[kod]
        kart["alarm_caldi"] = False
        kart["frame"].config(highlightbackground=BORDER_NORMAL)
        kart["durum_label"].config(text="Alarm Yeniden Kuruldu", fg=YAZI_GRI)
        self._ayarlari_kaydet()

    def takibi_degistir(self):
        self._ayarlari_kaydet()
        if not self.takip_aktif:
            self.takip_aktif = True
            self.btn_baslat.config(text="TAKİBİ DURDUR", bg=KIRMIZI, fg=YAZI_BEYAZ)
            self.lbl_sistem_durum.config(text="Canlı takip aktif • Arka planda izleniyor...", fg=YESIL)
            for kart in self.kartlar.values():
                if not kart["alarm_caldi"]:
                    kart["durum_label"].config(text="İzleniyor", fg=YESIL)
            threading.Thread(target=self._takip_dongusu, daemon=True).start()
        else:
            self.takip_aktif = False
            self.btn_baslat.config(text="TAKİBİ BAŞLAT", bg=YESIL, fg="#052e16")
            self.lbl_sistem_durum.config(text="Takip durduruldu.", fg=YAZI_GRI)
            for kart in self.kartlar.values():
                if not kart["alarm_caldi"]:
                    kart["durum_label"].config(text="Durduruldu", fg=YAZI_SOLUK)

    def _sure_saniye_al(self):
        harita = {"10 Saniye": 10, "15 Saniye": 15, "30 Saniye": 30, "1 Dakika": 60, "5 Dakika": 300}
        return harita.get(self.secili_sure.get(), 15)

    def _takip_dongusu(self):
        while self.takip_aktif:
            self._tek_sefer_guncelle()
            for _ in range(self._sure_saniye_al()):
                if not self.takip_aktif:
                    break
                time.sleep(1)

    def _tek_sefer_guncelle(self):
        self.root.after(0, self._ayarlari_kaydet)
        veriler = self._piyasa_verilerini_cek()
        saat = time.strftime("%H:%M:%S")
        self.root.after(0, lambda s=saat, v=veriler: self._arayuzu_toplu_guncelle(s, v))

    def _arayuzu_toplu_guncelle(self, saat, veriler):
        self.lbl_son_saat.config(text=f"Son Güncelleme: {saat}")
        for kod, deger in veriler.items():
            if deger is not None:
                self._karti_guncelle(kod, deger)
        self._portfoy_hesapla()

    def _piyasa_verilerini_cek(self):
        sonuclar = {"USD": None, "EUR": None, "GAU": None}
        try:
            r_usd = requests.get("https://api.frankfurter.app/latest?from=USD&to=TRY", timeout=8)
            r_usd.raise_for_status()
            usd_try = float(r_usd.json()["rates"]["TRY"])
            sonuclar["USD"] = usd_try
            r_eur = requests.get("https://api.frankfurter.app/latest?from=EUR&to=TRY", timeout=8)
            r_eur.raise_for_status()
            sonuclar["EUR"] = float(r_eur.json()["rates"]["TRY"])
            r_gold = requests.get("https://api.gold-api.com/price/XAU", timeout=8)
            r_gold.raise_for_status()
            ons_usd = float(r_gold.json()["price"])
            sonuclar["GAU"] = (ons_usd * usd_try) / 31.1034768
        except (requests.RequestException, KeyError, TypeError, ValueError):
            self.root.after(0, lambda: self.lbl_sistem_durum.config(text="Bağlantı gecikmesi yaşanıyor, tekrar denenecek...", fg=ALTIN_RENGI))
        return sonuclar

    def _karti_guncelle(self, kod, yeni_deger):
        kart = self.kartlar[kod]
        onceki = kart["onceki_fiyat"]
        kart["guncel_fiyat"] = yeni_deger
        kart["gecmis"].append(yeni_deger)
        if len(kart["gecmis"]) > 25:
            kart["gecmis"].pop(0)
        self._mini_grafik_ciz(kart)
        formatli = f"{yeni_deger:,.2f} ₺" if kod == "GAU" else f"{yeni_deger:.4f} ₺"
        kart["fiyat_label"].config(text=formatli)
        if onceki is not None:
            if yeni_deger > onceki:
                kart["yon_label"].config(text="▲", fg=YESIL)
            elif yeni_deger < onceki:
                kart["yon_label"].config(text="▼", fg=KIRMIZI)
            else:
                kart["yon_label"].config(text="•", fg=YAZI_SOLUK)
        kart["onceki_fiyat"] = yeni_deger
        if not self.takip_aktif:
            return
        alt_limit = self._sayi_oku(kart["alt_entry"].get())
        ust_limit = self._sayi_oku(kart["ust_entry"].get())
        alarm_mesaji = None
        if alt_limit is not None and yeni_deger <= alt_limit:
            alarm_mesaji = f"{kod} alt limitin ({alt_limit}) altına düştü!\nGüncel Fiyat: {formatli}"
            kart["frame"].config(highlightbackground=YESIL)
            kart["durum_label"].config(text="ALT LİMİT TETİKLENDİ!", fg=YESIL)
        elif ust_limit is not None and yeni_deger >= ust_limit:
            alarm_mesaji = f"{kod} üst limitin ({ust_limit}) üzerine çıktı!\nGüncel Fiyat: {formatli}"
            kart["frame"].config(highlightbackground=KIRMIZI)
            kart["durum_label"].config(text="ÜST LİMİT TETİKLENDİ!", fg=KIRMIZI)
        if alarm_mesaji and not kart["alarm_caldi"]:
            kart["alarm_caldi"] = True
            self.lbl_sistem_durum.config(text=f"ALARM: {kod} hedef fiyata ulaştı!", fg=ALTIN_RENGI)
            if self.ses_aktif.get():
                threading.Thread(target=self._alarm_sesi_cal, daemon=True).start()
            self.pencereyi_goster()
            self.root.after(100, lambda msg=alarm_mesaji: messagebox.showwarning("PİYASA ALARMI!", msg))

    @staticmethod
    def _alarm_sesi_cal():
        for _ in range(3):
            winsound.Beep(1100, 300)
            time.sleep(0.1)

    def _ayarlari_kaydet(self):
        veri = {kod: {"alt": kart["alt_entry"].get().strip(), "ust": kart["ust_entry"].get().strip(), "miktar": kart["miktar_entry"].get().strip()} for kod, kart in self.kartlar.items()}
        try:
            with open(AYAR_DOSYASI, "w", encoding="utf-8") as dosya:
                json.dump(veri, dosya, ensure_ascii=False, indent=2)
        except OSError as hata:
            mesaj = f"Ayarlar kaydedilemedi: {hata}"
            self.root.after(0, lambda m=mesaj: self.lbl_sistem_durum.config(text=m, fg=KIRMIZI))

    @staticmethod
    def _ayarlari_yukle():
        try:
            with open(AYAR_DOSYASI, "r", encoding="utf-8") as dosya:
                return json.load(dosya)
        except (OSError, json.JSONDecodeError):
            return {}

    @staticmethod
    def _sayi_oku(metin):
        metin = metin.strip().replace(",", ".")
        if not metin:
            return None
        try:
            return float(metin)
        except ValueError:
            return None


if __name__ == "__main__":
    soket = zaten_acik_mi_kontrol_et()
    pencere = tk.Tk()
    uygulama = ErgonomikPiyasaPaneli(pencere, soket)
    pencere.mainloop()
