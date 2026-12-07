# Konya Ovası Şeker Pancarı Verimi: Tarla-Sezon Kayıtları (Sentetik Veri)

> ⚠️ **BU VERİ SETİ SENTETİKTİR (SİMÜLASYON).** Tüm satırlar `veri_uretici.py` tarafından sabit seed (42) ile üretilmiştir. Gerçek tarlalara, çiftçilere, şeker fabrikalarına ya da resmî istatistiklere ait **değildir**. Verim fonksiyonu agronomik mekanizmaları *taklit eder*, ancak kalibre edilmemiştir.

## 1. Problem tanımı
Konya, Türkiye'nin en büyük şeker pancarı üretim bölgesidir. Su kısıtı, toprak tuzluluğu, gübreleme ve ekim nöbeti verimi belirleyen başlıca etkenlerdir. Bu veri setindeki görev, bir tarlanın bir sezondaki **pancar verimini (ton/dekar)** tahmin etmektir.

- **Görev:** Regresyon
- **Hedef:** `verim_ton_da` (sürekli değişken)
- **Grup yapısı:** `ilce` (8 ilçe). GroupKFold ile "yeni ilçeye genelleme" test edilebilir.
- **Zaman boyutu:** `sezon` (2016–2024), `ekim_tarihi`, `hasat_tarihi`. Dosya ekim tarihine göre sıralıdır, bu yüzden TimeSeriesSplit doğrudan uygulanabilir.
- **Önerilen birincil ölçüt:** R² (yardımcı ölçütler: RMSE, MAE)

## 2. Veri nasıl üretildi?
Verim = taban değer + aşağıdaki bileşenler:

| Bileşen | Mekanizma |
|---|---|
| İlçe etkisi | İlçe bazlı sabit fark (gizli) |
| Yıl etkisi | +0,06 ton/da/yıl teknoloji trendi; 2018 ve 2021 kurak yıllar, 2023 iyi yıl |
| Su yeterliliği | (sulama × yöntem verimliliği + yağış) / bitki su ihtiyacı. Doyuran eğri: eksik suda sert kayıp, fazla suda hafif kayıp |
| Tuzluluk (EC) | **Eşik:** 4,5 dS/m üstünde doğrusal kayıp, 9 dS/m üstünde ek kayıp |
| Azot | İkinci dereceden etki, optimum yaklaşık 21 kg/da |
| Ekim nöbeti | Pancar ardından pancar ekilirse büyük kayıp (nematod). **Etkileşim:** nematoda dayanıklı çeşitte kayıp küçük |
| Kurağa toleranslı çeşit | **Etkileşim:** su eksikliğinde kaybı azaltır, bol suda geride kalır |
| Hastalık | **Etkileşim:** yağmurlama × az ilaçlama × yağışlı sezon |
| Ekim tarihi / vejetasyon süresi | Geç ekim cezası; uzun sezon avantajı (215 güne kadar) |
| Diğer | Organik madde, fosfor, pH, toprak bünyesi, tarla büyüklüğü |
| Gürültü | N(0, 0,45) |

Hedef hesaplandıktan **sonra** aykırı değerler (yazım/birim hatası) ve rastgele eksik değerler eklendi.

**Veri sızıntısı yok:** Hedeften türetilmiş bir sütun yoktur. Hasat sonrası bilgiler (şeker oranı, fabrika teslim miktarı gibi) bilerek veriye konmamıştır.

## 3. Boyut
**5.000 satır × 23 sütun** (1 ID + 2 tarih + 19 özellik + 1 hedef)

