# 📚 Gerekli Şeyler Manga Kazıma & LLM Destekli Veri Analiz Projesi

Bu proje, **Gerekli Şeyler** (`gerekliseyler.com.tr`) e-ticaret sitesinin Manga kategorisindeki ürünleri otonom olarak toplayan, metin içeriklerini **Google Gemini API** (LLM) ile analiz edip sınıflandıran ve sonuçları modern bir **Streamlit** paneli üzerinden interaktif grafiklerle sunan uçtan uca bir veri bilimi / yapay zeka uygulamasıdır.

---

## 🏗️ Proje Mimarisi ve Klasör Yapısı

Proje 3 temel modül ve destekleyici yapılandırma dosyalarından oluşur:

```text
├── Agents.md                   # Proje gereksinimleri ve yönergeleri
├── requirements.txt            # Proje bağımlılıkları (kütüphaneler)
├── .env.example                # Örnek ortam değişkenleri dosyası
├── .env                        # Google Gemini API anahtarınızın yer aldığı dosya
├── .gitignore                  # Git takip dışı dosyalar listesi
│
├── scraper.py                  # Modül 1: Web Scraping & Veri Toplama
├── analyzer.py                 # Modül 2: Google Gemini LLM Analizi & Sınıflandırma
├── dashboard.py                # Modül 3: Streamlit & Plotly İnteraktif Web Paneli
│
├── ham_veriler.csv             # Scraper tarafından üretilen ham veri dosyası
└── analiz_edilmis_veriler.csv  # LLM tarafından zenginleştirilmiş nihai veri dosyası
```

---

## ⚙️ Kurulum ve Hazırlık

### 1. Gerekli Kütüphanelerin Yüklenmesi
Terminalinizde aşağıdaki komutu çalıştırarak gerekli tüm Python paketlerini kurun:

```bash
pip install -r requirements.txt
```

### 2. API Anahtarının Tanımlanması
1. Proje ana dizinindeki `.env.example` dosyasının bir kopyasını oluşturup adını `.env` yapın.
2. [Google AI Studio](https://aistudio.google.com/app/apikey) adresinden ücretsiz bir API anahtarı edinin.
3. `.env` dosyası içerisine anahtarınızı ekleyin:
   ```env
   GEMINI_API_KEY=AIzaSyD...
   ```

---

## 🚀 Adım Adım Çalıştırma Kılavuzu

### 📌 Adım 1: Veri Toplama (`scraper.py`)
Manga kategorisindeki sayfaları (varsayılan: 3 sayfa) dolaşır, ürün detay sayfalarından kitap adı, fiyat, yazar/çizer ve arka kapak metnini çeker:

```bash
# Varsayılan çalıştırma (İlk 3 sayfa, ~120+ ürün):
python scraper.py

# Özel sayfa sayısı belirterek çalıştırma (Örn: 5 sayfa):
python scraper.py --pages 5
```
*Çıktı:* `ham_veriler.csv` dosyası oluşturulur.

---

### 📌 Adım 2: LLM ile Analiz ve Sınıflandırma (`analyzer.py`)
Toplanan kitapların arka kapak yazılarını `google-genai` SDK'sı üzerinden Gemini modeline gönderir. Modelden **Pydantic Structured Output** ile kesin JSON formatında şu alanları alır:
- **`ana_tema`**: (Örn: Aksiyon, Karanlık Fantastik, Bilim Kurgu, Psikolojik Gerilim)
- **`duygu_tonu`**: (Örn: Kasvetli, Eğlenceli, Melankolik, Epik)
- **`hedef_kitle`**: (Shounen (Genç), Seinen (Yetişkin), Genel Okuyucu)
- **`kisa_ozet`**: (Tek cümlelik çarpıcı hikaye özeti)

```bash
# Tüm kitapları analiz etmek için:
python analyzer.py

# Test amaçlı yalnızca ilk 10 kitabı analiz etmek için (API kotasını idareli kullanmak adına):
python analyzer.py --limit 10
```
*Özellik:* Program yarıda kesilirse tekrar çalıştırıldığında kaldığı yerden devam eder (`resume` özelliği).  
*Çıktı:* `analiz_edilmis_veriler.csv` dosyası oluşturulur.

---

### 📌 Adım 3: Görselleştirme ve Web Paneli (`dashboard.py`)
Streamlit arayüzünü başlatarak verileri grafikler, filtreler ve kartlar halinde inceleyin:

```bash
python -m streamlit run dashboard.py
```
*(Alternatif olarak `streamlit run dashboard.py` komutu da kullanılabilir).*

Panel Özellikleri:
- 📊 **Metrik Kartları:** Toplam Kitap Sayısı, Ortalama Fiyat, Lider Tema, Dominant Hedef Kitle.
- 📈 **Plotly Grafikleri:**
  - Temalara Göre Dağılım (Yatay Çubuk Grafik)
  - Hedef Kitle Dağılımı (Donut / Halka Grafik)
  - Hedef Kitleye Göre Ortalama Kitap Fiyatı Karşılaştırması
  - Duygu Tonu Dağılımı
- 🔍 **Dinamik Filtreleme:** Hedef kitle, tema, duygu tonu, fiyat aralığı slider'ı ve anlık metin arama.
- 🗂️ **AI Özet Kartları:** Her kitap için Gemini tarafından üretilen tek cümlelik ana fikir ve orijinal arka kapak yazısı.
- 📥 **CSV Dışa Aktarma:** Filtrelenmiş sonuçları tek tıkla indirme.

---

## 🛡️ Hata ve Kota Yönetimi
- **Rate-Limiting (Web Scraping):** Sitenin bot korumasına takılmamak adına istekler arasına rastgele beklemeler (`random sleep`) ve gerçekçi tarayıcı başlıkları (`User-Agent`) eklenmiştir.
- **Rate-Limiting (Gemini API):** Google Gemini ücretsiz katmanında dakikalık istek limitlerini (RPM) korumak için istekler arasına gecikme konmuş ve 429 hata durumunda `exponential backoff` mekanizması kurulmuştur.
