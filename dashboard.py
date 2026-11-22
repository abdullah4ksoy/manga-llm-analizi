"""
==============================================================================
Modül 3: Görselleştirme ve Sunum (Dashboard) - dashboard.py
Hedef: Streamlit ve Plotly ile Manga Veri Analizi ve LLM Özetleri Arayüzü
==============================================================================
Bu modül:
1. 'analiz_edilmis_veriler.csv' dosyasını yükler.
2. Anahtar metrikleri (KPI Cards) sunar: Toplam Kitap, Ortalama Fiyat, Popüler Tema vb.
3. Plotly grafikleri ile görselleştirmeler sağlar:
   - Temalara Göre Dağılım (Bar Grafiği)
   - Hedef Kitle Dağılımı (Pasta / Donut Grafiği)
   - Hedef Kitleye Göre Ortalama Kitap Fiyatları Karşılaştırması
   - Duygu Tonu Dağılımı
4. Kullanıcının filtreleme yapabileceği (Hedef Kitle, Tema, Duygu Tonu, Fiyat)
   ve Yapay Zeka özetlerini interaktif kartlar ve tablo halinde inceleyebileceği
   modern bir kullanıcı arayüzü sunar.
"""

import os
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ----------------------------------------------------------------------------
# Sayfa Yapılandırması ve Tema Ayarları
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Manga AI Veri Analizi & Keşif Paneli",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Özel CSS ile Modern Arayüz Şekillendirme
st.markdown("""
<style>
    /* Ana Kart Tasarımları */
    .metric-card {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 16px 20px;
        color: #f8fafc;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        margin-bottom: 12px;
    }
    .metric-title {
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94a3b8;
        font-weight: 600;
        margin-bottom: 4px;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #38bdf8;
    }
    /* Kitap Kartları */
    .book-card {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 12px;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .book-card:hover {
        border-color: #38bdf8;
        transform: translateY(-2px);
    }
    .badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-right: 6px;
        margin-bottom: 6px;
    }
    .badge-theme { background-color: #3b82f6; color: white; }
    .badge-target { background-color: #10b981; color: white; }
    .badge-tone { background-color: #8b5cf6; color: white; }
    .badge-price { background-color: #f59e0b; color: white; }
</style>
""", unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Veri Yükleme Fonksiyonu (Cache ile Hızlı Çalışma)
# ----------------------------------------------------------------------------
@st.cache_data
def load_data(file_path: str = "analiz_edilmis_veriler.csv") -> pd.DataFrame:
    """Analiz edilmiş veri dosyasını güvenli şekilde yükler."""
    if not os.path.exists(file_path):
        return None
    try:
        df = pd.read_csv(file_path, encoding="utf-8-sig")
        # Sayısal fiyat sütunu kontrolü
        if "Fiyat (TL)" in df.columns:
            df["Fiyat (TL)"] = pd.to_numeric(df["Fiyat (TL)"], errors="coerce").fillna(0.0)
        return df
    except Exception as e:
        st.error(f"Veri yüklenirken hata oluştu: {e}")
        return None


def show_demo_sample_if_needed():
    """Analiz edilmiş dosya henüz yoksa örnek veri ile dashboardu tanıtır."""
    sample_data = {
        "Kitap Adı": [
            "Naruto 46.Cilt", "Banana Fish 1. Cilt", "Dragon Ball 3&4.Cilt",
            "Kuroko’nun Basketbolu 14. Cilt", "Another 1.&2. Dönem", "Yine Aynı Rüyayı Gördüm"
        ],
        "Yazar/Çizer": [
            "Masaşi Kişimoto", "Akimi Yoshida", "Akira Toriyama",
            "Tadatoshi Fujimaki", "Yukito Ayatsuji", "Yoru Sumino"
        ],
        "Fiyat (TL)": [180.0, 337.5, 337.5, 180.0, 412.5, 585.0],
        "Ürün Linki": ["https://www.gerekliseyler.com.tr"] * 6,
        "ana_tema": [
            "Aksiyon / Ninja", "Polisiye / Suç", "Macera / Dövüş Sanatları",
            "Spor / Basketbol", "Psikolojik Gerilim / Gizem", "Dram / Büyüme Hikayesi"
        ],
        "duygu_tonu": ["Epik", "Gerilim Dolu", "Eğlenceli", "Heyecan Verici", "Kasvetli", "Melankolik"],
        "hedef_kitle": [
            "Shounen (Genç)", "Seinen (Yetişkin)", "Shounen (Genç)",
            "Shounen (Genç)", "Seinen (Yetişkin)", "Genel Okuyucu"
        ],
        "kisa_ozet": [
            "Köyü korumak için Naruto yokken ninjalar Pain'in yıkıcı saldırısına karşı cansiperane direnir.",
            "Vietnam savaşından New York sokaklarına uzanan gizemli bir uyuşturucu ve suç çetesi savaşı başlar.",
            "Goku ve arkadaşları dünyanın en güçlü savaşçılarıyla Ejder Topları peşinde epik bir maceraya atılır.",
            "Kuroko ve Kagami, Kış Kupası'nda 'Mucizeler Kuşağı' rakiplerine karşı takım oyununun sınırlarını zorlar.",
            "Lanetli bir 3. sınıf ortamında ölümcül gizemi çözmeye çalışan Koichi, Mei ile sıra dışı bir bağ kurar.",
            "Kendi halinde bir kız çocuğu, hayatı anlamlandırmak için harabelerde sıra dışı dostlar edinir."
        ],
        "Açıklama": ["Örnek açıklama"] * 6
    }
    return pd.DataFrame(sample_data)


# ----------------------------------------------------------------------------
# Ana Dashboard Başlığı
# ----------------------------------------------------------------------------
st.title("📚 Gerekli Şeyler Manga & AI Veri Analiz Paneli")
st.markdown(
    "Bu panel, **Gerekli Şeyler** web sitesinden çekilen manga verilerini ve **Google Gemini LLM** "
    "tarafından üretilen otonom tema, hedef kitle ve özet sınıflandırmalarını sunar."
)

DATA_FILE = "analiz_edilmis_veriler.csv"
df = load_data(DATA_FILE)

is_demo = False
if df is None or len(df) == 0:
    st.warning(
        f"⚠️ **'{DATA_FILE}' dosyası henüz bulunamadı.**\n\n"
        "Projeyi tam çalıştırmak için önce `scraper.py`, ardından `analyzer.py` betiklerini çalıştırabilirsiniz.\n"
        "Şu an arayüz özelliklerini inceleyebilmeniz için **Örnek Simülasyon Verisi** gösterilmektedir."
    )
    df = show_demo_sample_if_needed()
    is_demo = True

# ----------------------------------------------------------------------------
# Kenar Çubuğu (Sidebar) - Filtreler
# ----------------------------------------------------------------------------
st.sidebar.header("🔍 Filtreleme Seçenekleri")

# 1. Hedef Kitle Filtresi
target_audiences = ["Tümü"] + sorted(list(df["hedef_kitle"].dropna().unique()))
selected_audience = st.sidebar.selectbox("Hedef Kitle:", target_audiences, index=0)

# 2. Ana Tema Filtresi
available_themes = ["Tümü"] + sorted(list(df["ana_tema"].dropna().unique()))
selected_theme = st.sidebar.selectbox("Ana Tema:", available_themes, index=0)

# 3. Duygu Tonu Filtresi
available_tones = ["Tümü"] + sorted(list(df["duygu_tonu"].dropna().unique()))
selected_tone = st.sidebar.selectbox("Duygu Tonu:", available_tones, index=0)

# 4. Fiyat Aralığı Slider'ı
min_price = float(df["Fiyat (TL)"].min()) if "Fiyat (TL)" in df.columns and len(df) > 0 else 0.0
max_price = float(df["Fiyat (TL)"].max()) if "Fiyat (TL)" in df.columns and len(df) > 0 else 1000.0

if min_price == max_price:
    max_price += 100.0

price_range = st.sidebar.slider(
    "Fiyat Aralığı (TL):",
    min_value=round(min_price, 2),
    max_value=round(max_price, 2),
    value=(round(min_price, 2), round(max_price, 2))
)

# 5. Arama Kutusu
search_query = st.sidebar.text_input("Kitap veya Yazar Ara:", placeholder="Örn: Naruto, Akira...")

# ----------------------------------------------------------------------------
# Veriyi Filtreleme
# ----------------------------------------------------------------------------
filtered_df = df.copy()

if selected_audience != "Tümü":
    filtered_df = filtered_df[filtered_df["hedef_kitle"] == selected_audience]

if selected_theme != "Tümü":
    filtered_df = filtered_df[filtered_df["ana_tema"] == selected_theme]

if selected_tone != "Tümü":
    filtered_df = filtered_df[filtered_df["duygu_tonu"] == selected_tone]

if "Fiyat (TL)" in filtered_df.columns:
    filtered_df = filtered_df[
        (filtered_df["Fiyat (TL)"] >= price_range[0]) &
        (filtered_df["Fiyat (TL)"] <= price_range[1])
    ]

if search_query:
    q = search_query.lower()
    filtered_df = filtered_df[
        filtered_df["Kitap Adı"].str.lower().str.contains(q, na=False) |
        filtered_df["Yazar/Çizer"].astype(str).str.lower().str.contains(q, na=False) |
        filtered_df["kisa_ozet"].astype(str).str.lower().str.contains(q, na=False)
    ]

# ----------------------------------------------------------------------------
# 1. BÖLÜM: Üst Metrik Kartları (KPIs)
# ----------------------------------------------------------------------------
col1, col2, col3, col4, col5 = st.columns(5)

total_books = len(filtered_df)
avg_price = filtered_df["Fiyat (TL)"].mean() if total_books > 0 and "Fiyat (TL)" in filtered_df.columns else 0.0
top_theme = filtered_df["ana_tema"].mode()[0] if total_books > 0 and not filtered_df["ana_tema"].empty else "-"
top_audience = filtered_df["hedef_kitle"].mode()[0] if total_books > 0 and not filtered_df["hedef_kitle"].empty else "-"
top_tone = filtered_df["duygu_tonu"].mode()[0] if total_books > 0 and not filtered_df["duygu_tonu"].empty else "-"

with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Toplam Kitap</div>
        <div class="metric-value">{total_books}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Ortalama Fiyat</div>
        <div class="metric-value">{avg_price:.1f} <span style="font-size: 1rem; color: #94a3b8;">TL</span></div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Lider Tema</div>
        <div class="metric-value" style="font-size: 1.2rem; color: #a78bfa;">{top_theme}</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Hedef Kitle</div>
        <div class="metric-value" style="font-size: 1.2rem; color: #34d399;">{top_audience}</div>
    </div>
    """, unsafe_allow_html=True)

with col5:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Baskın Ton</div>
        <div class="metric-value" style="font-size: 1.2rem; color: #f472b6;">{top_tone}</div>
    </div>
    """, unsafe_allow_html=True)

