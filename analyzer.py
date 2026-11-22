"""
==============================================================================
Modül 2: LLM ile Analiz (LLM Analyzer) - analyzer.py
Hedef: Google Gemini API ile Manga Arka Kapak Metinlerini Sınıflandırma ve Özetleme
==============================================================================
Bu modül:
1. 'ham_veriler.csv' dosyasını okur ve açıklaması boş olan kayıtları eler.
2. Google Gemini'nin güncel SDK'sı ('google-genai') ve Pydantic Structured Output
   kullanarak her kitabın açıklama metnini analiz eder.
3. Kesin olarak JSON formatında şu alanları üretir:
   - ana_tema: (Karanlık Fantastik, Aksiyon, Bilim Kurgu, Romantik Komedi, vb.)
   - duygu_tonu: (Kasvetli, Eğlenceli, Gerilim Dolu, Melankolik, Epik, vb.)
   - hedef_kitle: ("Shounen (Genç)", "Seinen (Yetişkin)", "Genel Okuyucu")
   - kisa_ozet: (Arka kapak yazısının tek cümlelik özeti)
4. Kota sınırlarını (429) ve geçici sunucu yoğunluklarını (503) yönetir; anında ekrana basar.
5. Her kitabı anında 'analiz_edilmis_veriler.csv' dosyasına kaydeder.
"""

import os
import sys
import time
import json
import argparse
from typing import Literal, Optional
import pandas as pd
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Güncel Google GenAI SDK
from google import genai
from google.genai import types
from google.genai.errors import APIError


# ============================================================================
# Pydantic ile Kesin Yapılandırılmış Çıktı (Structured JSON Output) Şeması
# ============================================================================
class MangaClassification(BaseModel):
    """Manga analiz ve sınıflandırma şeması."""
    ana_tema: str = Field(
        description="Manganın ana teması / türü (Örn: Aksiyon, Karanlık Fantastik, Bilim Kurgu, Romantik Komedi, Psikolojik Gerilim, Doğaüstü, Macera, Spor vb.)"
    )
    duygu_tonu: str = Field(
        description="Hikayenin ve anlatımın hakim duygu tonu (Örn: Kasvetli, Eğlenceli, Gerilim Dolu, Melankolik, Epik, Sıcak, Heyecan Verici vb.)"
    )
    hedef_kitle: Literal["Shounen (Genç)", "Seinen (Yetişkin)", "Genel Okuyucu"] = Field(
        description="Manganın hedef kitlesi. Kesinlikle bu üç değerden biri olmalıdır."
    )
    kisa_ozet: str = Field(
        description="Kitabın arka kapak metninin çarpıcı, tek cümlelik ana fikri/özeti."
    )


