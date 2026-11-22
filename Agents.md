Python kullanarak uçtan uca çalışan bir Web Scraping ve LLM Veri Analizi projesi geliştirmek istiyorum. Proje 3 ana modülden oluşmalı ve tamamen modüler, temiz ve yorum satırlarıyla açıklanmış bir kod yapısına sahip olmalıdır.

**Proje Hedefi:**
"Gerekli Şeyler" (gerekliseyler.com.tr) e-ticaret sitesinin Manga kategorisinden ürün verilerini çekmek, bu verileri temizlemek ve Google Gemini API kullanarak kitapların arka kapak/özet metinlerini otonom olarak analiz edip sınıflandırmak.

**Teknik Gereksinimler ve Mimari:**

1. **Modül 1: Veri Toplama (`scraper.py`)**
   - `requests` ve `BeautifulSoup` kullanarak Gerekli Şeyler'in manga kategorisi sayfalarını tara (sayfalama/pagination mantığıyla ilk 3-5 sayfayı veya belirlenen limiti gezebilsin).
   - Her ürünün detay sayfasına giderek şu verileri çek: `Kitap Adı`, `Yazar/Çizer`, `Fiyat`, `Ürün Linki` ve `Açıklama/Arka Kapak Metni`.
   - Site tarafından engellenmemek (rate-limit) için istekler arasına rastgele kısa beklemeler (`time.sleep`) ve gerçekçi bir `User-Agent` header'ı ekle.
   - Çekilen ham verileri `pandas` kullanarak `ham_veriler.csv` dosyasına kaydet.
   - *Not:* Sitenin HTML class yapısını doğrulamak için önce örnek bir istek atıp HTML yapısını kontrol eden veya esnek seçiciler (CSS selectors) kullanan bir yapı kur.

2. **Modül 2: LLM ile Analiz (`analyzer.py`)**
   - `ham_veriler.csv` dosyasını oku, açıklama metni boş olan satırları temizle.
   - `google-genai` (güncel Google Gemini SDK) ve `.env` dosyasından okunacak `GEMINI_API_KEY` kullanarak her bir kitabın açıklama metnini modele gönder.
   - Modelden her kitap için **kesin olarak JSON formatında** (Structured Output) şu sınıflandırmaları üretmesini iste:
     - `ana_tema`: (Örn: Karanlık Fantastik, Aksiyon, Bilim Kurgu, Romantik Komedi, Psikolojik Gerilim vb.)
     - `duygu_tonu`: (Örn: Kasvetli, Eğlenceli, Gerilim Dolu, Melankolik, Epik)
     - `hedef_kitle`: (Sadece şunlardan biri: "Shounen (Genç)", "Seinen (Yetişkin)", "Genel Okuyucu")
     - `kisa_ozet`: (Arka kapak yazısının tek cümlelik ana fikri)
   - API kota sınırlarına (Rate Limit) takılmamak için istekler arasına uygun bekleme süresi ekle ve hata yönetimi (`try-except`) kur.
   - Analiz sonuçlarını orijinal tabloya yeni sütunlar olarak ekleyip `analiz_edilmis_veriler.csv` olarak kaydet.

3. **Modül 3: Görselleştirme ve Sunum (`dashboard.py`)**
   - `streamlit` ve `plotly` (veya `matplotlib`) kullanarak basit, şık tek sayfalık bir web arayüzü oluştur.
   - Arayüzde `analiz_edilmis_veriler.csv` dosyasındaki verilerle şunları göster:
     - Temalara ve Hedef Kitleye göre dağılım grafikleri (Pasta/Çubuk grafik).
     - Hedef kitleye göre ortalama kitap fiyatları karşılaştırması.
     - Kullanıcının tema veya duygu tonuna göre filtreleme yapıp kitapları ve yapay zeka özetlerini inceleyebileceği interaktif bir tablo.

**Senden Beklentim:**
Önce proje klasör yapısını (`requirements.txt`, `.env.example`, ve `.py` dosyaları) planla. Ardından sırayla dosyaları oluştur. `scraper.py` dosyasını yazarken gerekliseyler.com.tr'nin canlı HTML yapısını kontrol ederek doğru etiketleri kullandığından emin ol.