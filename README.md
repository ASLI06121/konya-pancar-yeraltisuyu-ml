# 🌱💧 Konya Ovası: Şeker Pancarı ve Yeraltı Suyu
### Sentetik veriyle uçtan uca sınıflandırma ve regresyon çalışması

> ⚠️ **Bu projedeki tüm veriler SENTETİKTİR (simülasyon).** Veriler `veri_uretici.py` ile sabit seed (42) kullanılarak üretilmiştir. Değişkenler arası ilişkiler; aşırı yeraltı suyu çekimi, karstik akifer, toprak tuzluluğu eşiği ve pancar-pancar ekim nöbetinde nematod kaybı gibi gerçek mekanizmaları *taklit eder*, ancak katsayılar kalibre edilmemiştir. Sonuçlar gerçek dünya kararları için kullanılmamalıdır.

| Görev | Veri | Hedef | Satır |
|---|---|---|---|
| **Sınıflandırma** | `kuyu_risk_siniflandirma.csv` | `risk_sinifi`: Stabil / Orta / Kritik (sulama kuyusunun yıllık su seviyesi düşüş riski) | 6.000 |
| **Regresyon** | `pancar_verim_tahmin.csv` | `verim_ton_da`: tarla-sezon pancar verimi (ton/dekar). Grup: ilçe, zaman: 2016–2024 | 5.000 |

---

## 📁 Dosyalar
```
├── README.md                                  ← bu dosya
├── veri_uretici.py                            ← sentetik veri üretici (seed'li, yorumlu)
├── zorluk_testi.py                            ← verinin zorluk seviyesini doğrulayan hızlı test
├── veri/
│   ├── kuyu_risk_siniflandirma.csv
│   └── pancar_verim_tahmin.csv
├── VERI_KARTI_kuyu_risk_siniflandirma.md      ← Kaggle veri kartı
├── VERI_KARTI_pancar_verim_tahmin.md          ← Kaggle veri kartı
├── notebooks/
│   ├── 01_siniflandirma_kuyu_riski.ipynb
│   └── 02_regresyon_pancar_verimi.ipynb
└── ornek_ciktilar/
    └── KAGGLE/     ciktilar_siniflandirma.zip, ciktilar_regresyon.zip   ← tam çalıştırma, raporda bunları kullanın
```

Her ZIP'in içinde şunlar bulunur: tüm tablolar (CSV) ve grafikler (PNG), `summary.json`, her dosyayı açıklayan `00_MANIFEST.md` ve raporu bir LLM'e yazdırmak için hazır bir `REPORT_PROMPT.md`. Eğitilmiş model (`nihai_model_*.joblib`) bilerek ZIP'in **dışına** kaydedilir.

---

## 🚀 Kaggle'a yükleme ve çalıştırma

### 1) Veri setlerini yükleyin
1. Kaggle → **Datasets** → **New Dataset**.
2. `kuyu_risk_siniflandirma.csv` dosyasını sürükleyin. Başlık olarak örneğin *"Konya Kuyu Su Seviyesi Riski (Sentetik)"* yazın.
3. **Create** sonrasında veri setinin sayfasında **Edit** → *About this dataset* alanına `VERI_KARTI_kuyu_risk_siniflandirma.md` dosyasının içeriğini yapıştırın. **License** olarak *CC BY 4.0* seçin.
4. Aynı işlemi `pancar_verim_tahmin.csv` ve diğer veri kartı için tekrarlayın.
   > İki CSV'yi tek bir veri setine de koyabilirsiniz. Notebook'lar dosyayı **adıyla** bulduğu için iki yol da çalışır.

### 2) Notebook'u içe aktarın
1. Kaggle → **Code** → **New Notebook** → **File → Import Notebook** → `.ipynb` dosyasını seçin.
2. Sağ panelde **Add Input** → yüklediğiniz veri setini ekleyin. Notebook dosyayı `/kaggle/input/**` altında otomatik bulur.
3. **Session options:** CPU yeterlidir. Internet açık olmasa da çalışır, çünkü XGBoost, LightGBM ve CatBoost Kaggle imajında hazır gelir.

### 3) Çalıştırın
- İlk denemede CONFIG hücresinde `"FAST_MODE": True` yapın ve **Run All** deyin. Notebook birkaç dakikada biter ve kodun ortamınızda hatasız çalıştığını gösterir.
- Ardından `"FAST_MODE": False` yapıp **Save Version → Save & Run All (Commit)** ile tam çalıştırmayı yapın.
  - Tam mod Kaggle CPU'sunda yaklaşık **25 dk (sınıflandırma)** ve **10–15 dk (regresyon)** sürdü.