class MangaAnalyzer:
    """
    Google Gemini API kullanarak manga metinlerini analiz eden sınıf.
    """

    # Öncelikli ve hafif/hızlı modeller (Google 3.5 Flash Lite anında yanıt verir)
    MODELS_TO_TRY = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"]

    def __init__(self, api_key: Optional[str] = None, model_name: str = "gemini-3.5-flash-lite", delay_seconds: float = 1.0):
        """
        :param api_key: Gemini API anahtarı (None verilirse ortam değişkeninden okunur).
        :param model_name: Kullanılacak model (Varsayılan: gemini-3.5-flash-lite).
        :param delay_seconds: Rate limit koruması için her istek arası bekleme saniyesi.
        """
        load_dotenv()

        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            raise ValueError(
                "[!] GEMINI_API_KEY bulunamadı veya geçersiz!\n"
                "Lütfen '.env' dosyasını açıp geçerli Gemini API anahtarınızı tanımlayın.\n"
                "API Anahtarını https://aistudio.google.com/ adresinden ücretsiz alabilirsiniz."
            )

        self.model_name = model_name
        self.delay_seconds = delay_seconds

        # Google GenAI İstemcisini Başlat
        self.client = genai.Client(api_key=self.api_key)

    def analyze_single_book(self, book_title: str, description: str, max_retries: int = 4) -> Optional[MangaClassification]:
        """
        Tek bir kitabın açıklamasını Gemini modeline göndererek sınıflandırır.
        Rate-limit (429) ve sunucu yoğunluğu (503) durumunda yedek modele geçer ve üstel bekleme uygular.
        """
        if not description or len(description.strip()) < 15:
            return None

        prompt = f"""Aşağıda bir manganın adı ve arka kapak/özet metni yer almaktadır.
Bu metni dikkatle inceleyerek mangayı sınıflandır ve tek cümlelik özetini çıkar.

Kitap Adı: {book_title}
Arka Kapak Metni:
\"\"\"
{description}
\"\"\"

Kurallar:
1. 'ana_tema': Manganın ana teması veya türü (Örn: Karanlık Fantastik, Aksiyon, Bilim Kurgu, Romantik Komedi, Psikolojik Gerilim, Macera, Spor vb.).
2. 'duygu_tonu': Metinden hissedilen duygu atmosferi (Örn: Kasvetli, Eğlenceli, Gerilim Dolu, Melankolik, Epik, Heyecan Verici vb.).
3. 'hedef_kitle': Yalnızca şu üç seçenekten birini seç: "Shounen (Genç)", "Seinen (Yetişkin)", "Genel Okuyucu".
4. 'kisa_ozet': Arka kapak yazısının ana olay örgüsünü özetleyen akıcı ve etkileyici TEK bir Türkçe cümle.
"""

        # Modeller listesi (ana model ve alternatifler)
        candidate_models = [self.model_name] + [m for m in self.MODELS_TO_TRY if m != self.model_name]

        for attempt in range(1, max_retries + 1):
            current_model = candidate_models[(attempt - 1) % len(candidate_models)]
            try:
                print(f"    ⏳ Modelden yanıt bekleniyor ({current_model})...", end="", flush=True)

                response = self.client.models.generate_content(
                    model=current_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=MangaClassification,
                        temperature=0.3
                    )
                )

                print(" [Tamamlandı]", flush=True)
                parsed_data = MangaClassification.model_validate_json(response.text)
                return parsed_data

            except APIError as api_err:
                print(" [Hata]", flush=True)
                wait_time = attempt * 4
                msg = str(api_err.message)[:60] if hasattr(api_err, "message") else str(api_err)[:60]
                print(f"    [!] API Hatası ({api_err.code}): {msg}... {wait_time} sn bekleniyor...", flush=True)
                time.sleep(wait_time)
            except Exception as e:
                print(" [Hata]", flush=True)
                print(f"    [!] Beklenmeyen Hata: {str(e)[:60]}", flush=True)
                time.sleep(attempt * 3)

        print(f"    [X] '{book_title}' için analiz tamamlanamadı (Atlandı).", flush=True)
        return None

    def analyze_dataset(
        self,
        input_csv: str = "ham_veriler.csv",
        output_csv: str = "analiz_edilmis_veriler.csv",
        limit: Optional[int] = None,
        resume: bool = True
    ) -> pd.DataFrame:
        """
        Ham veri dosyasını okuyup açıklamaları analiz eder ve anlık olarak kaydeder.
        """
        if not os.path.exists(input_csv):
            raise FileNotFoundError(f"[!] Girdi dosyası bulunamadı: '{input_csv}'. Önce 'scraper.py' çalıştırılmalıdır.")

        print("=" * 60, flush=True)
        print(f"[*] LLM Manga Analizi Başlatılıyor (Model: {self.model_name})", flush=True)
        print("=" * 60, flush=True)

        df = pd.read_csv(input_csv, encoding="utf-8-sig")
        print(f"[+] Toplam ham veri satır sayısı: {len(df)}", flush=True)

        # Açıklaması boş olan satırları filtrele
        df = df[df["Açıklama"].notna() & (df["Açıklama"].str.strip().str.len() > 15)].copy()
        print(f"[+] Açıklaması dolu olan geçerli kitap sayısı: {len(df)}", flush=True)

        if limit:
            df = df.head(limit).copy()
            print(f"[*] Sınır devrede: İlk {limit} kitap işlenecek.", flush=True)

        # Önceden kısmen analiz edilmiş veriler varsa devam etme kontrolü
        processed_links = set()
        if resume and os.path.exists(output_csv):
            try:
                existing_df = pd.read_csv(output_csv, encoding="utf-8-sig")
                if "Ürün Linki" in existing_df.columns and "ana_tema" in existing_df.columns:
                    valid_rows = existing_df[existing_df["ana_tema"].notna()]
                    processed_links = set(valid_rows["Ürün Linki"].dropna().tolist())
                    print(f"[*] Önceki analizden {len(processed_links)} adet tamamlanmış kayıt tespit edildi. Kaldığı yerden devam ediliyor...", flush=True)
            except Exception as e:
                print(f"[!] Mevcut analiz dosyası okunamadı: {e}", flush=True)

        results = []
        total_to_process = len(df)

        for idx, (_, row) in enumerate(df.iterrows(), start=1):
            title = row["Kitap Adı"]
            link = row["Ürün Linki"]
            desc = row["Açıklama"]

            # Eğer zaten daha önce analiz edildiyse atla
            if link in processed_links:
                print(f"[{idx}/{total_to_process}] Atlandı (Zaten analiz edilmiş): {title[:35]}", flush=True)
                continue

            print(f"\n[{idx}/{total_to_process}] Gemini ile Analiz Ediliyor: {title[:40]}...", flush=True)

            classification = self.analyze_single_book(title, desc)

            row_dict = row.to_dict()
            if classification:
                row_dict["ana_tema"] = classification.ana_tema
                row_dict["duygu_tonu"] = classification.duygu_tonu
                row_dict["hedef_kitle"] = classification.hedef_kitle
                row_dict["kisa_ozet"] = classification.kisa_ozet
                print(f"    ✓ Sonuç: {classification.ana_tema} | {classification.hedef_kitle} | {classification.duygu_tonu}", flush=True)
            else:
                row_dict["ana_tema"] = "Belirlenemedi"
                row_dict["duygu_tonu"] = "Belirlenemedi"
                row_dict["hedef_kitle"] = "Genel Okuyucu"
                row_dict["kisa_ozet"] = desc[:120] + "..." if desc else ""
                print(f"    ⚠️ Sınıflandırılamadı, varsayılan değer atandı.", flush=True)

            results.append(row_dict)

            # Anlık Kayıt: Her kitapta dosyayı güncelle
            current_batch_df = pd.DataFrame([row_dict])
            if os.path.exists(output_csv):
                existing_data = pd.read_csv(output_csv, encoding="utf-8-sig")
                combined = pd.concat([existing_data, current_batch_df], ignore_index=True)
                combined = combined.drop_duplicates(subset=["Ürün Linki"], keep="last")
                combined.to_csv(output_csv, index=False, encoding="utf-8-sig")
            else:
                current_batch_df.to_csv(output_csv, index=False, encoding="utf-8-sig")

            # İstekler arası kısa bekleme
            time.sleep(self.delay_seconds)

        final_df = pd.read_csv(output_csv, encoding="utf-8-sig") if os.path.exists(output_csv) else pd.DataFrame(results)
        print("\n" + "=" * 60, flush=True)
        print(f"[✓] İşlem tamamlandı! Toplam {len(final_df)} kayıt '{output_csv}' dosyasında mevcut.", flush=True)
        print("=" * 60, flush=True)
        return final_df


def main():
    parser = argparse.ArgumentParser(description="Google Gemini LLM Manga Analiz Modülü")
    parser.add_argument(
        "--input",
        type=str,
        default="ham_veriler.csv",
        help="Girdi CSV dosya adı (Varsayılan: ham_veriler.csv)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="analiz_edilmis_veriler.csv",
        help="Çıktı CSV dosya adı (Varsayılan: analiz_edilmis_veriler.csv)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Analiz edilecek maksimum kitap sayısı (Test amaçlı sınır belirleyebilirsiniz)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gemini-3.5-flash-lite",
        help="Kullanılacak Gemini modeli (Varsayılan: gemini-3.5-flash-lite)"
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.5,
        help="Her istek arası bekleme saniyesi (Varsayılan: 1.5 sn)"
    )
    args = parser.parse_args()

    try:
        analyzer = MangaAnalyzer(model_name=args.model, delay_seconds=args.delay)
        analyzer.analyze_dataset(
            input_csv=args.input,
            output_csv=args.output,
            limit=args.limit
        )
    except Exception as e:
        print(f"[!] Hata: {e}", file=sys.stderr, flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