## 4. Değişken sözlüğü
| Sütun | Tür | Açıklama | Birim / Değerler | Eksik |
|---|---|---|---|---|
| `kayit_id` | ID | Kayıt kimliği (modelde **kullanılmamalı**) | TR-xxxxxx | – |
| `ilce` | Kategorik (grup) | Konya ilçesi | 8 ilçe | – |
| `sezon` | Sayısal (yıl) | Üretim sezonu | 2016–2024 | – |
| `ekim_tarihi` | Tarih | Ekim tarihi | Mart–Mayıs | – |
| `hasat_tarihi` | Tarih | Hasat tarihi | Eylül–Aralık | – |
| `ekim_alani_da` | Sayısal | Tarla büyüklüğü (aykırı değerler var) | dekar | – |
| `sulama_yontemi` | Kategorik | Sulama yöntemi | Salma / Yağmurlama / Damla | – |
| `toprak_bunyesi` | Kategorik | Toprak tekstürü | Kumlu / Tınlı / Killi | – |
| `onceki_urun` | Kategorik | Bir önceki sezonun ürünü | 5 ürün | – |
| `tohum_cesidi` | Kategorik | Pancar çeşidi (temsilî adlar) | Çeşit A/B/C/D | %2,0 |
| `kuyu_statik_seviye_m` | Sayısal | Tarlayı sulayan kuyunun su derinliği | m | %3,5 |
| `toprak_ec_dsm` | Sayısal | Toprak tuzluluğu | dS/m | %3,0 |
| `organik_madde_pct` | Sayısal | Organik madde | % | %5,0 |
| `toprak_ph` | Sayısal | Toprak pH değeri | – | %2,5 |
| `azot_kg_da` | Sayısal | Saf azot dozu (aykırı değerler var) | kg/da | – |
| `fosfor_kg_da` | Sayısal | Saf fosfor dozu | kg/da | %4,0 |
| `ilaclama_sayisi` | Sayısal (sayım) | Fungisit uygulama sayısı | adet | – |
| `sezon_yagis_mm` | Sayısal | Nisan–Ekim yağışı | mm | – |
| `yaz_ort_sicaklik_c` | Sayısal | Haziran–Ağustos ortalama sıcaklığı | °C | – |
| `sicak_gun_sayisi` | Sayısal (sayım) | 35 °C'yi aşan gün sayısı | gün | – |
| `sulama_sayisi` | Sayısal (sayım) | Sezondaki sulama sayısı | adet | – |
| `toplam_sulama_mm` | Sayısal | Verilen toplam sulama suyu (aykırı değerler var) | mm | – |
| **`verim_ton_da`** | **Hedef** | Kök verimi | ton/dekar | – |

## 5. Hedef dağılımı
| İstatistik | Değer (ton/da) |
|---|---|
| Ortalama | 5,75 |
| Standart sapma | 1,25 |
| Min / Q1 / Medyan / Q3 / Max | 0,80 / 4,98 / 5,85 / 6,62 / 9,21 |

Dağılım hafif sola çarpıktır: kurak yıllar ve tuzlu topraklar verimi aşağı çeker. İlçe başına kayıt sayısı 483 ile 809 arasındadır.

## 6. Zorluk (üretim sonrası doğrulama, 5 katlı karışık KFold, R²)
| Model | R² |
|---|---|
| Ridge | 0,659 ± 0,019 |
| RandomForest | 0,716 ± 0,015 |
| HistGradientBoosting | 0,816 ± 0,010 |

## 7. Bu değişkenler gerçekte nereden toplanabilir?
- **Türkşeker, Konya Şeker ve Pankobirlik:** sözleşmeli üretici verim kayıtları, tohum çeşidi, ekim ve hasat tarihleri
- **ÇKS ve TARSİM:** tarla alanı, ekim nöbeti
- **Toprak analiz laboratuvarları** (Tarım İl Müdürlüğü, üniversiteler): EC, pH, organik madde
- **MGM:** sezon yağışı, sıcaklık, sıcak gün sayısı
- **DSİ ve sulama birlikleri:** kuyu seviyesi, sulama programı
- **Çiftçi kayıtları ve gübre bayileri:** gübre ve ilaçlama bilgileri

## 8. Lisans önerisi
Veri için **CC BY 4.0**, üretici kod için **MIT** önerilir. Veri sentetik olduğu için kişisel veri yoktur.

## 9. Tekrar üretme
```bash
python veri_uretici.py --seed 42 --out .
```
