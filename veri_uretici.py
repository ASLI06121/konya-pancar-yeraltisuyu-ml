# -*- coding: utf-8 -*-
"""
veri_uretici.py
===============================================================================
Konya Ovası – Şeker Pancarı ve Yeraltı Suyu  |  SENTETİK (SİMÜLASYON) VERİ ÜRETİCİ
===============================================================================

ÖNEMLİ: Bu dosyanın ürettiği veriler GERÇEK DEĞİLDİR. Değişkenler ve aralarındaki
ilişkiler; Konya Kapalı Havzası'nda bilinen tarımsal/hidrolojik mekanizmaları
(aşırı yeraltı suyu çekimi, salma sulama kayıpları, karstik akiferde hızlı düşüş,
toprak tuzluluğunun verimi eşik üstünde sert düşürmesi, pancar-pancar ekim
nöbetinde nematod kaybı vb.) TAKLİT edecek şekilde elle tasarlanmış bir
simülasyondan üretilir. Katsayılar literatürden "esinlenilmiş" ama kalibre
EDİLMEMİŞTİR; sonuçlar gerçek dünya için çıkarım amacıyla kullanılmamalıdır.

Üretilen iki veri seti:
  1) kuyu_risk_siniflandirma.csv  -> SINIFLANDIRMA
       Y = risk_sinifi  {Stabil, Orta, Kritik}
       (sulama kuyusunun yıllık su seviyesi düşüş riski)
  2) pancar_verim_tahmin.csv      -> TAHMİN (regresyon)
       Y = verim_ton_da (tarla-sezon bazında şeker pancarı verimi, ton/dekar)
       Grup yapısı: ilce  |  Zaman boyutu: sezon, ekim_tarihi, hasat_tarihi

Hedef değişkenler şu bileşenlerin toplamıyla üretilir:
  doğrusal etkiler + eşik (kırılma) etkileri + değişkenler arası etkileşimler
  + grup/yıl etkileri + rastgele gürültü

Kullanım:
    python veri_uretici.py                 # varsayılan seed=42, ./ klasörüne yazar
    python veri_uretici.py --seed 7 --out veri/
"""

import argparse
import os

import numpy as np
import pandas as pd

# -----------------------------------------------------------------------------
# GENEL AYARLAR
# -----------------------------------------------------------------------------
VARSAYILAN_SEED = 42
N_SINIF = 6000      # sınıflandırma satır sayısı (5.000–10.000 aralığında)
N_REG = 5000        # regresyon satır sayısı   (3.000–10.000 aralığında)

# Konya Kapalı Havzası'ndaki örnek ilçeler.
# Her ilçeye "gizli" bir etki atanır (gerçek değerler değil, senaryo gereği).
ILCELER = ["Karapınar", "Ereğli", "Çumra", "Cihanbeyli", "Kadınhanı",
           "Altınekin", "Sarayönü", "Emirgazi"]
ILCE_OLASILIK = [0.16, 0.15, 0.17, 0.12, 0.10, 0.10, 0.10, 0.10]

# İlçe gizli etkileri (sınıflandırma: düşüş eğilimi; regresyon: verim farkı)
ILCE_DUSUS_ETKI = {"Karapınar": 0.55, "Ereğli": 0.45, "Çumra": 0.10,
                   "Cihanbeyli": 0.05, "Kadınhanı": -0.15, "Altınekin": 0.20,
                   "Sarayönü": -0.25, "Emirgazi": 0.30}
ILCE_VERIM_ETKI = {"Karapınar": -0.45, "Ereğli": 0.15, "Çumra": 0.60,
                   "Cihanbeyli": -0.20, "Kadınhanı": 0.05, "Altınekin": 0.25,
                   "Sarayönü": 0.10, "Emirgazi": -0.30}

# Karstik akifer olasılığı ilçeye göre değişir (Karapınar–Ereğli obruk bölgesi)
KARSTIK_OLASILIK = {"Karapınar": 0.75, "Ereğli": 0.55, "Çumra": 0.30,
                    "Cihanbeyli": 0.35, "Kadınhanı": 0.25, "Altınekin": 0.40,
                    "Sarayönü": 0.20, "Emirgazi": 0.60}


