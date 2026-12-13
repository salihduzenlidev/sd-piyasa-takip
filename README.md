# SD Piyasa Takip & Portföy Merkezi

**Gram Altın (HAS), Euro ve Amerikan Doları** kurlarını canlı olarak takip eden; canlı trend grafikleri, portföy hesaplayıcısı ve çift yönlü hedef alarm sistemi sunan modern Windows masaüstü uygulaması.

## Öne Çıkan Özellikler

- **Canlı piyasa takibi:** Gram Altın (`GAU/TRY`), Euro (`EUR/TRY`) ve Dolar (`USD/TRY`) verilerini seçilebilir aralıklarla (10 saniye–5 dakika) günceller.
- **Canlı trend grafikleri:** Her varlık kartında son 25 okumaya ait fiyat hareketlerini yükseliş/düşüş rengine göre gösterir.
- **Portföy hesaplayıcı:** Girilen Gram Altın, Euro ve Dolar miktarlarının anlık TL karşılığını ve toplam portföyü hesaplar.
- **Çift yönlü hedef alarmı:** Her kur için ayrı alt ve üst limit tanımlanabilir. Hedefe ulaşılınca sesli ve görsel uyarı verir; gizliyse pencereyi öne getirir.
- **Sistem tepsisi:** Pencere kapatıldığında uygulama arka planda çalışmayı sürdürür.
- **Tek örnek koruması:** Uygulama yeniden başlatılmaya çalışıldığında ikinci kopyayı açmak yerine mevcut pencereyi gösterir.
- **Ayarların saklanması:** Miktarlar ve alarm limitleri `%LOCALAPPDATA%\PiyasaTakip\ayarlar.json` konumunda saklanır.

## Teknolojiler

- Python 3.10+
- Tkinter, `requests`, `pystray`, `Pillow`
- Paketleme: PyInstaller

## Kurulum ve Çalıştırma

Projeyi klonlayıp bağımlılıkları yükleyin:

```bash
git clone https://github.com/salihduzenlidev/sd-piyasa-takip.git
cd sd-piyasa-takip
pip install -r requirements.txt
python piyasa_paneli.pyw
```

Uygulama Windows içindir (`winsound` ve sistem tepsisi entegrasyonu kullanır).

## Tek Dosyalık EXE Oluşturma

```bash
py -m PyInstaller --onefile --windowed --name="SD Piyasa Takip" piyasa_paneli.pyw
```

Oluşan dosya `dist/` klasöründe bulunur.

## Proje Yapısı

```text
sd-piyasa-takip/
├── index.html
├── .github/workflows/pages.yml
├── piyasa_paneli.pyw
├── requirements.txt
├── .gitignore
└── README.md
```

## GitHub Pages

Statik tanıtım sayfası `index.html` dosyasından oluşturulur. Depo ayarlarında **Settings → Pages → Build and deployment → Source** bölümünden **GitHub Actions** seçildiğinde, `main` dalına her gönderim sayfayı otomatik yayımlar:

`https://salihduzenlidev.github.io/sd-piyasa-takip/`

Bu sayfa masaüstü uygulamasını tanıtır; Tkinter uygulamasının kendisi Windows'ta çalışır.
