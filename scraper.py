"""
==============================================================================
Modül 1: Web Scraping (Veri Toplama) - scraper.py
Hedef: "Gerekli Şeyler" (gerekliseyler.com.tr) Manga Kategorisi Kazıma Aracı
==============================================================================
Bu modül:
1. Gerekli Şeyler manga kategorisi sayfalarını (sayfalama / pagination mantığıyla) gezer.
2. Her ürünün detay sayfasına giderek:
   - Kitap Adı
   - Yazar/Çizer
   - Fiyat (TL cinsinden ve sayısal formatta)
   - Ürün Linki
   - Açıklama / Arka Kapak Metni
   verilerini çeker.
3. Bot engellemelerini önlemek için gerçekçi User-Agent ve rastgele bekleme (rate-limiting) uygular.
4. Toplanan verileri 'ham_veriler.csv' dosyasına kaydeder.
"""

import os
import sys
import time
import random
import re
import argparse
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
import pandas as pd


class GerekliSeylerScraper:
    """
    Gerekli Şeyler (gerekliseyler.com.tr) e-ticaret sitesi için Manga veri toplayıcı sınıfı.
    """

    BASE_URL = "https://www.gerekliseyler.com.tr"
    MANGA_CATEGORY_URL = "https://www.gerekliseyler.com.tr/kategori/manga"

    # Gerçekçi tarayıcı başlıkları (User-Agent ve header koruması)
    DEFAULT_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://www.gerekliseyler.com.tr/",
        "Connection": "keep-alive"
    }

    def __init__(self, delay_range=(1.0, 2.5)):
        """
        Scraper başlatıcı.
        :param delay_range: İstekler arasında beklenecek (min, max) saniye aralığı.
        """
        self.session = requests.Session()
        self.session.headers.update(self.DEFAULT_HEADERS)
        self.delay_range = delay_range

    def _sleep_random(self):
        """Site tarafından rate-limit veya bot engeline takılmamak için rastgele bekler."""
        sleep_duration = random.uniform(*self.delay_range)
        time.sleep(sleep_duration)

    def fetch_page(self, url: str) -> BeautifulSoup:
        """
        Belirtilen URL'ye HTTP GET isteği atar ve BeautifulSoup nesnesi döndürür.
        Hata durumunda güvenli şekilde None döner.
        """
        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            response.encoding = response.apparent_encoding or "utf-8"
            return BeautifulSoup(response.text, "html.parser")
        except requests.exceptions.RequestException as e:
            print(f"[!] Hata: {url} sayfasına erişilemedi ({e})")
            return None

    def get_product_list_from_page(self, page_num: int = 1) -> list:
        """
        Belirtilen sayfa numarasındaki tüm manga ürün kartlarını bulur ve temel bilgileri döner.
        Ideasoft altyapısı için '?tp=sayfa_numarasi' formatı kullanılır.
        """
        page_url = self.MANGA_CATEGORY_URL if page_num == 1 else f"{self.MANGA_CATEGORY_URL}?tp={page_num}"
        print(f"\n[+] Sayfa {page_num} taranıyor: {page_url}")

        soup = self.fetch_page(page_url)
        if not soup:
            return []

        products = []
        # IdeaSoft altyapısındaki ürün kartları (div.showcase)
        cards = soup.select(".showcase")
        if not cards:
            # Alternatif seçici kontrolü
            cards = soup.select(".product-item, .product-box")

        print(f"    -> {len(cards)} adet ürün kartı tespit edildi.")

        for card in cards:
            # 1. Ürün Başlığı ve Linki
            title_tag = card.select_one(".showcase-title a") or card.select_one("a[title]")
            if not title_tag:
                continue

            product_title = title_tag.get("title", "").strip() or title_tag.get_text(strip=True)
            relative_link = title_tag.get("href", "").strip()
            product_url = urljoin(self.BASE_URL, relative_link)

            # 2. Fiyat Bilgisi (İndirimli veya normal)
            price_new_tag = card.select_one(".showcase-price-new")
            price_tag = price_new_tag or card.select_one(".showcase-price") or card.select_one(".product-price")
            raw_price = price_tag.get_text(strip=True) if price_tag else "0,00 TL"

            products.append({
                "kitap_adi": product_title,
                "fiyat_ham": raw_price,
                "urun_linki": product_url
            })

        return products

    def parse_product_detail(self, product_url: str) -> dict:
        """
        Ürünün detay sayfasına giderek 'Yazar/Çizer' ve 'Açıklama/Arka Kapak Metni' bilgilerini çeker.
        """
        soup = self.fetch_page(product_url)
        if not soup:
            return {
                "yazar_cizer": "Belirtilmemiş",
                "aciklama": ""
            }

        # 1. Açıklama / Arka Kapak Konteynerini Bulma
        # Ideasoft sitelerinde açıklama genellikle .product-detail veya [data-tab-content="1"] içinde yer alır
        detail_container = (
            soup.select_one(".product-detail")
            or soup.select_one("div[data-tab-content='1']")
            or soup.select_one("#product-detail-container")
            or soup.select_one("#tab-description")
        )

        full_text = ""
        if detail_container:
            # Paragrafları veya tüm metni al
            full_text = detail_container.get_text(separator="\n", strip=True)

        # 2. Yazar / Çizer Bilgisini Metinden veya Etiketlerden Ayıklama
        yazar_cizer = self._extract_author_and_artist(soup, full_text)

        # 3. Açıklama Metnini Temizleme (Yazar/Eser Bilgisi gibi meta verileri arka kapak özetinden ayıklayabiliriz)
        clean_description = self._clean_description(full_text)

        return {
            "yazar_cizer": yazar_cizer,
            "aciklama": clean_description
        }

    def _extract_author_and_artist(self, soup: BeautifulSoup, text: str) -> str:
        """
        HTML ve metin içerisinden Yazar / Çizer bilgilerini tablo satırları, regex ve seçicilerle bulur.
        """
        authors = []
        artists = []

        # 1. Öncelikle sayfadaki ürün özellik tablosunu (HTML table) kontrol et
        for tr in soup.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) >= 2:
                field_name = tds[0].get_text(strip=True).lower()
                field_value = tds[-1].get_text(strip=True)
                if "yazar" in field_name and field_value and field_value not in [":", "-"]:
                    authors.append(field_value)
                elif "çizer" in field_name or "cizer" in field_name:
                    if field_value and field_value not in [":", "-"]:
                        artists.append(field_value)

        # 2. Eğer tabloda bulunamadıysa, detay metni içinde "Yazar: ...", "Çizer: ..." kalıplarını ara
        if not authors:
            yazar_match = re.search(r'(?:Yazar\s*:\s*|Yazar\s*/\s*Çizer\s*:\s*)([^\n\r<]+)', text, re.IGNORECASE)
            if yazar_match:
                val = yazar_match.group(1).strip()
                if val:
                    authors.append(val)

        if not artists:
            cizer_match = re.search(r'(?:Çizer\s*:\s*)([^\n\r<]+)', text, re.IGNORECASE)
            if cizer_match:
                val = cizer_match.group(1).strip()
                if val:
                    artists.append(val)

        # 3. Eğer metinde veya tabloda doğrudan yazar/çizer yoksa marka/yayınevi bilgisine bak
        if not authors and not artists:
            brand_tag = soup.select_one(".product-brand a") or soup.select_one(".showcase-brand a")
            brand = brand_tag.get_text(strip=True) if brand_tag else ""
            if brand:
                return f"Yayınevi: {brand}"
            return "Belirtilmemiş"

        result = []
        if authors:
            # Tekrarları temizle
            unique_authors = list(dict.fromkeys(authors))
            result.append(f"Yazar: {', '.join(unique_authors)}")
        if artists:
            unique_artists = list(dict.fromkeys(artists))
            result.append(f"Çizer: {', '.join(unique_artists)}")

        return " | ".join(result)

    def _clean_description(self, text: str) -> str:
        """
        Açıklama / Arka kapak metnindeki gereksiz boşlukları, özel karakterleri düzenler.
        """
        if not text:
            return ""

        # Fazla boşluk ve satır başlarını sadeleştir
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        cleaned = " ".join(lines)
        return cleaned

    @staticmethod
    def clean_price(price_str: str) -> float:
        """
        '585,00 TL' veya '1.250,50 TL' gibi fiyat dizgilerini float sayıya dönüştürür.
        """
        if not price_str:
            return 0.0
        try:
            # Sadece rakamları, virgül ve noktayı koru
            cleaned = re.sub(r'[^\d,\.]', '', price_str)
            # Türkçe formatında binlik ayraç nokta (.), kuruş ayraç virgüldür (,)
            cleaned = cleaned.replace('.', '').replace(',', '.')
            return float(cleaned)
        except Exception:
            return 0.0

    def scrape(self, max_pages: int = 3, output_path: str = "ham_veriler.csv", limit: int = None) -> pd.DataFrame:
        """
        Belirtilen sayfa limiti boyunca tüm mangaları ve detaylarını sırayla çeker ve CSV'ye kaydeder.
        :param max_pages: Taranacak sayfa adedi.
        :param output_path: Kaydedilecek CSV dosyası.
        :param limit: Test amaçlı çekilecek maksimum ürün sayısı (None ise sayfadaki tüm ürünler).
        """
        print("=" * 60)
        print(f"[*] Gerekli Şeyler Manga Scraper Başlatıldı (Sayfa Limiti: {max_pages})")
        print("=" * 60)

        all_products = []

        # 1. Adım: Kategori Sayfalarından Ürün Kartlarını Toplama
        for page_num in range(1, max_pages + 1):
            products_on_page = self.get_product_list_from_page(page_num)
            if not products_on_page:
                print(f"[!] Sayfa {page_num} boş veya ulaşılamadı. Sayfalama sonlandırılıyor.")
                break
            all_products.extend(products_on_page)
            if limit and len(all_products) >= limit:
                all_products = all_products[:limit]
                break
            self._sleep_random()

        if limit and len(all_products) > limit:
            all_products = all_products[:limit]

        total_items = len(all_products)
        print(f"\n[+] Toplam {total_items} adet ürün listelendi. Detay sayfaları taranıyor...")

        # 2. Adım: Her Ürünün Detay Sayfasını Ziyaret Etme
        scraped_data = []
        for idx, item in enumerate(all_products, start=1):
            url = item["urun_linki"]
            title = item["kitap_adi"]
            print(f"[{idx}/{total_items}] Çekiliyor: {title[:40]}...")

            detail_info = self.parse_product_detail(url)
            numeric_price = self.clean_price(item["fiyat_ham"])

            scraped_data.append({
                "Kitap Adı": title,
                "Yazar/Çizer": detail_info["yazar_cizer"],
                "Fiyat (Metin)": item["fiyat_ham"],
                "Fiyat (TL)": numeric_price,
                "Ürün Linki": url,
                "Açıklama": detail_info["aciklama"]
            })

            # Sunucuyu yormamak ve banlanmamak için bekleme
            self._sleep_random()

        # 3. Adım: Verileri DataFrame'e Aktarma ve CSV'ye Yazma
        df = pd.DataFrame(scraped_data)
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        print("\n" + "=" * 60)
        print(f"[✓] Başarıyla tamamlandı! Toplam {len(df)} ürün '{output_path}' dosyasına kaydedildi.")
        print("=" * 60)

        return df


def main():
    parser = argparse.ArgumentParser(description="Gerekli Şeyler Manga Scraper")
    parser.add_argument(
        "--pages",
        type=int,
        default=3,
        help="Taranacak sayfa sayısı (Varsayılan: 3 sayfa, yaklaşık 120+ ürün)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Çekilecek maksimum ürün sayısı (Test amaçlı sınır belirleyebilirsiniz)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="ham_veriler.csv",
        help="Çıktı CSV dosya adı (Varsayılan: ham_veriler.csv)"
    )
    args = parser.parse_args()

    scraper = GerekliSeylerScraper()
    scraper.scrape(max_pages=args.pages, output_path=args.output, limit=args.limit)


if __name__ == "__main__":
    main()
