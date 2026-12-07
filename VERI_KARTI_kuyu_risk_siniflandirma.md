# Konya Ovası Sulama Kuyusu Su Seviyesi Düşüş Riski (Sentetik Veri)

> ⚠️ **BU VERİ SETİ SENTETİKTİR (SİMÜLASYON).** Tüm satırlar `veri_uretici.py` tarafından sabit seed (42) ile üretilmiştir. Gerçek kuyulara, çiftçilere ya da resmî ölçümlere ait **değildir**. Değişkenler arası ilişkiler gerçek mekanizmaları *taklit eder*, fakat katsayılar kalibre edilmemiştir. Sonuçlar gerçek dünyaya ilişkin politika ya da yatırım kararı için kullanılmamalıdır.

## 1. Problem tanımı
Konya Kapalı Havzası'nda yeraltı suyu seviyesi, aşırı tarımsal çekim nedeniyle her yıl düşmektedir. Karstik bölgelerde bu düşüş obruk oluşumuyla da ilişkilendirilmektedir. Bu veri setindeki görev, bir sulama kuyusunun **yıllık su seviyesi düşüş riskini** kuyu, işletme, toprak ve iklim bilgilerinden tahmin etmektir.

- **Görev:** Çok sınıflı sınıflandırma
- **Hedef:** `risk_sinifi` ∈ {`Stabil`, `Orta`, `Kritik`}
- **Önerilen birincil ölçüt:** F1-macro (sınıflar dengesiz olduğu için)

## 2. Veri nasıl üretildi?
1. Kuyu, işletme ve iklim değişkenleri gerçekçi dağılımlardan (lognormal, Poisson, normal) ve birbirine bağlı olarak üretildi. Örneğin ruhsatsız kuyular daha uzun saat çalışıyor, karstik akifer olasılığı ilçeye göre değişiyor ve 2021 kurak bir yıl.
2. Gizli (latent) bir **düşüş skoru** şu bileşenlerden oluşturuldu:
   - **Zayıf doğrusal etkiler:** pompaj (elektrik tüketiminin log'u), sulanan alan, yağış, sıcaklık, sulama yöntemi, ürün, ilçe
   - **Eşik etkileri:** yüksek pompaj, 1 km içinde ≥9 kuyu, statik seviye >110 m, yağış <270 mm, yeni kuyu (≤3 yıl)
   - **Etkileşimler:** salma sulama × kurak yıl, karstik × yoğun kuyu, karstik × pompaj, yonca × salma, damla × pancar, sığ alüvyon
   - **Gürültü:** N(0, 0.45)
3. Skor kantillere bölünerek 3 sınıf oluşturuldu: yaklaşık %46 / %36 / %18.
4. Hedef hesaplandıktan **sonra** veriye gerçekçi kusurlar eklendi: aykırı değerler (birim/yazım hatası) ve rastgele eksik değerler (MCAR).

**Veri sızıntısı yok:** Hiçbir sütun hedefin kendisi ya da hedeften türetilmiş bir değer değildir. `elektrik_tuketimi_mwh` sütunu yaklaşık olarak `pompa_gucu_kw × yillik_calisma_saati` ilişkisini taşır. Bu bir sızıntı değil, gereksiz tekrar (redundancy) örneğidir ve EDA'da korelasyon olarak görülür.

## 3. Boyut
**6.000 satır × 20 sütun** (1 ID + 1 tarih + 17 özellik + 1 hedef)

## 4. Değişken sözlüğü
| Sütun | Tür | Açıklama | Birim / Değerler | Eksik |
|---|---|---|---|---|
| `kuyu_id` | ID | Kuyu kimliği (modelde **kullanılmamalı**) | KY-xxxxx | – |
| `olcum_tarihi` | Tarih | Ekim ayı seviye ölçüm tarihi | 2015–2024 | – |
| `ilce` | Kategorik | Konya ilçesi | 8 ilçe | – |
| `akifer_tipi` | Kategorik | Akifer türü | Karstik / Alüvyon | – |
| `kuyu_yasi_yil` | Sayısal | Kuyunun yaşı | yıl (1–40) | – |
| `kuyu_derinligi_m` | Sayısal | Kuyu derinliği | m | – |
| `statik_seviye_m` | Sayısal | Sezon başı yüzeyden suya derinlik | m | %4,0 |
| `pompa_gucu_kw` | Sayısal | Pompa gücü (aykırı değerler var) | kW | – |
| `ruhsat_durumu` | Kategorik | DSİ ruhsatı | Ruhsatlı / Ruhsatsız | – |
| `yillik_calisma_saati` | Sayısal | Pompanın yıllık çalışma süresi (aykırı değerler var) | saat | %3,0 |
| `elektrik_tuketimi_mwh` | Sayısal | Yıllık pompaj elektriği | MWh | – |
| `sulanan_alan_da` | Sayısal | Kuyudan sulanan alan (aykırı değerler var) | dekar | – |
| `sulama_yontemi` | Kategorik | Baskın sulama yöntemi | Salma / Yağmurlama / Damla | – |
| `baskin_urun` | Kategorik | Kuyudan sulanan ana ürün | 5 ürün | – |
| `toprak_bunyesi` | Kategorik | Toprak tekstürü | Kumlu / Tınlı / Killi | %2,5 |
| `yakin_kuyu_sayisi_1km` | Sayısal (sayım) | 1 km yarıçaptaki diğer kuyular | adet | – |
| `yagis_mm` | Sayısal | Yıllık yağış | mm | %2,0 |
| `ort_sicaklik_c` | Sayısal | Yıllık ortalama sıcaklık | °C | – |
| `buharlasma_mm` | Sayısal | Yıllık buharlaşma | mm | %5,0 |
| **`risk_sinifi`** | **Hedef** | Yıllık su seviyesi düşüş riski | Stabil / Orta / Kritik | – |

## 5. Hedef dağılımı
| Sınıf | Adet | Oran |
|---|---|---|
| Stabil | 2.760 | %46 |
| Orta | 2.160 | %36 |
| Kritik | 1.080 | %18 |

## 6. Zorluk (üretim sonrası doğrulama, 5 katlı tabakalı CV, F1-macro)
| Model | F1-macro |
|---|---|
| LogisticRegression | 0,706 ± 0,014 |
| RandomForest | 0,737 ± 0,016 |
| HistGradientBoosting | 0,763 ± 0,017 |

## 7. Bu değişkenler gerçekte nereden toplanabilir?
- **DSİ:** kuyu ruhsat kayıtları, kuyu derinliği, gözlem kuyusu seviye ölçümleri
- **MGM:** yağış, sıcaklık ve buharlaşma (Konya, Karapınar, Ereğli istasyonları)
- **MEDAŞ:** tarımsal sulama abonelerinin elektrik tüketimi (pompaj için vekil değişken)
- **ÇKS (Çiftçi Kayıt Sistemi) ve Tarım İl Müdürlüğü:** ekili ürün ve alan
- **MTA ve AFAD:** akifer tipi, obruk envanteri
- **Toprak analiz laboratuvarları:** toprak bünyesi

## 8. Lisans önerisi
**CC BY 4.0.** Veri sentetik olduğu için kişisel veri ya da gizlilik riski yoktur. Kaynak gösterilerek serbestçe kullanılabilir. Üretici kod için **MIT** lisansı önerilir.

## 9. Tekrar üretme
```bash
python veri_uretici.py --seed 42 --out .
```