def _std(x):
    """Bir diziyi z-skoruna çevirir (ortalama 0, std 1)."""
    x = np.asarray(x, dtype=float)
    return (x - np.nanmean(x)) / np.nanstd(x)


def _eksik_ekle(df, sutun, oran, rng):
    """Belirtilen sütunun rastgele `oran` kadarını NaN yapar (MCAR eksiklik)."""
    idx = rng.choice(df.index, size=int(round(len(df) * oran)), replace=False)
    df.loc[idx, sutun] = np.nan


# =============================================================================
# 1) SINIFLANDIRMA VERİSİ: KUYU YILLIK SEVİYE DÜŞÜŞ RİSKİ
# =============================================================================
def uret_siniflandirma(n=N_SINIF, seed=VARSAYILAN_SEED, gurultu=0.45):
    """
    Her satır: bir sulama kuyusunun bir ölçüm yılındaki kaydı.
    Gizli (latent) bir 'yıllık düşüş eğilimi' skoru hesaplanır, gürültü eklenir
    ve skor kantillere göre 3 risk sınıfına bölünür.
    """
    rng = np.random.default_rng(seed)
    df = pd.DataFrame()

    # --- Kimlik ve zaman -----------------------------------------------------
    df["kuyu_id"] = [f"KY-{i:05d}" for i in rng.permutation(n) + 10000]
    yil = rng.integers(2015, 2025, n)                       # 2015–2024
    gun = rng.integers(0, 30, n)                            # Ekim ayı ölçümü
    df["olcum_tarihi"] = pd.to_datetime(
        [f"{y}-10-01" for y in yil]) + pd.to_timedelta(gun, unit="D")

    # --- Konum / jeoloji -----------------------------------------------------
    df["ilce"] = rng.choice(ILCELER, n, p=ILCE_OLASILIK)
    karstik_p = df["ilce"].map(KARSTIK_OLASILIK).to_numpy()
    df["akifer_tipi"] = np.where(rng.random(n) < karstik_p, "Karstik", "Alüvyon")

    # --- Kuyu özellikleri ----------------------------------------------------
    df["kuyu_yasi_yil"] = rng.integers(1, 41, n)
    # Eski kuyular genelde daha sığ açılmıştır
    df["kuyu_derinligi_m"] = np.clip(
        rng.normal(160, 45, n) - 1.2 * df["kuyu_yasi_yil"] + 0, 40, 400).round(0)
    # Statik seviye (yüzeyden suya derinlik): derin kuyu + karstik -> daha derin
    df["statik_seviye_m"] = np.clip(
        0.45 * df["kuyu_derinligi_m"] + rng.normal(10, 14, n)
        + 8 * (df["akifer_tipi"] == "Karstik"), 5, 350).round(1)
    df["pompa_gucu_kw"] = np.clip(rng.lognormal(np.log(55), 0.45, n), 7.5, 250).round(1)
    df["ruhsat_durumu"] = np.where(rng.random(n) < 0.72, "Ruhsatlı", "Ruhsatsız")
    # Ruhsatsız kuyular daha çok çalıştırılıyor (sayaç/kota denetimi yok)
    df["yillik_calisma_saati"] = np.clip(
        rng.normal(1500, 450, n) + 250 * (df["ruhsat_durumu"] == "Ruhsatsız"),
        200, 4000).round(0)
    df["elektrik_tuketimi_mwh"] = (
        df["pompa_gucu_kw"] * df["yillik_calisma_saati"] / 1000
        * rng.normal(1.0, 0.08, n)).round(1)

    # --- Tarımsal kullanım ---------------------------------------------------
    df["sulanan_alan_da"] = np.clip(rng.lognormal(np.log(180), 0.6, n), 10, 2500).round(0)
    df["sulama_yontemi"] = rng.choice(["Salma", "Yağmurlama", "Damla"], n,
                                      p=[0.30, 0.45, 0.25])
    df["baskin_urun"] = rng.choice(
        ["Şeker pancarı", "Mısır", "Buğday", "Ayçiçeği", "Yonca"], n,
        p=[0.30, 0.20, 0.25, 0.12, 0.13])
    df["toprak_bunyesi"] = rng.choice(["Kumlu", "Tınlı", "Killi"], n, p=[0.25, 0.45, 0.30])
    df["yakin_kuyu_sayisi_1km"] = rng.poisson(5.5, n)

    # --- İklim (yıl + ilçe ortak bileşen + yerel sapma) ---------------------
    yil_yagis = {y: v for y, v in zip(range(2015, 2025),
                 rng.normal(320, 45, 10))}
    yil_yagis[2021] = 215.0   # senaryo gereği kurak yıl
    df["yagis_mm"] = np.clip([yil_yagis[y] for y in yil] + rng.normal(0, 35, n),
                             120, 600).round(0)
    df["ort_sicaklik_c"] = (11.8 + 0.06 * (yil - 2015) + rng.normal(0, 0.7, n)
                            + 0.6 * (yil == 2021)).round(1)
    df["buharlasma_mm"] = (1150 + 45 * (df["ort_sicaklik_c"] - 11.8)
                           - 0.4 * (df["yagis_mm"] - 320) + rng.normal(0, 60, n)).round(0)

    # -------------------------------------------------------------------------
    # GİZLİ DÜŞÜŞ SKORU (latent)  -> hedef buradan türetilir
    # -------------------------------------------------------------------------
    cekim = np.log(df["elektrik_tuketimi_mwh"].clip(lower=1))   # su çekimi vekili
    yontem_etki = df["sulama_yontemi"].map({"Salma": 0.50, "Yağmurlama": 0.0,
                                            "Damla": -0.45})
    urun_etki = df["baskin_urun"].map({"Şeker pancarı": 0.30, "Mısır": 0.40,
                                       "Buğday": -0.45, "Ayçiçeği": -0.20,
                                       "Yonca": 0.45})
    toprak_etki = df["toprak_bunyesi"].map({"Kumlu": 0.20, "Tınlı": 0.0, "Killi": -0.15})
    karstik = (df["akifer_tipi"] == "Karstik").astype(float)
    yakin = df["yakin_kuyu_sayisi_1km"].to_numpy()

    z_cekim = _std(cekim)
    statik = df["statik_seviye_m"].to_numpy()
    yagis = df["yagis_mm"].to_numpy()
    salma = (df["sulama_yontemi"] == "Salma").to_numpy()

    skor = (
        # doğrusal etkiler (bilerek ZAYIF tutuldu)
        0.20 * z_cekim
        + 0.15 * _std(df["sulanan_alan_da"].clip(upper=1500))
        - 0.20 * _std(yagis)
        + 0.20 * _std(df["ort_sicaklik_c"])
        + 0.5 * yontem_etki + 0.5 * urun_etki + toprak_etki
        + df["ilce"].map(ILCE_DUSUS_ETKI)
        + 0.25 * (df["ruhsat_durumu"] == "Ruhsatsız")
        # eşik etkileri (kırılma noktaları)
        + 0.90 * (z_cekim > 0.6)                      # yüksek pompaj eşiği
        + 0.95 * (yakin >= 9)                         # kuyu yoğunluğu eşiği
        + 0.85 * (statik > 110)                       # zaten tükenmiş akifer
        + 0.60 * (yagis < 270)                        # kurak yıl eşiği
        - 0.50 * (df["kuyu_yasi_yil"] <= 3)           # yeni (genelde izinli/sayaçlı)
        # etkileşimler
        + 0.95 * (salma & (yagis < 300))              # kurak yılda salma sulama
        + 0.90 * karstik * (yakin >= 7)               # karstik + yoğun kuyu
        + 0.60 * z_cekim * karstik                    # karstikte çekim daha etkili
        + 0.70 * ((df["baskin_urun"] == "Yonca") & salma)
        - 0.60 * ((df["sulama_yontemi"] == "Damla") & (df["baskin_urun"] == "Şeker pancarı"))
        - 0.70 * ((statik < 45) & (karstik == 0))     # sığ alüvyon: hızlı beslenme
    ).to_numpy(dtype=float)

    skor = skor + rng.normal(0, gurultu, n)           # rastgele gürültü

    # Kantillere göre sınıflar: ~%46 Stabil, ~%36 Orta, ~%18 Kritik
    q1, q2 = np.quantile(skor, [0.46, 0.82])
    df["risk_sinifi"] = np.select([skor <= q1, skor <= q2],
                                  ["Stabil", "Orta"], default="Kritik")

    # --- Gerçekçilik: aykırı değerler ve eksik veriler ------------------------
    # (Hedef hesaplandıktan SONRA ekleniyor: sahada ölçüm/kayıt hatası gibi)
    ayk = rng.choice(n, 12, replace=False)
    df.loc[ayk[:4], "pompa_gucu_kw"] = [950.0, 1200.0, 880.0, 999.0]   # birim hatası (W/kW)
    df.loc[ayk[4:8], "yillik_calisma_saati"] = [8760, 8700, 9999, 8760]
    df.loc[ayk[8:12], "sulanan_alan_da"] = [12000, 15500, 9800, 20000]  # m² yerine da

    for sutun, oran in [("statik_seviye_m", 0.04), ("yillik_calisma_saati", 0.03),
                        ("toprak_bunyesi", 0.025), ("yagis_mm", 0.02),
                        ("buharlasma_mm", 0.05)]:
        _eksik_ekle(df, sutun, oran, rng)

    df = df.sample(frac=1, random_state=seed).reset_index(drop=True)
    df["olcum_tarihi"] = df["olcum_tarihi"].dt.strftime("%Y-%m-%d")
    return df