- Çıktılar sağ paneldeki **Output** bölümünde görünür: `ciktilar_*.zip` ve `nihai_model_*.joblib`.

### 4) Rapor
ZIP'i açın ve `REPORT_PROMPT.md` dosyasını, ZIP içeriğiyle birlikte bir LLM'e verin. İstem, yalnızca dosyalardaki sayıları kullanmasını ve verinin sentetik olduğunu belirtmesini şart koşar.

---

## 🔁 Tekrar üretilebilirlik
```bash
python veri_uretici.py --seed 42 --out veri/     # aynı CSV'leri birebir üretir
python zorluk_testi.py veri                       # zorluk doğrulaması
```
Notebook'lar `scikit-learn ≥ 1.0` ve `pandas ≥ 1.3` ile uyumlu yazılmıştır. Eski sürümlerde `OneHotEncoder` parametre farkı otomatik olarak ele alınır. Kod scikit-learn 1.9 ve pandas 3.0 ile test edildi.

---

## 📊 Sonuçlar (Kaggle'da gerçekten çalıştırılan koddan)
Ortam: Kaggle, Python 3.13, scikit-learn 1.6.1, XGBoost + LightGBM + CatBoost dahil, `FAST_MODE=False`, 5 katlı CV. Bütün sayılar `ornek_ciktilar/KAGGLE/` içindeki `summary.json` ve CSV'lerden alınmıştır.

### Sınıflandırma: kuyu su seviyesi düşüş riski (18 model)
**Nihai model: CatBoost (ayarlı)**. CV F1-macro 0,787; seçim CV skoruna göre yapıldı.

| Test ölçütü | Değer |
|---|---|
| **F1-macro** / F1-weighted | **0,796** / 0,805 |
| Accuracy / Balanced accuracy | 0,805 / 0,789 |
| Cohen κ / ağırlıklı κ (quadratic) / MCC | 0,687 / 0,822 / 0,687 |
| ROC-AUC (OvR macro) / Log loss | 0,934 / 0,449 |

- **CV sıralaması (F1-macro):** CatBoost 0,778 › XGBoost 0,769 › GradientBoosting 0,765 › LightGBM 0,764 › HistGB 0,757 › … › LogisticRegression 0,709 › … › Dummy 0,210.
- **Friedman testi:** χ² = 82,2, p ≈ 1,6·10⁻¹⁰. Modeller arasında anlamlı fark var.
- **Hiperparametre ayarı (CV):** CatBoost 0,778 → 0,787, XGBoost 0,769 → 0,775, GradientBoosting 0,765 → 0,773.
- **En önemli değişkenler (permütasyon):** elektrik tüketimi (pompaj), yağış, sulama yöntemi, 1 km'deki kuyu sayısı, akifer tipi.
- **Hata analizi:** Hataların tamamı **komşu sınıflar** arasında (Stabil↔Orta, Orta↔Kritik). Stabil ile Kritik hiç karıştırılmadı.

### Regresyon: pancar verimi (19 model)
**Nihai model: CatBoost (ayarlı)**. CV R² 0,833.

| Test ölçütü | Değer |
|---|---|
| **R²** / düzeltilmiş R² | **0,849** / 0,843 |
| MAE / RMSE / MedAE (ton/da) | 0,396 / 0,502 / 0,337 |
| MAPE / sMAPE | %7,89 / %7,61 |

- **CV sıralaması (R²):** CatBoost 0,825 › GradientBoosting 0,821 › XGBoost 0,820 › LightGBM 0,810 › HistGB 0,805 › … › Ridge 0,649 › … › Dummy −0,004.
- **Friedman testi:** χ² = 85,3, p ≈ 1,0·10⁻¹⁰.
- **En önemli değişkenler:** toprak tuzluluğu (EC), önceki ürün (ekim nöbeti), toplam sulama, ilçe, azot.

**Doğrulama stratejisi deneyi (HistGB, R²):**

| Strateji | R² |
|---|---|
| Rastgele KFold (shuffle=True) | 0,801 |
| KFold (shuffle=False, zaman blokları) | 0,789 |
| **TimeSeriesSplit** (geçmişle eğit, gelecekte test et) | **0,720** |
| **GroupKFold** (görülmemiş ilçe) | **0,676** |

> **Ana bulgu:** Rastgele CV, modelin **gelecek sezonlarda** ve **yeni ilçelerde** göstereceği performansı belirgin biçimde iyimser gösteriyor. Gerçek kullanım senaryosuna uygun doğrulama şeması seçmek, model seçimi kadar önemli.