st.write("")

# ----------------------------------------------------------------------------
# 2. BÖLÜM: Plotly Dağılım ve Karşılaştırma Grafikleri
# ----------------------------------------------------------------------------
st.subheader("📊 Veri Analizi ve İstatistiksel Dağılımlar")

tab_graphs, tab_table, tab_cards = st.tabs(["📈 Analiz Grafikleri", "📋 Detaylı Veri Tablosu", "🗂️ Kitap & AI Özet Kartları"])

with tab_graphs:
    if total_books == 0:
        st.info("Seçili filtrelere uygun veri bulunamadı.")
    else:
        chart_col1, chart_col2 = st.columns(2)

        # 1. Grafik: Temalara Göre Kitap Dağılımı (Bar Chart)
        with chart_col1:
            theme_counts = filtered_df["ana_tema"].value_counts().reset_index()
            theme_counts.columns = ["Tema", "Kitap Sayısı"]
            fig_theme = px.bar(
                theme_counts.head(10),
                x="Kitap Sayısı",
                y="Tema",
                orientation="h",
                title="📌 En Popüler 10 Tema Dağılımı",
                color="Kitap Sayısı",
                color_continuous_scale="Teal",
                text="Kitap Sayısı"
            )
            fig_theme.update_layout(yaxis=dict(autorange="reversed"), template="plotly_dark")
            st.plotly_chart(fig_theme, use_container_width=True)

        # 2. Grafik: Hedef Kitle Dağılımı (Donut Chart)
        with chart_col2:
            audience_counts = filtered_df["hedef_kitle"].value_counts().reset_index()
            audience_counts.columns = ["Hedef Kitle", "Sayı"]
            fig_audience = px.pie(
                audience_counts,
                names="Hedef Kitle",
                values="Sayı",
                title="🎯 Hedef Kitleye Göre Manga Dağılımı",
                hole=0.45,
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            fig_audience.update_layout(template="plotly_dark")
            st.plotly_chart(fig_audience, use_container_width=True)

        chart_col3, chart_col4 = st.columns(2)

        # 3. Grafik: Hedef Kitleye Göre Ortalama Kitap Fiyatları (Bar Chart)
        with chart_col3:
            avg_price_by_target = filtered_df.groupby("hedef_kitle")["Fiyat (TL)"].mean().reset_index()
            avg_price_by_target.columns = ["Hedef Kitle", "Ortalama Fiyat (TL)"]
            fig_price = px.bar(
                avg_price_by_target,
                x="Hedef Kitle",
                y="Ortalama Fiyat (TL)",
                title="💰 Hedef Kitleye Göre Ortalama Kitap Fiyatları",
                color="Ortalama Fiyat (TL)",
                color_continuous_scale="Viridis",
                text_auto=".1f"
            )
            fig_price.update_layout(template="plotly_dark")
            st.plotly_chart(fig_price, use_container_width=True)

        # 4. Grafik: Duygu Tonu Dağılımı
        with chart_col4:
            tone_counts = filtered_df["duygu_tonu"].value_counts().reset_index()
            tone_counts.columns = ["Duygu Tonu", "Kitap Sayısı"]
            fig_tone = px.bar(
                tone_counts,
                x="Duygu Tonu",
                y="Kitap Sayısı",
                title="🎭 Duygu Tonu Dağılımı (Atmosfer)",
                color="Duygu Tonu",
                color_discrete_sequence=px.colors.qualitative.Bold
            )
            fig_tone.update_layout(template="plotly_dark", showlegend=False)
            st.plotly_chart(fig_tone, use_container_width=True)

# ----------------------------------------------------------------------------
# 3. BÖLÜM: Detaylı Tablo Sekmesi
# ----------------------------------------------------------------------------
with tab_table:
    st.markdown(f"**Toplam Gösterilen:** {len(filtered_df)} Kitap")
    display_columns = [
        col for col in ["Kitap Adı", "Yazar/Çizer", "Fiyat (TL)", "ana_tema", "hedef_kitle", "duygu_tonu", "kisa_ozet", "Ürün Linki"]
        if col in filtered_df.columns
    ]
    st.dataframe(
        filtered_df[display_columns],
        use_container_width=True,
        column_config={
            "Ürün Linki": st.column_config.LinkColumn("Ürün Sayfası", display_text="Sitede Gör"),
            "Fiyat (TL)": st.column_config.NumberColumn("Fiyat (TL)", format="%.2f TL")
        }
    )

    # Filtrelenmiş Veriyi İndirme Butonu
    csv_data = filtered_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button(
        label="📥 Filtrelenmiş Verileri CSV Olarak İndir",
        data=csv_data,
        file_name="filtrelenmis_manga_analizi.csv",
        mime="text/csv"
    )

# ----------------------------------------------------------------------------
# 4. BÖLÜM: Kitap Kartları & AI Özet İnceleme Sekmesi
# ----------------------------------------------------------------------------
with tab_cards:
    st.markdown("Aşağıdaki kartlarda Gemini tarafından çıkarılan tek cümlelik özetleri ve detayları inceleyebilirsiniz:")

    if len(filtered_df) == 0:
        st.info("Kriterlere uyan kitap bulunamadı.")
    else:
        for _, row in filtered_df.iterrows():
            kitap_adi = row.get("Kitap Adı", "İsimsiz")
            yazar = row.get("Yazar/Çizer", "Belirtilmemiş")
            fiyat = row.get("Fiyat (TL)", 0.0)
            tema = row.get("ana_tema", "Belirsiz")
            hedef = row.get("hedef_kitle", "Genel")
            ton = row.get("duygu_tonu", "Belirsiz")
            ozet = row.get("kisa_ozet", "Özet bulunamadı.")
            link = row.get("Ürün Linki", "#")
            orijinal_aciklama = row.get("Açıklama", "")

            with st.container():
                st.markdown(f"""
                <div class="book-card">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                        <div>
                            <h4 style="margin: 0; color: #f8fafc;">📖 {kitap_adi}</h4>
                            <div style="color: #94a3b8; font-size: 0.9rem; margin-top: 2px;">{yazar}</div>
                        </div>
                        <div style="font-size: 1.25rem; font-weight: 700; color: #38bdf8;">
                            {fiyat:.2f} TL
                        </div>
                    </div>
                    <div style="margin-top: 10px;">
                        <span class="badge badge-theme">🏷️ {tema}</span>
                        <span class="badge badge-target">🎯 {hedef}</span>
                        <span class="badge badge-tone">🎭 {ton}</span>
                    </div>
                    <div style="margin-top: 10px; padding: 10px; background-color: #0f172a; border-left: 3px solid #38bdf8; border-radius: 4px;">
                        <span style="font-weight: 600; color: #38bdf8;">🤖 AI Tek Cümlelik Özet:</span>
                        <div style="color: #e2e8f0; font-style: italic; margin-top: 4px;">"{ozet}"</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                with st.expander("Detayları ve Orijinal Açıklamayı Gör"):
                    st.write(f"**Doğrudan Link:** [Gerekli Şeyler Ürün Sayfası]({link})")
                    st.write("**Orijinal Arka Kapak Metni:**")
                    st.write(orijinal_aciklama if orijinal_aciklama else "Açıklama metni mevcut değil.")

                st.write("")