# =============================================================================
# 2) REGRESYON VERİSİ: TARLA-SEZON ŞEKER PANCARI VERİMİ
# =============================================================================
def uret_regresyon(n=N_REG, seed=VARSAYILAN_SEED, gurultu=0.45):
    """
    Her satır: bir tarlanın bir sezondaki pancar üretim kaydı.
    Verim (ton/da) = taban + ilçe + yıl + su yeterliliği (doyuran eğri)
                     + tuzluluk eşiği + azot (ikinci derece) + ekim nöbeti ...
                     + etkileşimler + gürültü
    """
    rng = np.random.default_rng(seed + 1)
    df = pd.DataFrame()

    df["kayit_id"] = [f"TR-{i:06d}" for i in rng.permutation(n) + 100000]
    df["ilce"] = rng.choice(ILCELER, n, p=ILCE_OLASILIK)
    sezon = rng.integers(2016, 2025, n)                     # 2016–2024
    df["sezon"] = sezon

    # --- Tarihler -------------------------------------------------------------
    ekim_doy = np.clip(rng.normal(98, 9, n), 75, 130).round().astype(int)       # ~Nisan başı
    vejet = np.clip(rng.normal(195, 14, n), 150, 235).round().astype(int)       # vejetasyon süresi
    ekim = pd.to_datetime([f"{y}-01-01" for y in sezon]) + pd.to_timedelta(ekim_doy - 1, unit="D")
    hasat = ekim + pd.to_timedelta(vejet, unit="D")
    df["ekim_tarihi"] = ekim
    df["hasat_tarihi"] = hasat

    # --- Tarla / işletme ------------------------------------------------------
    df["ekim_alani_da"] = np.clip(rng.lognormal(np.log(45), 0.7, n), 3, 800).round(1)
    df["sulama_yontemi"] = rng.choice(["Salma", "Yağmurlama", "Damla"], n, p=[0.22, 0.50, 0.28])
    df["toprak_bunyesi"] = rng.choice(["Kumlu", "Tınlı", "Killi"], n, p=[0.22, 0.48, 0.30])
    df["onceki_urun"] = rng.choice(["Buğday", "Arpa", "Mısır", "Şeker pancarı", "Ayçiçeği"], n,
                                   p=[0.38, 0.17, 0.15, 0.15, 0.15])
    df["tohum_cesidi"] = rng.choice(["Çeşit-A (standart)", "Çeşit-B (yüksek şeker)",
                                     "Çeşit-C (nematoda dayanıklı)", "Çeşit-D (kurağa toleranslı)"],
                                    n, p=[0.35, 0.25, 0.20, 0.20])
    df["kuyu_statik_seviye_m"] = np.clip(rng.normal(75, 30, n)
                                         + 20 * (df["ilce"].isin(["Karapınar", "Ereğli"])), 8, 250).round(1)

    # --- Toprak analizi -------------------------------------------------------
    df["toprak_ec_dsm"] = np.clip(rng.gamma(2.2, 1.25, n), 0.3, 14).round(2)   # tuzluluk
    df["organik_madde_pct"] = np.clip(rng.normal(1.6, 0.45, n), 0.4, 3.5).round(2)
    df["toprak_ph"] = np.clip(rng.normal(7.9, 0.25, n), 7.0, 8.7).round(2)

    # --- Gübre / bakım --------------------------------------------------------
    df["azot_kg_da"] = np.clip(rng.normal(20, 5.5, n), 4, 40).round(1)
    df["fosfor_kg_da"] = np.clip(rng.normal(9, 3, n), 0, 20).round(1)
    df["ilaclama_sayisi"] = rng.poisson(2.2, n)

    # --- İklim (sezon ortak + yerel) -----------------------------------------
    sezon_yagis = {y: v for y, v in zip(range(2016, 2025), rng.normal(140, 30, 9))}
    sezon_yagis[2021] = 70.0
    df["sezon_yagis_mm"] = np.clip([sezon_yagis[y] for y in sezon] + rng.normal(0, 22, n), 20, 320).round(0)
    df["yaz_ort_sicaklik_c"] = (22.8 + 0.07 * (sezon - 2016) + 0.9 * (sezon == 2021)
                                + rng.normal(0, 0.8, n)).round(1)
    df["sicak_gun_sayisi"] = np.clip(np.round(
        6 + 3.2 * (df["yaz_ort_sicaklik_c"] - 22.8) + rng.normal(0, 3, n)), 0, 45).astype(int)

    # Sulama: yönteme ve kuyu derinliğine bağlı (derin kuyu -> pahalı pompaj -> az sulama)
    sulama_say = (rng.poisson(9, n) + 2 * (df["sulama_yontemi"] == "Damla")
                  - (df["kuyu_statik_seviye_m"] > 110).astype(int) * rng.integers(1, 4, n))
    df["sulama_sayisi"] = np.clip(sulama_say, 2, 22)
    mm_per = df["sulama_yontemi"].map({"Salma": 75, "Yağmurlama": 55, "Damla": 38})
    df["toplam_sulama_mm"] = np.clip(df["sulama_sayisi"] * mm_per * rng.normal(1, 0.15, n), 80, 1400).round(0)

    # -------------------------------------------------------------------------
    # VERİM FONKSİYONU
    # -------------------------------------------------------------------------
    verimlilik = df["sulama_yontemi"].map({"Salma": 0.55, "Yağmurlama": 0.75, "Damla": 0.92})
    etkin_su = df["toplam_sulama_mm"] * verimlilik + 0.6 * df["sezon_yagis_mm"]
    ihtiyac = 620 + 22 * (df["yaz_ort_sicaklik_c"] - 22.8) + 6 * df["sicak_gun_sayisi"]
    oran = (etkin_su / ihtiyac).clip(0.2, 1.6)
    kurak_tol = (df["tohum_cesidi"] == "Çeşit-D (kurağa toleranslı)")
    # Doyuran (concave) su-verim eğrisi; kurağa toleranslı çeşitte daha yumuşak
    su_etki = np.where(oran < 1,
                       -3.6 * (1 - oran) ** 1.3 * np.where(kurak_tol, 0.6, 1.0),
                       -0.6 * (oran - 1) ** 2)                 # aşırı sulama hafif zarar

    ec = df["toprak_ec_dsm"]
    ec_etki = -0.75 * np.clip(ec - 4.5, 0, None) - 0.10 * np.clip(ec - 9, 0, None) ** 1.5  # eşik

    n_doz = df["azot_kg_da"]
    azot_etki = -0.006 * (n_doz - 21) ** 2 + 0.6                # optimum ~21 kg/da

    pancar_ardi = (df["onceki_urun"] == "Şeker pancarı")
    nematod_dir = (df["tohum_cesidi"] == "Çeşit-C (nematoda dayanıklı)")
    nobet_etki = (np.where(pancar_ardi, np.where(nematod_dir, -0.35, -1.40), 0)
                  + 0.25 * (df["onceki_urun"] == "Buğday") + 0.15 * (df["onceki_urun"] == "Arpa"))

    ekim_etki = -0.035 * np.clip(ekim_doy - 95, 0, None)        # geç ekim cezası
    vejet_etki = 0.012 * np.clip(vejet, None, 215) - 0.012 * 195  # uzun sezon (215 güne kadar)

    hastalik = (df["sulama_yontemi"] == "Yağmurlama") & (df["ilaclama_sayisi"] <= 1) & (df["sezon_yagis_mm"] > 150)
    hastalik_etki = -0.70 * hastalik                           # Cercospora benzeri yaprak lekesi

    yil_etki = 0.06 * (sezon - 2016) + pd.Series(sezon).map(
        {2018: -0.25, 2021: -0.35, 2023: 0.20}).fillna(0).to_numpy()

    verim = (
        6.4
        + df["ilce"].map(ILCE_VERIM_ETKI).to_numpy()
        + yil_etki
        + su_etki
        + ec_etki.to_numpy()
        + azot_etki.to_numpy()
        + nobet_etki
        + ekim_etki + vejet_etki
        + hastalik_etki.to_numpy()
        + 0.35 * (df["organik_madde_pct"] - 1.6)
        + 0.03 * (df["fosfor_kg_da"] - 9)
        + df["toprak_bunyesi"].map({"Kumlu": -0.30, "Tınlı": 0.15, "Killi": 0.0}).to_numpy()
        + 0.25 * (df["tohum_cesidi"] == "Çeşit-B (yüksek şeker)").to_numpy()
        - 0.20 * (df["toprak_ph"] - 7.9)
        # küçük tarlada bakım daha iyi, çok büyükte mekanizasyon avantajı (U şekli, hafif)
        + 0.10 * np.cos(np.log(df["ekim_alani_da"]) - np.log(45))
        - 0.25 * (kurak_tol & (oran >= 1))                     # bol suda toleranslı çeşit geride
    )
    verim = verim + rng.normal(0, gurultu, n)
    df["verim_ton_da"] = np.clip(verim, 0.8, None).round(3)

    # --- Gerçekçilik: aykırı değer + eksik veri -------------------------------
    ayk = rng.choice(n, 10, replace=False)
    df.loc[ayk[:4], "ekim_alani_da"] = [4500.0, 6200.0, 5100.0, 7800.0]      # yazım hatası
    df.loc[ayk[4:7], "azot_kg_da"] = [180.0, 210.0, 150.0]                    # kg/ha ile karışmış
    df.loc[ayk[7:10], "toplam_sulama_mm"] = [5200.0, 4800.0, 6100.0]

    for sutun, oran_ in [("organik_madde_pct", 0.05), ("toprak_ec_dsm", 0.03),
                         ("fosfor_kg_da", 0.04), ("tohum_cesidi", 0.02),
                         ("kuyu_statik_seviye_m", 0.035), ("toprak_ph", 0.025)]:
        _eksik_ekle(df, sutun, oran_, rng)

    df = df.sort_values(["ekim_tarihi", "kayit_id"]).reset_index(drop=True)  # zaman sıralı
    df["ekim_tarihi"] = df["ekim_tarihi"].dt.strftime("%Y-%m-%d")
    df["hasat_tarihi"] = df["hasat_tarihi"].dt.strftime("%Y-%m-%d")
    return df


def main():
    ap = argparse.ArgumentParser(description="Konya pancar/yeraltı suyu sentetik veri üretici")
    ap.add_argument("--seed", type=int, default=VARSAYILAN_SEED)
    ap.add_argument("--out", type=str, default=".")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    d1 = uret_siniflandirma(seed=args.seed)
    d2 = uret_regresyon(seed=args.seed)
    p1 = os.path.join(args.out, "kuyu_risk_siniflandirma.csv")
    p2 = os.path.join(args.out, "pancar_verim_tahmin.csv")
    d1.to_csv(p1, index=False, encoding="utf-8")
    d2.to_csv(p2, index=False, encoding="utf-8")

    print(f"[OK] {p1}: {d1.shape}")
    print(d1["risk_sinifi"].value_counts(normalize=True).round(3).to_string())
    print(f"[OK] {p2}: {d2.shape}")
    print(d2["verim_ton_da"].describe().round(3).to_string())


if __name__ == "__main__":
    main()
