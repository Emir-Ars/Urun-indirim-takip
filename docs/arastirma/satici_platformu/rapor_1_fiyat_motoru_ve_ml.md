# Fiyat takipçisini satıcı karar motoruna dönüştürmek

## Özet

Satış verisi yokken savunulabilir bir fiyat önerisi mümkün. Bunun için ticari repricer'ların ortak iskeletini kopyalamak yeterli: **referans rakip seçilir, buna bir fark (offset) eklenir, sonuç taban ve tavan arasına kırpılır ve "rakip yok", "rakip tabanın altında" gibi durumlar için açık yedek kurallar tanımlanır.** Amazon, Repricer.com ve BQool'un belgeleri bu yapıyı açıkça tarif ediyor ([kaynak](https://support.repricer.com/how-competitor-rules-work), [kaynak](https://www.bqool.com/products/rule-based-repricing-central/)). Bu yapının akademik dayanağı da var. Amazon'da Buy Box'ı en çok açıklayan değişken, fiyatın en düşük teklife uzaklığı ve oranı (özellik önemi toplamı ≈0,69). Buna rağmen en ucuz satıcı Buy Box'ı yalnızca **%60** oranında kazanıyor ([kaynak](https://www.khoury.northeastern.edu/home/cbw/static/pdf/amazon-www16.pdf)). Projenizdeki 7 günlük düşüş olasılığı (π), eksik olan talep sinyalinin yerini tutar. Talep tahmini yapmaz, ama "bu fiyat konumu ne kadar süre geçerli kalır?" sorusunu cevaplar.

Satıcıya özel ikinci ML hedefi olarak **7 gün sonraki piyasa minimum oranının P10/P50/P90 kantilleri** öneriliyor. Bu kantiller conformalized quantile regression (CQR) ile kalibre edilir. Bu hedef 22 bin satırın hepsini kullanır, pinball loss gibi uygun bir skor kuralı vardır ve doğrudan fiyat bandına çevrilir. API tarafında çözüm şöyle: `202 Accepted` + `Location` + `/jobs/{id}` durum kaynağı, PostgreSQL'de `FOR UPDATE SKIP LOCKED` ile iş tablosu, ayrı bir worker konteyneri ve `scrape.lock` yerine `pg_try_advisory_lock`. Bunun için Redis ya da Celery gerekmiyor. UI'da en güçlü kanıt, olasılığı **sayılabilir sıklıklarla** göstermeyi destekliyor ("10 benzer durumun ~3'ünde"). Aralığı ise sert kenarlı bant olarak değil, dağılım olarak göstermek gerekiyor.

Etiketleme kuralı: **[K]** = kaynakta geçen sayı veya davranış. **[Ö]** = bu rapor için önerilen başlangıç parametresi. [Ö] değerleri projenin kendi geçmiş verisi üzerinde ayarlanmalı. Trendyol ve Hepsiburada Buybox ağırlıkları yayımlanmıyor. Telefon kategorisi komisyon oranları bu araştırmada doğrulanmadı ve kullanıcıdan girdi olarak alınmalı.

## 1. Satıcı fiyat öneri motoru

### Repricer iskeleti: referans + fark + kırpma + yedek dallar

Bütün belgelenmiş araçlar aynı adımlara indirgenebiliyor. Amazon Automate Pricing'de minimum fiyat **zorunlu**, maksimum ise isteğe bağlı **[K]** ([kaynak](https://sell.amazon.com/blog/automate-pricing-rules)). Repricer.com'un varsayılan kuralı "rakibin 1 cent altı". Yardım sayfasındaki örnek 0,02 altı kullanıyor. Birden fazla rakip kuralı eşleşirse **en düşük aday fiyat kazanır** ve karşılaştırma kargo dahil fiyatla yapılır **[K]** ([kaynak](https://support.repricer.com/how-competitor-rules-work)). BQool "tek satıcı sizsiniz", "Buy Box bastırıldı", "rakipler hariç tutuldu" ve "tüm rakipler Min'in altında / Max'in üstünde / karışık" durumlarını ayrı senaryolar olarak ele alıyor **[K]** ([kaynak](https://support.bqool.com/hc/en-us/articles/360019576034-FAQ-What-happens-if-the-Competition-found-outside-Min-and-Max-Prices-Settings)). Sınırların neden zorunlu olduğunu iki tarihî örnek gösteriyor. 2011'de iki sınırsız repricer bir kitabı **3,5 milyon doları aşan** fiyata çıkardı. 2014'te bir hata ürünleri 1 cent'e indirdi ([kaynak](https://knowledge.insead.edu/strategy/how-pricing-automation-is-impacting-e-commerce-4718)).

Türkiye'ye özgü bir kısıt da var. Rekabet Kurumu taahhütleriyle Trendyol ve Hepsiburada kendi otomatik fiyatlama araçlarından **"Buybox fiyatına eşitle"** seçeneğini kaldırdı. Trendyol'da %0 veya 0 TL fark da yasak **[K]** ([kaynak](https://rekabet.gov.tr/Dosya/trendyol-duyurusu-20241128134225533.pdf), [kaynak](https://www.rekabet.gov.tr/en/Guncel/investigation-conducted-about-d-market-e-13f9b46f30b2ef1193d70050568585c9)). Motor bu nedenle hiçbir bantta L1'i birebir eşleyen bir fiyat önermiyor. Bu bir hukuki görüş değil, platform kuralının tasarıma yansıtılması.

### Girdi temizliği: geçerli teklifler ve aykırı değerler

Gösterim şöyle: her platform için ayrı hesaplanır, çünkü Buybox platform ve varyant bazında işler ([kaynak](https://www.ticimax.com/blog/buybox-nedir)). Geçerli küme, durumu `Stokta Var` veya `Kritik Stok` olan teklifler. `Tükendi` olanlar çıpa olarak kullanılmaz. Stokta olmayan bir fiyata göre konumlanmak marjı gereksiz yere sınırlar ([kaynak](https://www.price2spy.com/blog/?p=12451)). Sıralı fiyatlar x(1) ≤ x(2) ≤ … şeklinde gösterilir. L1 en ucuz, L2 ikinci, Med medyan teklif. Lo30, Hi30 ve σ30 piyasa minimumunun 30 günlük istatistikleri. π kalibre düşüş olasılığı.

Aykırı değer için ortalama ± standart sapma yerine medyan ve MAD kullanılır. Leys vd. (2013) varsayılan eşik olarak 2,5 öneriyor **[K]** ([kaynak](https://easystats.github.io/performance/articles/check_outliers)):

```latex
z_i = 0.6745 \cdot \frac{x_i - \mathrm{Med}}{\mathrm{MAD}}, \qquad \mathrm{MAD} = \mathrm{med}_i\,\lvert x_i - \mathrm{Med} \rvert, \qquad z_i < -2.5 \Rightarrow \text{şüpheli düşük}
```

n < 5 olduğunda MAD güvenilmez hale gelir. Bu durumda oran kuralı uygulanır: x(1) < 0,85·x(2) veya x(1) < 0,80·Lo30 ise teklif işaretlenir **[Ö]**. İşaretli teklif L1 hesabından çıkarılır ama ekranda gösterilir. Bu, Repricer.com'un "ignore out-of-bounds sellers" davranışının karşılığı ([kaynak](https://support.repricer.com/what-is-an-out-of-bounds-seller-and-when-should-i-ignore-one)).

### Formüller

Fark adımı, taban ve tavan:

```latex
\delta = \max(\delta_{\min},\ \beta L_1), \qquad \mathrm{cv}_{30} = \sigma_{30}/\bar p_{30} > 0.05 \Rightarrow \delta \leftarrow \max(\delta,\ 0.5\,\sigma_{30})
```

```latex
F_b = \frac{C + S}{1 - c - t - m_b}, \qquad U = \max(Hi_{30},\ P_t)
```

Burada C birim maliyet, S kargo ve paketleme, c komisyon oranı, t diğer yüzdesel kesintiler, m_b bandın minimum marjı, P_t satıcının hedef fiyatı. C girilmemişse taban uygulanmaz ve çıktıya "maliyet bilinmiyor, taban kontrol edilmedi" etiketi eklenir. Repricer.com da maliyet yoksa kârlılığı "unknown" olarak gösteriyor ([kaynak](https://www.repricer.com/blog/repricer-dashboard-key-features/)).

Üç bant şöyle hesaplanır. θ eşiği aşıldığında Hızlı Satış ve Dengeli bantları "altında kal" moduna geçer.

```latex
\hat L_1^{(7)} = L_1\,(1 - \pi\,\bar d)
```

```latex
P_{HS} = \begin{cases} \min\big(L_1 - \delta,\ \hat L_1^{(7)}\big) & \pi \ge \theta \\ L_1 - \delta & \pi < \theta \end{cases}
```

```latex
P_{D} = \begin{cases} \min\big(L_1 + \alpha (L_2 - L_1),\ L_1 (1 + \tau)\big) & \pi < \theta \\ L_1 - \delta & \pi \ge \theta \end{cases}
```

```latex
P_{MK} = \max\big(F_{MK},\ \min(\mathrm{Med},\ Hi_{30})\big)
```

Son adım kırpma, adım sınırı ve psikolojik yuvarlamadır. P_now satıcının mevcut fiyatı, γ ise döngü başına izin verilen yukarı adım:

```latex
P_b^{*} = R\Big(\mathrm{clip}\big(P_b,\ F_b,\ \min(U,\ P_{now}(1+\gamma))\big)\Big)
```

```latex
R(P) = \begin{cases} k - 1 & P - k \le 0.01\,P,\quad k = 1000\lfloor P/1000 \rfloor \\ 10\lfloor (P+1)/10 \rfloor - 1 & \text{aksi halde} \end{cases}
```

Yuvarlama tabanın altına inerse 10⌈(F+1)/10⌉−1 kullanılır. Yuvarlama bir de "sol hane" etkisine dayanıyor: 9 ile biten fiyat, yalnızca en soldaki rakamı değiştirdiğinde belirgin biçimde daha ucuz algılanıyor (2,99 ve 3,00 gibi) **[K]** ([kaynak](https://w4.stern.nyu.edu/sternbusiness/fall_2005/pennySaved.html)). Bu yüzden 25.040 TL, 24.999 TL'ye çekilir. Son olarak, bantların sırası P_HS ≤ P_D ≤ P_MK olacak şekilde sıralanır. Eşleme yasağı için |P* − L1| < δ_min ise P* ← P* − 10 uygulanır **[Ö]**.

| Parametre | Başlangıç | Durum | Gerekçe |
|---|---|---|---|
| δ_min, β | 10 TL, 0,003 | [Ö] | Vendor varsayılanı ~0,1% (1–2 cent) [K]; telefon fiyatında yuvarlama baskın |
| α, τ | 0,3, 0,02 | [Ö] | Algoritmik satıcılar en düşük ve 2. en düşük fiyatı hedefliyor, lowest-matcher'ların ~%70'i ilk 1$ içinde [K] |
| θ | 0,5 | [Ö] | Taban oran %13. Kalibrasyon bloğunda precision'a bakarak 0,3–0,5 arası ayarlanır |
| d̄ | Ürünün ≥%5 düşüşlerinin ortalaması, yedek 0,07 | [Ö] | Basit beklenti, tahmin modeli değil |
| m_HS, m_MK | %3, %8 | [Ö] | Kullanıcı değiştirebilir |
| γ (yukarı adım) | +%5 / döngü | [Ö] | Kademeli yükseltme pratiği [K] ama sayı kaynaklı değil |
| Tolerans (eşit sayılır) | %1–3 | [Ö] | Price2Spy örneği %3 [K] |

Kaynaklar: α/τ gerekçesi için [kaynak](https://www.khoury.northeastern.edu/home/cbw/static/pdf/amazon-www16.pdf), kademeli yükseltme için [kaynak](https://www.repricer.com/blog/amazon-repricing-strategy-when-to-raise-your-price/), tolerans için [kaynak](https://www.price2spy.com/blog/price2spy-introduces-price-competitiveness-report/).

**Örnek hesap [Ö].** Teklifler: A 18.999 (Stokta Var), B 24.749 (Stokta Var), C 25.249 (Kritik Stok), D 25.499, E 25.999, F 26.299 (Tükendi), G 26.499. F dışarıda kalır. Altı geçerli teklifte Med = 25.374, MAD = 625. A için z = −6,88, bu yüzden A dışlanır. Sonuç: L1 = 24.749, L2 = 25.249, Med = 25.499. π = 0,22 < θ ve δ = 74,2 TL. Hızlı Satış: 24.674,8 → **24.669 TL**. Dengeli: 24.749 + 0,3·500 = **24.899 TL**. Tavan 25.244 bağlayıcı olmaz. C = 20.000, S = 150, c+t = 0,10 (örnek değer, komisyon kaynaklı değil) için F_MK = 24.573. Marj Koruma: max(24.573; 25.499) = **25.499 TL**. Önerilen tek fiyat Dengeli bandıdır, yani 24.899 TL. Gerekçe metni de motorun çıktısıdır: "Stoktaki en ucuz satıcının 150 TL üstü, kritik stoktaki ikinci satıcının 350 TL altı. 18.999 TL'lik ilan sonraki tekliften %23 ucuz olduğu için dışlandı. Taban bağlayıcı değil."

### Kenar durumları

| Durum | Davranış | Durum etiketi |
|---|---|---|
| Rakip yok / hepsi Tükendi | Çıpa geçmişe kayar: D = 30 günlük minimumun medyanı, MK = min(Hi30, P_t), HS ≈ Lo30 ama ≥ F. Rozet: "stokta rakip yok, kademeli yükselt (+%5/döngü)". BQool "only seller" senaryosuna denk | [Ö] |
| Tek rakip (n=1) | HS = L1−δ. D = π≥θ ise L1−δ, değilse L1(1+τ). MK = max(L1, mean30). "Düşük güven" rozeti | [Ö] |
| L1 satıcısı Kritik Stok | L1' = yalnızca Stokta Var olanların minimumu hesaplanır. D, L1' üzerinden önerilir ve "en ucuz satıcı tükenmek üzere" notu düşülür. Tek yönlü "rakip tükendi → yükselt" kuralı kullanılmaz | [K] ilke ([kaynak](https://www.price2spy.com/blog/?p=12451)), sayılar [Ö] |
| Yüksek stok-out (Tükendi oranı ≥ %50) | "Arz daralıyor" rozeti gösterilir. Yükseltme yalnızca γ adımıyla ve ≤ Hi30. Rakip geri gelince yeniden hesaplanır | [Ö] |
| P_t < F veya L1 < F | Sert uyarı: "hedef başabaş altında (F = X TL)". Öneri = max(bant, F). L1 < F ise "fiyatla kârlı kazanamazsınız: MK bandı ya da listelememe" | BQool "all below Min" karşılığı [K] |
| Platform farkı | Her platform ayrı hesaplanır. g = \|L1_TY − L1_HB\| / min(...) > %3 ise pahalı platformda fiyatın yüksek kalabileceği notu | [Ö] |
| Oynaklık cv30 > 0,05 | δ genişler, "oynak piyasa" rozeti | [Ö] |
| Histerezis | Değişim < max(δ, %0,5) ise yeni öneri bastırılır. Aşağı yön yalnızca F'ye kadar | [Ö] |

## 2. Satıcıya özel ikinci ML hedefi

### Hedef: 7 günlük piyasa minimum oranının kantilleri

Önerilen hedef şu:

```latex
r_{i,t} = \frac{\min_{h=1,\dots,7} p_{i,t+h}}{p_{i,t}}
```

Modelin çıktısı P10, P25, P50, P75 ve P90. Bu hedefin seçilmesinin üç nedeni var. Birincisi, her satırı kullanıyor. Hurdle modelinin ikinci aşaması yalnızca ~%13 oranındaki düşüş satırlarıyla, yani ~2.900 satırla ve birkaç yüz bağımsız epizotla eğitilirdi. İkincisi, quantile regresyon heteroskedastisiteye uyum sağlar: oynak ürünlerde geniş, sakin ürünlerde dar aralık verir. CQR bu aralığa sonlu örneklemde kapsama garantisi ekler **[K]** ([kaynak](https://arxiv.org/abs/1905.03222v1)). Üçüncüsü, satıcının sorusuna doğrudan cevap verir: "Bu hafta piyasa tabanı makul olarak nereye inebilir?" Hayatta kalma (survival) modeli ek kütüphane ve sansürleme gerektirdiği için sonraki bir genişletme olarak kalmalı.

Mevcut sınıflandırıcıyla ilişkisi şöyle: sınıflandırıcı P(r ≤ 0,95) değerini tahmin ediyor, kantil model ise aynı dağılımın başka noktalarını veriyor. Kantil modelden türetilen CDF'nin 0,95'teki değeri ile Platt olasılığı arasındaki sıra korelasyonu, ucuz bir tutarlılık testi olarak raporlanabilir **[Ö]**. Bir uyarı: birçok gün için r = 1 olacak, yani P50 ve P90 çoğunlukla 1,0'a yapışacak. Bu doğru bir cevap. Satıcı için asıl bilgi taşıyan kantiller P10 ve P25.

Motora bağlantı **[Ö]**: model devreye girdiğinde 1. bölümdeki L1(1 − π·d̄) ifadesi L1·q̃_0.25 ile değiştirilir. L1·q̃_0.1 < F_HS ise şu risk uyarısı üretilir: "10 senaryonun 1'inde piyasa tabanınızın altına iniyor."

### Model menüsü ve kalibrasyon

Önce baz modeller kurulur. B0 koşulsuz ampirik kantiller, B1 oynaklık tercillerine göre ampirik kantiller, B2 ise "değişim yok" (r = 1) varsayımı. Ardından iki aday model gelir: L1 düzenlileştirmeli `QuantileRegressor` (5–10 standart özellik) ve sığ LightGBM (`objective='quantile'`, `metric='quantile'`) **[K]** ([kaynak](https://lightgbm.readthedocs.io/en/stable/Parameters.html)). Her kantil ayrı ayarlanır, çünkü "5. persentil için uygun hiperparametrelerin aynı olması için bir neden yok" **[K]** ([kaynak](https://scikit-learn.org/stable/auto_examples/ensemble/plot_gradient_boosting_quantile.html)). Ham quantile boosting test setinde dar kalıyor. scikit-learn örneğinde nominal %90'lık aralık eğitimde %90,3, testte ise **%79,6** kapsadı **[K]** (aynı kaynak). Bu yüzden kalibrasyon bloğunda CQR uygulanır:

```latex
E_i = \max\{\hat q_{lo}(X_i) - Y_i,\ Y_i - \hat q_{hi}(X_i)\}, \quad Q = \mathrm{Quantile}_{(1-a)(1+1/|I_2|)}(E), \quad C(x) = [\hat q_{lo}(x) - Q,\ \hat q_{hi}(x) + Q]
```

Satıcı en çok P10'u kullandığı için P10 tek taraflı da kalibre edilir: s_i = q̂_0.1(X_i) − Y_i skorlarının 0,9(1+1/n) kantili Q_lo alınır ve q̃_0.1 = q̂_0.1 − Q_lo hesaplanır. Sentetik testte CQR %90 hedefte %91,06 kapsama ve 1,99 ortalama genişlik verdi. Standart split conformal'da genişlik 2,91 idi **[K]** ([kaynak](https://ar5iv.arxiv.org/html/1905.03222)). Zaman serisinde değiştirilebilirlik (exchangeability) varsayımı tutmadığı için test döneminde isteğe bağlı olarak ACI eklenebilir:

```latex
a_{t+1} = a_t + \gamma\,(a - \mathrm{err}_t)
```

Gibbs ve Candès γ = 0,005 kullandı **[K]** ([kaynak](https://arxiv.org/pdf/2106.00170v3)). Panelde tek bir global a_t tutulur. Etiketler 7 gün gecikmeli geldiği için t günündeki güncelleme t−7'deki tahminlerin hatasını kullanır. Panel ortalaması alındığı için γ ∈ [0,005; 0,02] **[Ö]**. EnbPI (MAPIE `TimeSeriesRegressor`) tek seriye ve tek çıktıya göre tasarlanmış, simetrik artık aralığı üretiyor **[K]** ([kaynak](https://mapie.readthedocs.io/en/stable/generated/mapie.regression.TimeSeriesRegressor.html)). Çarpık ve 1'e yakın sınırlı bir hedefe uymuyor. Kantillerin çaprazlaması satır bazında `np.sort` ile giderilir. Bu yeniden sıralama, sonlu örneklemde gerçek kantil eğrisine her zaman daha yakındır **[K]** ([kaynak](https://arxiv.org/pdf/0704.3649)).

| LightGBM parametresi | Başlangıç [Ö] |
|---|---|
| num_leaves / max_depth | 4–8 / 2–3 |
| min_data_in_leaf | ≥ 200 |
| learning_rate | 0,03–0,05 |
| feature_fraction, lambda_l2 | 0,8, > 0 |
| Erken durdurma | Zaman sıralı iç doğrulama bloğu |

### Değerlendirme ve aşırı uyumu önleme

Ana metrik kantil başına pinball loss. Bunların ortalaması WIS'i verir; WIS, CRPS'in kantil formatındaki yaklaşımıdır **[K]** ([kaynak](https://cran.r-project.org/web/packages/scoringutils/vignettes/scoring-rules.html)). Raporlama ilkesi Gneiting ve Raftery'nin "kalibrasyon koşulu altında keskinliği maksimize et" yaklaşımı **[K]** ([kaynak](https://sites.stat.washington.edu/people/raftery/Research/PDF/Gneiting2007jrssb.pdf)):

```latex
\ell_\tau(y, q) = \max\{\tau (y - q),\ (\tau - 1)(y - q)\}, \qquad IS_a(l,u;y) = (u - l) + \tfrac{2}{a}(l - y)\mathbb{1}\{y<l\} + \tfrac{2}{a}(y - u)\mathbb{1}\{y>u\}
```

```latex
SS = 1 - \frac{S_{\text{model}}}{S_{B1}}
```

Raporlanacak tablo şunları içermeli: P10, P50 ve P90 için pinball; %80'lik aralık için interval score (a = 0,2 olduğunda ceza katsayısı 10); tek taraflı isabet oranları, yani P(y ≤ P10) ≈ 0,10 ve P(y ≤ P90) ≈ 0,90; ortalama genişlik (oran ve TL cinsinden); B1'e karşı skill score. B1'i geçemeyen model yayına alınmaz. Kırılımlar ürün, oynaklık tercili (eşikler yalnızca eğitimden) ve kampanya dönemi (11.11, Black Friday) bazında yapılır **[Ö]**.

Sızıntı koruması için mevcut şema korunur: Train | 7 gün purge | Kalibrasyon | 7 gün purge | Test. Purge süresi etiket ufkuna, yani 7 güne eşit ya da daha uzun olmalı. Örtüşen etiketler i.i.d. varsayımını bozar **[K]** ([kaynak](https://en.wikipedia.org/wiki/Purged_cross-validation); ikincil özet). Hiperparametre seçimi yalnızca Train içindeki walk-forward katlarında yapılır ve en iyi kat değil, katların ortalaması esas alınır. Test bir kez kullanılır. Modeller karşılaştırılırken kayıp farkı önce gün içinde ürünler üzerinden ortalanır. Ardından ≥7 ve 14 günlük bloklarla moving block bootstrap uygulanır ve %95 güven aralığı 0'ı dışlıyorsa iyileşme var sayılır **[Ö]**. Diebold–Mariano testi (HAC, ≥6 gecikme) yalnızca destekleyici kanıt olarak kullanılır, çünkü kısa test bloğunda gücü düşük.

Örneklem büyüklüğü kaba bir hesaptır, kaynaklı değildir **[Ö]**. 22.600 satır / 7 ≈ 3.200 etkin pencere eder. Bunun P10 kuyruğu ≈ 320 gözlem, eğitim payı düşüldükten sonra ≈ 200. Bu, 5–10 özellikli doğrusal QR için yeterli. Ürün bazında model kurmak için yetersiz: ürün başına yaklaşık 5–6 etkin kuyruk olayı düşüyor. P5 ve P95'ten kaçınılmalı, çünkü uç kantiller "çok az veri noktasıyla" tahmin ediliyor **[K]** ([kaynak](https://scikit-learn.org/stable/auto_examples/linear_model/plot_quantile_regression.html)). Ürün ID'si özellik olarak kullanılmamalı. Pratik karar kuralı: LightGBM, walk-forward pinball'da doğrusal QR'ı bootstrap güven aralığının dışında kalacak kadar geçemiyorsa **doğrusal QR + CQR** yayına alınır.

## 3. REST API ve asenkron telefon ekleme

### Neden BackgroundTasks değil, PostgreSQL iş tablosu

FastAPI'nin kendi belgeleri, BackgroundTasks'i e-posta gönderimi gibi küçük işler için öneriyor. Ağır işler için çok süreçli ve çok sunuculu araçları işaret ediyor **[K]** ([kaynak](https://fastapi.tiangolo.com/tutorial/background-tasks/)). BackgroundTasks'te kalıcılık, yeniden deneme ve görünürlük yok. 60 saniyelik bir kazımanın ortasında deploy yapılırsa iş sessizce kaybolur. Google AIP-151'e göre yaklaşık **10 saniyeyi** aşan işlemler uzun süreli işlem (LRO) olarak modellenmeli. İlerleme bilgisi `metadata` içinde verilir **[K]** ([kaynak](https://google.aip.dev/151)). Azure kılavuzu bir status monitor kaynağı, `Retry-After` ve tamamlanan işin **en az 24 saat** saklanmasını şart koşuyor **[K]** ([kaynak](https://github.com/microsoft/api-guidelines/blob/vNext/azure/Guidelines.md)). Idempotency-Key için IETF taslağının en güncel sürümü -09 (Kasım 2026, henüz RFC değil). Taslak şu davranışları tanımlıyor: devam eden tekrar istek için 409, farklı payload ile yeniden kullanılan anahtar için 422 **[K]** ([kaynak](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)).

### Endpoint listesi

| Metot | Yol | Amaç | Yetki / DB rolü | Yanıt |
|---|---|---|---|---|
| GET | /api/v1/products | Liste (mevcut) | public / app_reader | 200 |
| GET | /api/v1/products/{key} | Detay | public / app_reader | 200 |
| GET | /api/v1/products/{key}/offers?platform= | Güncel satıcı teklifleri, stok durumu, aykırı bayrağı | public / app_reader | 200 |
| GET | /api/v1/products/{key}/history?from&to&platform&seller&granularity | Fiyat geçmişi | public / app_reader | 200 |
| GET | /api/v1/products/{key}/statistics?window=30d | Lo30/Hi30/σ30, cv30, teklif sayısı, Tükendi oranı | public / app_reader | 200 |
| GET | /api/v1/products/{key}/forecast | π + P10/P25/P50/P75/P90, model sürümü | public / app_reader | 200 |
| GET | /api/v1/sellers/me/tracked-products | Portföy tablosu | seller / app_reader | 200 |
| POST | /api/v1/sellers/me/tracked-products | Ürünü portföye ekle | seller / app_writer | 201 + Location |
| PATCH | /api/v1/sellers/me/tracked-products/{key} | Kendi fiyat, maliyet, komisyon, hedef, eşikler (`application/merge-patch+json`) | seller / app_writer | 200 |
| DELETE | /api/v1/sellers/me/tracked-products/{key} | Takipten çıkar | seller / app_writer | 204 |
| GET | /api/v1/sellers/me/tracked-products/{key}/recommendation?platform= | 3 bant + önerilen fiyat + gerekçe + bayraklar | seller / app_reader (+log yazımı app_writer) | 200 |
| GET | /api/v1/sellers/me/alerts?severity= | Öncelikler paneli | seller | 200 |
| POST | /api/v1/sellers/me/alerts/{id}:snooze | Sessize al | seller / app_writer | 200 |
| POST | /api/v1/discovery-jobs | `{url}` veya `{platform, query}` ile keşif + ilk fiyatlar | seller / app_writer | 202 + Location + Retry-After; mevcut aktif iş varsa 202 ile o iş; ürün zaten varsa 303 → ürün; 422; 429 |
| GET | /api/v1/jobs/{id} | Status monitor | seller (sahibi) | 200 (+Retry-After terminal değilse) |
| GET | /api/v1/jobs?status=&kind= | İşlerim | seller | 200 |
| POST | /api/v1/jobs/{id}:cancel | Kooperatif iptal | seller / app_writer | 202 |

Yazma rotaları ayrı bir router'da tutulur: `dependencies=[Depends(require_seller)]`. Kimlik doğrulama satıcı başına hash'lenmiş API key ile yapılır. GET rotaları `read_pool` (app_reader), yazma rotaları `write_pool` (app_writer) kullanır. Kazıma verisini yalnızca app_worker rolü yazar. Böylece okuma rotasındaki bir hata veri yazamaz, ele geçirilen bir satıcı anahtarı da fiyat geçmişine dokunamaz **[Ö]**. Keşif URL'leri için `https` zorunlu, host allow-list ile yalnızca trendyol ve hepsiburada kabul edilir, takip parametreleri atılır. Bu normalleştirme `target_key` değerini üretir ve SSRF riskini de kapatır. Oran sınırı DB tabanlıdır: satıcı başına saatte 20 keşif işi, aşılırsa 429 **[Ö]**.

### Tablo taslağı (migration 006)

```sql
CREATE TYPE job_status AS ENUM ('queued','running','succeeded','failed','cancelled');

CREATE TABLE job (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  kind text NOT NULL,                 -- 'discover_product' | 'collect_prefix'
  status job_status NOT NULL DEFAULT 'queued',
  target_key text NOT NULL,           -- normalize URL / platform:id
  platform text NOT NULL,
  params jsonb NOT NULL DEFAULT '{}',
  progress jsonb NOT NULL DEFAULT '{}', -- {phase, step_index, steps_total, items_done, items_total, message}
  result jsonb, error jsonb,          -- error: {code, message, retryable}
  attempts int NOT NULL DEFAULT 0, max_attempts int NOT NULL DEFAULT 2,
  idempotency_key text, request_fingerprint text, requested_by text,
  worker_id text, heartbeat_at timestamptz, lease_expires_at timestamptz,
  cancel_requested boolean NOT NULL DEFAULT false,
  run_after timestamptz NOT NULL DEFAULT now(),
  created_at timestamptz NOT NULL DEFAULT now(), started_at timestamptz, finished_at timestamptz
);
CREATE INDEX job_queued_idx ON job (run_after, created_at) WHERE status = 'queued';
CREATE UNIQUE INDEX job_active_target_uq ON job (kind, target_key) WHERE status IN ('queued','running');
CREATE UNIQUE INDEX job_idem_uq ON job (requested_by, idempotency_key) WHERE idempotency_key IS NOT NULL;

CREATE TABLE seller (
  id bigserial PRIMARY KEY, name text NOT NULL,
  api_key_prefix text UNIQUE NOT NULL, api_key_sha256 bytea NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE seller_tracked_product (
  seller_id bigint REFERENCES seller(id) ON DELETE CASCADE,
  product_key text NOT NULL REFERENCES product(key),
  platform text NOT NULL CHECK (platform IN ('trendyol','hepsiburada')),
  own_price numeric(12,2), target_price numeric(12,2),
  unit_cost numeric(12,2), shipping_cost numeric(12,2),
  commission_rate numeric(5,4), other_fee_rate numeric(5,4),
  min_margin_fast numeric(5,4) DEFAULT 0.03, min_margin_protect numeric(5,4) DEFAULT 0.08,
  risk_alert_threshold numeric(4,3) DEFAULT 0.5,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (seller_id, product_key, platform)
);

CREATE TABLE price_recommendation (     -- savunulabilirlik: girdiler + parametre sürümü saklanır
  id bigserial PRIMARY KEY, seller_id bigint REFERENCES seller(id),
  product_key text NOT NULL, platform text NOT NULL,
  computed_at timestamptz NOT NULL DEFAULT now(),
  params_version text NOT NULL, inputs jsonb NOT NULL,   -- L1, L2, Med, π, q10.., dışlanan teklifler
  p_fast numeric(12,2), p_balanced numeric(12,2), p_protect numeric(12,2),
  recommended numeric(12,2), flags text[] NOT NULL DEFAULT '{}'
);
```

### İş akışı: claim, heartbeat, kilit, iptal

API, `INSERT … ON CONFLICT (kind, target_key) WHERE status IN ('queued','running') DO NOTHING RETURNING *` ile işi ekler. Satır dönmezse aktif iş seçilir ve aynı `Location` ile döndürülür. Böylece Idempotency-Key başlığı gönderilmese bile tekrar eden POST'lar doğal olarak tekilleşir. Aynı transaction içinde `pg_notify('job_created', id::text)` çağrılır. Bildirim commit'te iletilir.

Worker aynı imajdan ayrı bir konteynerdir: `python -m app.worker`. Tek bir LISTEN bağlantısı tutar ve 5 saniyelik polling'i yedek olarak kullanır, çünkü NOTIFY bir garanti değil ipucudur. İşi kısa bir transaction'da alır:

```sql
WITH next AS (
  SELECT id FROM job
  WHERE status='queued' AND run_after <= now() AND NOT cancel_requested
  ORDER BY run_after, created_at
  FOR UPDATE SKIP LOCKED LIMIT 1)
UPDATE job j SET status='running', worker_id=$1, attempts=attempts+1,
       started_at=coalesce(started_at, now()), heartbeat_at=now(),
       lease_expires_at=now()+interval '2 minutes'
FROM next WHERE j.id=next.id RETURNING j.*;
```

Bu desen PgQueuer'ın `next_queued`/`next_stale` CTE'leriyle aynı **[K]** ([kaynak](https://janbjorge.github.io/pgqueuer/reference/skip-locked/)). Ardından ayrı bir oturum bağlantısında `pg_try_advisory_lock(<namespace>, hashtext('scrape:'||platform))` alınır. Kilit alınamazsa iş `run_after = now()+15 s` ile kuyruğa geri konur ve `progress.message` "planlı toplama bekleniyor" olarak ayarlanır. Oturum düzeyindeki advisory lock bağlantı kapanınca serbest kalır ve rollback'ten etkilenmez **[K]** ([kaynak](https://www.postgresql.org/docs/17/explicit-locking.html)). Bu yüzden çöken bir worker'ın kilidi kendiliğinden düşer. Aynı kilidi CLI `collect` ve 10:00/22:00 cron'u da alır. Böylece `scrape.lock` emekliye ayrılır. Dosya kilidi ortak bir volume gerektirir, advisory lock ise API, worker ve cron konteynerleri arasında çalışır ve `pg_locks` içinde görünür.

Kazıma, mevcut CLI'nin alt süreç olarak çağrılmasıyla yapılır: `asyncio.create_subprocess_exec("python","-m","app.cli","discover",url,"--json-progress")`. Stdout'tan JSON-lines ilerleme okunur ve 180 saniyelik bir sert zaman aşımı uygulanır. İptal veya zaman aşımında `terminate()`, gerekirse `kill()` gönderilir. Thread kullanılmaz, çünkü thread zorla öldürülemez. Her 10 saniyede bir heartbeat UPDATE'i çalışır. Bu UPDATE `progress` alanını da yazar ve `cancel_requested` değerini döndürür. procrastinate'in varsayılan heartbeat aralığı da 10 saniye **[K]** ([kaynak](https://procrastinate.readthedocs.io/en/stable/howto/production/retry_stalled_jobs.html)). Bir süpürücü her 60 saniyede `lease_expires_at < now()` olan işleri ya `queued`a döndürür ya da `failed/WORKER_LOST` olarak işaretler. Kritik kural şu: **30–90 saniye boyunca açık transaction tutulmaz.** Önce claim yapılıp commit edilir, kazıma transaction dışında çalışır, sonuçlar kısa bir transaction'da yazılır. Uzun açık transaction'lar VACUUM'u bloke eder ve kuyruk performansını düşürür ([kaynak](https://www.brandur.org/postgres-queues)). Postgres'in kuyruk olarak kullanılmasının riskleri yaklaşık 100 eşzamanlı worker'a kadar sorun çıkarmıyor ([kaynak](https://techcommunity.microsoft.com/blog/adforpostgresql/potential-consequences-of-using-postgres-as-a-job-queue/4514332)). Bu projenin yükü bunun birkaç mertebe altında. Kütüphane tercih edilirse procrastinate 3.12 (`queueing_lock`, `lock`, cron) ya da PgQueuer 2.3.1 (heartbeat ile geri alma, entrypoint başına eşzamanlılık) kullanılabilir. İkisi de MIT lisanslı ve psycopg destekliyor ([kaynak](https://pypi.org/pypi/procrastinate), [kaynak](https://pypi.org/project/pgqueuer)). Ancak kendi şemalarını getiriyorlar. Bu proje için elle yazılmış ~150–250 satırlık bir worker daha uygun, çünkü `job` tablosu doğrudan API'nin durum kaynağı oluyor.

`GET /jobs/{id}` yanıtı örneği: `{"id":"…","kind":"discover_product","status":"running","progress":{"phase":"fetching_prices","step_index":3,"steps_total":5,"items_done":12,"items_total":20,"message":"Satıcı fiyatları toplanıyor"},"result":null,"error":null}`. Başarı durumunda `result` alanı `{product_key, offers_found, links:{product, offers}}` olur. Hata kodları `TARGET_NOT_FOUND | BLOCKED | TIMEOUT | PARSE_ERROR`, her biri `retryable` bayrağıyla döner.

İstemci tarafında polling kullanılır. TanStack Query v5'te `refetchInterval` fonksiyon olarak verilir ve terminal durumda `false` döndürerek durdurulur. Belgelerdeki örnek tam olarak bir iş durumunu sorguluyor **[K]** ([kaynak](https://tanstack.com/query/v5/docs/framework/react/guides/polling.md)). 60 saniyelik bir işte 2 saniyelik polling yaklaşık 30 birincil anahtar okuması demek, yani ihmal edilebilir. SSE FastAPI 0.135 ile yerleşik olarak geldi ([kaynak](https://fastapi.tiangolo.com/tutorial/server-sent-events/)). Ama `EventSource` Authorization başlığı gönderemiyor, bu yüzden ikinci aşamaya bırakılmalı. WebSocket tek yönlü ilerleme bildirimi için gereksiz.

## 4. Satıcı paneli UI/UX

### Ekran akışı

Panel ana sayfasının üstünde bir **Öncelikler** paneli, altında **portföy tablosu** yer alır. Bir satıra tıklanınca **ürün detayı** açılır. Detay sayfasında rakip dağılımı, fiyat simülatörü, üç bant kartı ve risk/tahmin bölümü bulunur. **"+ Telefon ekle"** butonu bir modal açar, modal içindeki stepper işi başlatır, ardından global bir iş çipi görünür ve iş bitince bildirim gelir. Ticari araçlar da aynı iskelette birleşiyor. Repricer.com panelinde Buy Box sahipliği, yeşil/turuncu/kırmızı "Predictor", "Priorities", "Win Back the Buy Box" ve "Out of Stock" listeleri var. Maliyet eksikse kârlılık "unknown" olarak gösteriliyor **[K]** ([kaynak](https://www.repricer.com/blog/repricer-dashboard-key-features/)). Price2Spy toplu sayılardan etkilenen ürünlere geçiş sağlıyor ve "fiyat farkı hassasiyeti" toleransı kullanıyor (örnek %3) **[K]** ([kaynak](https://www.price2spy.com/blog/?p=10564)).

| Bileşen | Tasarım | Kanıt | Veri kaynağı |
|---|---|---|---|
| Portföy tablosu | Ürün, Fiyatım, Piyasa min, Fark (₺/%), Sıra "3/14", Konum rozeti (toleranslı), Stoktaki rakip sayısı, cv30, Düşüş riski "~3/10", Önerilen (Dengeli), Güncellik. Toplam sayılara tıklanınca tablo filtrelenir | Price2Spy, Repricer.com [K] | `/sellers/me/tracked-products` |
| Öncelikler paneli | Kritik: fiyat maliyetin altında, stoktaki rakip ≥X% ucuzlattı. Uyarı: risk ≥ eşik, yeni ucuz satıcı. Bilgi: rakip tükendi, oynaklık arttı. Her kartta "Simülatörde aç" aksiyonu | Repricer.com, Omnia [K] | `/sellers/me/alerts` |
| Rakip dağılım grafiği | Yatay strip plot, satıcı başına bir nokta. Dolu = stokta, boş = tükendi, çapraz = dışlanan aykırı. "Siz" çizgisi (`markLine`), tolerans bölgesi gölgeli. Alt yazı: "14 satıcıdan 3'ü sizden ucuz (2'si stokta)" | Sayılabilir gösterim, Kay vd. [K] | `/offers` |
| Fiyat simülatörü | Slider + sayı girişi senkron. Hızlı butonlar: HS, D, MK, Mevcut. Canlı kartlar: sıra, min'e fark, marj (₺/%). Slider izinde zarar bölgesi kırmızı, taban altı taralı. Grafikteki işaret sürüklenebilir. Hesap istemci tarafında yapılır | Anında geri bildirim, NN/g; risk slider, Kay vd. [K] | `/offers` + tracked-product |
| Bant kartları | Her bant için fiyat, tek satırlık gerekçe ve bayraklar. Önerilen fiyat Dengeli. "Fiyatı uygula" ayrı ve açık bir adım | Kural + min/max, Trendyol paneli [K] | `/recommendation` |
| Risk göstergesi | "Benzer 10 durumun ~3'ünde piyasa min'i 7 günde %5+ düştü" + 10 ikonluk dizi (3 dolu). Kesin % tooltip'te | Doğal sıklık, ikon dizisi [K] | `/forecast` |
| Tahmin yelpazesi | P10–P90 açık, P25–P75 koyu bant. Sert kenar yok, P50 ince çizgi, "bugün" ayıracı. Etiket: "10 senaryonun 8'inde bu aralıkta" | Padilla vd., Kale vd. [K] | `/history` + `/forecast` |
| Telefon ekleme | 5 adımlı stepper + ağırlıklı ilerleme çubuğu + "Genellikle 30–90 sn" + ETA + İptal. Tablo satırı "Hazırlanıyor…" | NN/g [K] | `/discovery-jobs`, `/jobs/{id}` |

### Neden bu gösterimler

Kay ve arkadaşlarının otobüs tahmini çalışmasında 20 noktalı quantile dotplot, olasılık tahminlerinde en düşük dağılmayı verdi (p=0,5'te SD ≈ 11 puan). Bu, yoğunluk grafiğine göre yaklaşık 1,15 kat daha isabetli. Kullanıcı güveninin isabetle ilişkili olduğu tek gösterim de buydu **[K]** ([kaynak](https://vis.mit.edu/classes/6.859/readings/pdfs/Kay-WhenishIsMyBus.pdf)). Hata çubukları ise "en yüksek–en düşük değer" olarak okunuyor, talimat verilse bile. Kasırga konisinin içi "tehlikeli", dışı "güvenli" algılanıyor. Bu yüzden sert sınırlı aralıklardan kaçınılmalı **[K]** ([kaynak](https://moodle2.units.it/pluginfile.php/466375/mod_resource/content/0/Uncertainty_Visualization_Padilla_Kay_Hullman_2020.pdf)). Ortalama veya medyan çizgisi eklemek kararları küçük ama tutarlı biçimde kötüleştiriyor ("yapışkan ortalama") **[K]** ([kaynak](https://arxiv.org/pdf/2007.14516v3.pdf)). P50 çizgisinin ince tutulmasının nedeni bu. "Muhtemel" kelimesi 1.700 kişilik bir ankette %55 ile %90 arasında yorumlandı **[K]** ([kaynak](https://blog.jcx.au/posts/how-likely-is-likely)). Bu yüzden sözel ifadenin yanına her zaman sayı yazılır. ECharts'ta bant, iki stack'li line serisiyle çizilir: alt sınır ve (üst − alt) **[K]** ([kaynak](https://apache.googlesource.com/echarts-examples/+/62672d5da9f4febd4533c10bb5c701b4fb5307d8/public/examples/ts/confidence-band.ts)).

Telefon ekleme akışındaki stepper NN/g kurallarına dayanıyor. 10 saniyeyi aşan işlerde yüzde ya da adım sayısı ile süre tahmini gösterilmeli. Döngüsel spinner yalnızca 2–10 saniyelik işler için uygun. Kullanıcıya bekleme nedeni söylenmeli ve uzun süreçlerde durdurma imkânı verilmeli **[K]** ([kaynak](https://nngroup.com/articles/progress-indicators)). Adımlar şöyle: "Ürün bulunuyor (Trendyol)" → "Ürün bulunuyor (Hepsiburada)" → "Satıcı fiyatları toplanıyor (12/20)" → "İstatistikler hesaplanıyor" → "Risk modeli çalışıyor". Bunlar `progress.step_index` alanıyla birebir eşleşir. Job ID URL'de tutulur, böylece sayfa yenilense de iş takip edilmeye devam eder. Kullanıcıya "sayfadan ayrılabilirsiniz" denir. 3. adımdan sonra kısmi sonuç olarak strip plot gösterilir. Hata durumunda başarısız olan adım adıyla belirtilir ve seçenekler sunulur: "Tekrar dene / Linki elle gir / Sadece Trendyol ile devam et". Uyarı yorgunluğunu önlemek için Datadog'un önerileri uygulanır: ayrı tetikleme ve geri dönüş eşikleri (histerezis), daha uzun değerlendirme penceresi, gruplama ve sessize alma **[K]** ([kaynak](https://www.datadoghq.com/blog/best-practices-to-prevent-alert-fatigue.md)). Somut başlangıç değerleri **[Ö]**: risk uyarısı ≥6/10'da tetiklenir, ≤4/10'da kapanır; uyarı için koşulun art arda iki kazımada sağlanması gerekir; ürün başına tek kart gösterilir; yalnızca Kritik uyarılar anlık gönderilir, diğerleri günlük özette toplanır (Prisync'in günlük/anlık ayrımı gibi, [kaynak](https://apps.shopify.com/prisync-ai-dynamic-pricing)).

## Jüri soruları ve cevaplar

**"Satış verisi olmadan fiyat önerisi bilimsel olarak savunulabilir mi?"** Evet, ama talep tahmini olarak değil, rekabet konumlandırması olarak. Pazar yerinde gözlemlenebilen en güçlü kazanma sinyali fiyatın en düşük teklife göre konumu. Chen vd.'nin çalışmasında fiyat farkı ve oranı birlikte özellik öneminin ~%69'unu oluşturuyor. Modelleri %75–85 doğrulukla çalışırken "en ucuz kazanır" baz çizgisi %50–60'ta kalıyor ([kaynak](https://www.khoury.northeastern.edu/home/cbw/static/pdf/amazon-www16.pdf)). Talebin yerini π alıyor: "bu konum bir hafta dayanır mı?" sorusunu cevaplıyor.

**"Parametreler keyfi değil mi?"** Yapı kaynaklı, sayılar başlangıç değeri. Raporda her sayı [K] veya [Ö] olarak etiketlendi. [Ö] değerleri `price_recommendation` tablosunda `params_version` ile birlikte saklanıyor. Geçmiş veriyle geriye dönük test yapılabiliyor: örneğin "Dengeli fiyat 7 gün boyunca ilk 2 sırada kaldı mı?" oranı ölçülerek α ve τ ayarlanabilir. Popescu basit kuralların iyi tahmin edilmiş parametrelerle karmaşık kurallar kadar iyi çalıştığını bildiriyor ([kaynak](https://knowledge.insead.edu/strategy/how-pricing-automation-is-impacting-e-commerce-4718)).

**"Neden en ucuza eşitlemiyor ya da hep altına inmiyorsunuz?"** İki nedeni var. Birincisi, Rekabet Kurumu taahhütleriyle platformlar "Buybox'a eşitle" seçeneğini kaldırdı ([kaynak](https://rekabet.gov.tr/Dosya/trendyol-duyurusu-20241128134225533.pdf)). İkincisi, repricer'ları benimseyen firmalar fiyatlarını %16,93 düşürüyor ve piyasa fiyatı %9,67 geriliyor ([kaynak](https://pubsonline.informs.org/doi/10.1287/mnsc.2022.02462)). Sürekli altına inmek fiyat savaşı demek. Dengeli bant bu nedenle L1'in biraz üstünde konumlanıyor.

**"Buybox'ı garanti ediyor musunuz?"** Hayır. Platformlar ağırlıkları yayımlamıyor ([kaynak](https://developers.trendyol.com/tr/v3.0/docs/4-frequently-asked-questions)). Satıcı puanı ve operasyon durumu fiyattan bağımsız etkiliyor ([kaynak](https://birfatura.com/trendyol-buybox-nedir-nasil-girilir/)). UI'da "en ucuzsunuz ama kazanamıyor olabilirsiniz" durumu açıkça gösteriliyor.

**"22 bin satırla aşırı uyum yok mu?"** Etkin örneklem yaklaşık 3.200 pencere [Ö]. Buna karşı alınan önlemler: az özellik, doğrusal QR'ın öncelikli olması, purge'lü walk-forward, tek kullanımlık test, CQR kalibrasyonu ve bootstrap güven aralığı. Ham kantil modelin testte nasıl dar kaldığı sayıyla gösterilebilir: nominal %90 hedefe karşı %79,6 kapsama ([kaynak](https://scikit-learn.org/stable/auto_examples/ensemble/plot_gradient_boosting_quantile.html)).

**"Aykırı eşiği neden −2,5?"** Leys vd. (2013) varsayılanı bu. Ortalama ve standart sapma aykırı değerin kendisinden etkilenir, medyan ve MAD etkilenmez ([kaynak](https://easystats.github.io/performance/articles/check_outliers)).

**"Neden Celery ya da Redis yok?"** Tek sunucuda günde birkaç iş çalışıyor. Postgres kuyruğunun sorunları ~100 eşzamanlı worker seviyesinde başlıyor ([kaynak](https://techcommunity.microsoft.com/blog/adforpostgresql/potential-consequences-of-using-postgres-as-a-job-queue/4514332)). Ek altyapı, ek arıza noktası demek. Postgres hem kuyruk hem kilit hem durum kaynağı oluyor.

**"BackgroundTasks neden yetmez?"** Kalıcılığı yok. Deploy ya da çökme anında iş kayboluyor ve durum sorgulanamıyor. FastAPI belgeleri de ağır işler için başka araç öneriyor ([kaynak](https://fastapi.tiangolo.com/tutorial/background-tasks/)).

**"Neden WebSocket değil?"** İlerleme bilgisi tek yönlü akıyor. Polling OpenAPI ile tiplenebiliyor ve gateway ayarı gerektirmiyor ([kaynak](https://tanstack.com/query/v5/docs/framework/react/guides/polling.md)).

**"Kullanıcı olasılığı anlar mı?"** Yüzde yerine sıklık ve ikon dizisi kullanılıyor. Bu yöntem düşük sayısal okuryazarlıkta daha iyi sonuç veriyor ([kaynak](https://moodle2.units.it/pluginfile.php/466375/mod_resource/content/0/Uncertainty_Visualization_Padilla_Kay_Hullman_2020.pdf)). Açık kalan sınırlamalar dürüstçe belirtilmeli: Türkçe sıklık ifadelerinin anlaşılırlığı test edilmedi, Trendyol ve Hepsiburada'ya özgü hakemli bir fiyat çalışması bulunamadı ve komisyon oranları kullanıcı girdisi.

## Kaynaklar

- Amazon Sell blog, Automate Pricing rules — https://sell.amazon.com/blog/automate-pricing-rules
- Repricer KB, How competitor rules work — https://support.repricer.com/how-competitor-rules-work
- Repricer KB, Out-of-bounds seller — https://support.repricer.com/what-is-an-out-of-bounds-seller-and-when-should-i-ignore-one
- Repricer.com blog, When to raise your price — https://www.repricer.com/blog/amazon-repricing-strategy-when-to-raise-your-price/
- Repricer.com blog, Dashboard key features — https://www.repricer.com/blog/repricer-dashboard-key-features/
- BQool Rule-Based Repricing Central — https://www.bqool.com/products/rule-based-repricing-central/
- BQool FAQ, Competition outside Min and Max — https://support.bqool.com/hc/en-us/articles/360019576034-FAQ-What-happens-if-the-Competition-found-outside-Min-and-Max-Prices-Settings
- INSEAD Knowledge (Popescu), Pricing automation — https://knowledge.insead.edu/strategy/how-pricing-automation-is-impacting-e-commerce-4718
- Rekabet Kurumu, Trendyol taahhüt duyurusu — https://rekabet.gov.tr/Dosya/trendyol-duyurusu-20241128134225533.pdf
- Rekabet Kurumu, D-Market (Hepsiburada) soruşturması — https://www.rekabet.gov.tr/en/Guncel/investigation-conducted-about-d-market-e-13f9b46f30b2ef1193d70050568585c9
- Legal500, Buybox practices — https://www.legal500.com/intelligence/turkey/antitrust-competition-law/competition-law-assessment-of-buybox-practices-in-digital-marketplaces
- Trendyol Developers FAQ — https://developers.trendyol.com/tr/v3.0/docs/4-frequently-asked-questions
- BirFatura, Trendyol Buybox — https://birfatura.com/trendyol-buybox-nedir-nasil-girilir/
- Ticimax, Buybox nedir — https://www.ticimax.com/blog/buybox-nedir
- Chen, Mislove, Wilson (WWW 2016) — https://www.khoury.northeastern.edu/home/cbw/static/pdf/amazon-www16.pdf
- Musolff (Management Science 2026) — https://pubsonline.informs.org/doi/10.1287/mnsc.2022.02462
- Price2Spy, Competitor stock-outs — https://www.price2spy.com/blog/?p=12451
- Price2Spy, Pricing position — https://www.price2spy.com/blog/?p=10564
- Price2Spy, Price Competitiveness report — https://www.price2spy.com/blog/price2spy-introduces-price-competitiveness-report/
- easystats check_outliers (Leys vd. 2013 eşikleri) — https://easystats.github.io/performance/articles/check_outliers
- NYU Stern, Thomas & Morwitz 2005 özeti — https://w4.stern.nyu.edu/sternbusiness/fall_2005/pennySaved.html
- Romano, Patterson, Candès 2019 (CQR) — https://arxiv.org/abs/1905.03222v1 ve https://ar5iv.arxiv.org/html/1905.03222
- scikit-learn, GBR quantile örneği — https://scikit-learn.org/stable/auto_examples/ensemble/plot_gradient_boosting_quantile.html
- scikit-learn, Quantile regression örneği — https://scikit-learn.org/stable/auto_examples/linear_model/plot_quantile_regression.html
- LightGBM Parameters — https://lightgbm.readthedocs.io/en/stable/Parameters.html
- Gibbs & Candès 2021 (ACI) — https://arxiv.org/pdf/2106.00170v3
- MAPIE TimeSeriesRegressor — https://mapie.readthedocs.io/en/stable/generated/mapie.regression.TimeSeriesRegressor.html
- Chernozhukov, Fernández-Val, Galichon 2010 (rearrangement) — https://arxiv.org/pdf/0704.3649
- scoringutils, Scoring rules — https://cran.r-project.org/web/packages/scoringutils/vignettes/scoring-rules.html
- Gneiting & Raftery 2007 — https://sites.stat.washington.edu/people/raftery/Research/PDF/Gneiting2007jrssb.pdf
- Wikipedia, Purged cross-validation (ikincil özet) — https://en.wikipedia.org/wiki/Purged_cross-validation
- FastAPI, Background Tasks — https://fastapi.tiangolo.com/tutorial/background-tasks/
- FastAPI, Server-Sent Events — https://fastapi.tiangolo.com/tutorial/server-sent-events/
- Google AIP-151 — https://google.aip.dev/151
- Microsoft API Guidelines (Azure) — https://github.com/microsoft/api-guidelines/blob/vNext/azure/Guidelines.md
- IETF Idempotency-Key draft — https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/
- PostgreSQL 17, Explicit Locking — https://www.postgresql.org/docs/17/explicit-locking.html
- PgQueuer, SKIP LOCKED — https://janbjorge.github.io/pgqueuer/reference/skip-locked/
- PyPI pgqueuer — https://pypi.org/project/pgqueuer
- PyPI procrastinate — https://pypi.org/pypi/procrastinate
- procrastinate, Retry stalled jobs — https://procrastinate.readthedocs.io/en/stable/howto/production/retry_stalled_jobs.html
- Microsoft Tech Community, Postgres as a job queue — https://techcommunity.microsoft.com/blog/adforpostgresql/potential-consequences-of-using-postgres-as-a-job-queue/4514332
- Brandur, Postgres job queues & MVCC — https://www.brandur.org/postgres-queues
- TanStack Query v5, Polling — https://tanstack.com/query/v5/docs/framework/react/guides/polling.md
- Kay vd. 2016, When(ish) is my bus — https://vis.mit.edu/classes/6.859/readings/pdfs/Kay-WhenishIsMyBus.pdf
- Padilla, Kay, Hullman 2020, Uncertainty Visualization — https://moodle2.units.it/pluginfile.php/466375/mod_resource/content/0/Uncertainty_Visualization_Padilla_Kay_Hullman_2020.pdf
- Kale, Kay, Hullman 2020 — https://arxiv.org/pdf/2007.14516v3.pdf
- Jason Collins, How likely is likely (Mauboussin özeti) — https://blog.jcx.au/posts/how-likely-is-likely
- ECharts confidence-band örneği — https://apache.googlesource.com/echarts-examples/+/62672d5da9f4febd4533c10bb5c701b4fb5307d8/public/examples/ts/confidence-band.ts
- NN/g, Progress Indicators — https://nngroup.com/articles/progress-indicators
- Datadog, Alert fatigue — https://www.datadoghq.com/blog/best-practices-to-prevent-alert-fatigue.md
- Prisync, Shopify App Store — https://apps.shopify.com/prisync-ai-dynamic-pricing
- Omnia Retail Pricewatch — https://www.omniaretail.com/pricewatch