### Zorluk doğrulaması (`zorluk_testi.py`, veri üretiminden hemen sonra)
| Görev | Doğrusal model | RandomForest | HistGradientBoosting |
|---|---|---|---|
| Sınıflandırma (F1-macro) | LogReg 0,706 | 0,737 | 0,763 |
| Regresyon (R²) | Ridge 0,659 | 0,716 | 0,816 |

---|---|---|---|
| Sınıflandırma (F1-macro) | LogReg 0,706 | 0,737 | **0,763** |
| Regresyon (R²) | Ridge 0,659 | 0,716 | **0,816** |

### Tam çalıştırma (`FAST_MODE=False`, XGBoost/LightGBM/CatBoost olmadan; 15 ve 16 model)
**Sınıflandırma:** Nihai model **HistGradientBoosting (ayarlı)**, CV F1-macro 0,776.

| Test ölçütü | Değer |
|---|---|
| F1-macro / F1-weighted | **0,779** / 0,787 |
| Accuracy / Balanced acc. | 0,788 / 0,775 |
| Cohen κ / ağırlıklı κ / MCC | 0,660 / 0,809 / 0,660 |
| ROC-AUC (OvR macro) / Log loss | 0,926 / 0,463 |

CV sıralaması: GradientBoosting 0,764 › HistGB 0,758 › SVC 0,742 › MLP 0,739 › RF 0,729 › LogReg 0,709 … Dummy 0,210. Friedman χ²=66,7, p≈7e-9.

**Regresyon:** Nihai model **GradientBoosting (ayarlı)**, CV R² 0,824.

| Test ölçütü | Değer |
|---|---|
| R² / düzeltilmiş R² | **0,835** / 0,828 |
| MAE / RMSE / MedAE (ton/da) | 0,415 / 0,524 / 0,343 |
| MAPE / sMAPE | %8,39 / %8,19 |

CV sıralaması: GradientBoosting 0,821 › HistGB 0,802 › SVR 0,774 › MLP 0,750 › ExtraTrees 0,711 › RF 0,710 › Ridge 0,649 … Dummy −0,004.

**Doğrulama stratejisi (HistGB, R²):** rastgele KFold 0,803 · shuffle=False 0,789 · **TimeSeriesSplit 0,722** · **GroupKFold (ilçe) 0,679**

---

## 🧭 Notebook içeriği (iki görevde ortak)
1. **CONFIG** (dosya, hedef, atılacak sütunlar, tarih sütunları, seed, test oranı, CV kat sayısı, birincil ölçüt, FAST_MODE)
2. `/kaggle/input` altında CSV'yi otomatik bulma
3. **EDA:** değişken özeti, eksik değerler, dağılımlar, hedef dağılımı, Spearman korelasyonu, Cramér's V ve η², zaman ve grup yapısı
4. **Ön işleme:** `Pipeline` + `ColumnTransformer` ve sızıntı deneyi (yanlış ve doğru yöntemin karşılaştırılması)
5. **Bölme stratejileri:** hold-out, stratified, KFold, Repeated KFold, ShuffleSplit, 10 seed etkisi, test oranı etkisi. Regresyonda ayrıca `shuffle=False`, **GroupKFold (ilçe)** ve **TimeSeriesSplit**
6. **15+ model:** Dummy, doğrusal modeller, NB/LDA/QDA, KNN, DT, RF, ET, AdaBoost, GB, HistGB, SVM/SVR, MLP, XGBoost, LightGBM, CatBoost. Kurulu olmayan kütüphanenin modeli otomatik atlanır
7. Aynı CV katlarında çoklu ölçüt ve süre ölçümü, **Friedman testi**, **eşleştirilmiş t-testi** (klasik ve Nadeau–Bengio düzeltmeli)
8. Eğitim ve test karşılaştırmasıyla **aşırı öğrenme kontrolü**
9. **Hiperparametre ayarı:** parametre tablosu, validation curve'ler, GridSearchCV, en iyi 3 model için RandomizedSearchCV (öncesi/sonrası)
10. **Nihai model CV skoruna göre seçilir.** Sınıflandırmada karmaşıklık matrisi, P/R/F1 (macro/weighted), özgüllük, balanced accuracy, kappa, MCC, log loss, ROC-AUC, ROC ve PR eğrileri. Regresyonda R², düzeltilmiş R², MAE, RMSE, MAPE, sMAPE, MedAE ve artık analizi. İki görevde de öğrenme eğrisi
11. **Permütasyon önemi** ve modelin kendi önem değerleri; **hata analizi** (karışan sınıflar, en büyük hatalar, ilçe, sezon ve aylara göre hata)
12. Tüm çıktıların ZIP'lenmesi (manifest, summary.json, REPORT_PROMPT)
13. Tartışma soruları

## 📜 Lisans
Veri: **CC BY 4.0** · Kod: **MIT**
