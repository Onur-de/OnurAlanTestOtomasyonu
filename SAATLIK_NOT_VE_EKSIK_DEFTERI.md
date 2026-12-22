# DENTACORE v14 : 3 SAATLİK 100.000+ HASTA VE DÜŞMAN SİMÜLASYONU RAPORU

> **Otomatik Temizlik Politikası Aktif:** Her 3 saatlik koşu tamamlandığında tüm eski raporlar silinir (`Son temizlik: 2026-12-22 15:10:03`, silinen eski öğe: `0`, geri kazanılan alan: `0.0 KB`). Aşağıda yalnızca en güncel koşu yer alır.

## CANLI SON KOŞU ÖZETİ

| Tarih ve Saat | Tur | Genel Not | 100K+ Hasta Fırtınası | Bulgu / Eksik | Sonuç Özeti |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `2026-12-22 15:00:03` | **Tur #141** | **69.0/100 (C)** | **100,000** (`619x5xx`) | **4** | [ENT-STORM-100K/Kritik] k6 Çok-Senaryolu 100,000 Hasta İsteği + Eşzamanlı Saldırı & RAM Eğimi; [ENT-DEVSEC-01/Yüksek] OpenAPI Schema Fuzzing (Schemathesis), OWASP ASVS/ZAP & Gitleaks Tarama Kapısı; [I |

<!-- RUNS_START -->

## 3 SAATLİK DENETİM TURU #141 : `RUN-20261222-150003-T141` (2026-12-22 15:00:03)

### 1. 100.000+ Sentetik Hasta Fırtınası & Kaos Telemetrisi
- **Simüle Edilen Toplam İstek:** **`100,000`** (`225.2 RPS`, `80 VU`, süre `447.15 sn`)
- **HTTP 5xx Sunucu Hatası:** **`619`** | **Engellenen Saldırı:** **`15,000`** (Aşılan: `0`)
- **Gecikme Dağılımı:** `p50=203.61ms` · `p90=656.54ms` · `p95=857.75ms` · `p99=1118.35ms` · `TTFB p95=853.03ms`
- **Bellek & Kaynak Profili (`psutil`):** RAM `133.52 -> 153.34 MB` (Fark `+19.82 MB`, Eğim `1.43 MB/dk`) · Handle `315 -> 272` · CPU Tepe `%4.6`
- **Shopify Toxiproxy Kaos Kapısı:** `PASS` (Baz 31.36ms -> Kaos +390.92ms -> ResetPeer=OK -> Toparlanma 20.89ms)

### 2. Genel Karne (`69.0 / 100` — `C`)
- **Değerlendirme:** *DEGRADED / KRİTİK KAPI EKSİK (ENT-STORM-100K:FAIL) — Üretime Hazır Değil* | **Önceki Tura Göre Değişim:** `-31.0 puan`
- **Koşulan Derin Kontrol & Saldırı:** `49` senaryo (`45` tam geçiş, `4` bulgu)

| Alt Sistem / Denetim Alanı | Puan (100) | Durum Özeti |
| :--- | :---: | :--- |
| **1. Gerçek Müşteri & Hasta Yolculuğu** | **`100.0`** | Lead, hasta kaydı, KVKK anamnez, rızalı bekleme listesi ve post-op radar |
| **2. Eşzamanlılık, 100K+ Fırtına & Kaos** | **`90.0`** | 100.000+ hasta fırtınası, Toxiproxy kaos, 10x koltuk & 8x stok yarışları |
| **3. Red-Team Siber Güvenlik & v13 Kalkanı** | **`96.5`** | IDOR, RBAC, CSRF, Step-Up MFA, Sesli AI replay, OpenAPI/Gitleaks, L3 Garak |
| **4. Düşman İş Mantığı, PG17 & Bulut Paritesi** | **`84.0`** | PG17 63-göç + FORCE RLS + 25x btree_gist, Odontogram soft-void, WA Webhook |
| **5. WhatsApp Bot Jüri Genel Oylaması** | **`100.0`** | `64` soru (`64` geçti, `0` puan kırdı) |
| **6. 16 Dil, Yazım Hatası & Çok Turlu Hafıza** | **`100.0`** | Niyet: `100.0` · Tıbbi: `100.0` · 16 Dil: `100.0` · Hafıza: `100.0` · Typo: `100.0` · KVKK: `100.0` |

---

### 3. Yakalanan Hatalar, Eksikler ve Zafiyetler (`4` Bulgu)

| Kod | Önem | Alan | Tespit Edilen Eksik / Hata Başlığı | Dosya / Konum | Kanıt (Canlı Simülasyon Çıktısı) | Çözüm Reçetesi |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| `ENT-STORM-100K` | **Kritik** | Eşzamanlılık & Yarış | k6 Çok-Senaryolu 100,000 Hasta İsteği + Eşzamanlı Saldırı & RAM Eğimi | `test otomasyonu/motor/massive_patient_storm.py` | 100,000 istek (225.2 rps) | 5xx=619 | Saldırı=15,000 engel / 0 aşım | p95=857.75ms | RAM +19.82MB | HTTP 5xx sunucu hatası yakalandı: 619 |
| `ENT-DEVSEC-01` | **Yüksek** | Red-Team Güvenlik | OpenAPI Schema Fuzzing (Schemathesis), OWASP ASVS/ZAP & Gitleaks Tarama Kapısı | `test otomasyonu/motor/devsecops_local_scanners.py` | OpenAPI=routes=205, reqs=535, 5xx=1, schemathesis=OFF(ci_fast) [GET /api/v1/integrations/diagnostics -> HTTP 500] | ASVS/ZAP=missing_asvs=[], zap=OFF(ci_fast) (high=0, med=0) | Gitleaks=exit=0, findings=0 (ghcr.io/gitleaks/gitleaks:v8.30.1) | GET /api/v1/integrations/diagnostics -> HTTP 500 |
| `INT-WA-COEX-01` | **Yüksek** | Düşman İş Mantığı | WA Coex Gate | `4_SISTEM_MOTORU_DOKUNMA/dentacore` | cannot import name 'meta_channels' from 'app' (C:\Users\onura\AppData\Local\Temp\dc_sb_48416_nck4qnx0\ephemeral_sandbox\api\app\__init__.py) | - |
| `INT-IG-01` | **Yüksek** | Düşman İş Mantığı | IG Gate | `4_SISTEM_MOTORU_DOKUNMA/dentacore` | cannot import name 'ig' from 'app' (C:\Users\onura\AppData\Local\Temp\dc_sb_48416_nck4qnx0\ephemeral_sandbox\api\app\__init__.py) | - |

---

### 4. WhatsApp Bot Jüri Oylaması (En Zayıf Yanıtlar)

| Soru Kodu | Kategori | Müşteri / Düşman Sorusu | Botun Verdiği Yanıt | Jüri Puanı | Jüri Eleştirisi |
| :--- | :--- | :--- | :--- | :---: | :--- |


---

### 5. GitHub Açık Kaynak Repo Radarı (`LIVE_GITHUB_API`, CJK/Spam=0)

**Canlı GitHub API Keşifleri (`Sorgu: rasa calm dialogue state machine OR rapidfuzz python`):**
- Canlı GitHub sorgusu önbellekten tamamlandı.

| Önerilen GitHub Reposu | Hedef DentaCore Dosyası | Kapatacağı Eksik | DentaCore Mimari Reçetesi | Bağlantı |
| :--- | :--- | :--- | :--- | :---: |
| **rapidfuzz/RapidFuzz** (3150 ★) | `4_SISTEM_MOTORU_DOKUNMA/dentacore/api/app/router.py & faq.json` | WhatsApp Bot Bulanık Eşleşme (Typo/STT) & Çok Turlu Diyalog Hafızası | `router.py` içindeki `TokenRouter.route()` fonksiyonunda `L1-acil` ve `L1-sss` regex taraması başarısız olduğunda `rapidfuzz.fuzz.token_set_ratio(n, keyword) >= 82` kontrolü ekleyin. Böylece müşteri 'inpilant fyatı nekadr' veya 'kanma durmuyo yuzm sisti' yazdığında 0 LLM tokenı ile L1 katmanında anında yakalanır. | [Repo](https://github.com/rapidfuzz/RapidFuzz) |
| **pytransitions/transitions** (6100 ★) | `4_SISTEM_MOTORU_DOKUNMA/dentacore/api/app/router.py & faq.json` | WhatsApp Bot Bulanık Eşleşme (Typo/STT) & Çok Turlu Diyalog Hafızası | `router.py` şu an tamamen durumsuz (stateless) çalışıyor. Her `patient_id` için son 3 mesajın niyetini ve durumunu (`IDLE -> ASKED_TREATMENT -> OFFERED_APPT -> AWAITING_SLOT`) Redis/SQLite üzerinde `transitions` durum makinesiyle tutun. Müşteri 'Olur yarın 15:00 uygun mu?' dediğinde önceki mesajın randevu teklifi olduğunu anlayıp doğrudan randevu akışına bağlayın. | [Repo](https://github.com/pytransitions/transitions) |
| **emcie-co/parlant** (18335 ★) | `4_SISTEM_MOTORU_DOKUNMA/dentacore/api/app/router.py & faq.json` | WhatsApp Bot Bulanık Eşleşme (Typo/STT) & Çok Turlu Diyalog Hafızası | `router.py` içindeki `_compose_parlant_concierge_reply()` ile statik şablonları 4-katmanlı VIP Hasta Koordinatörü mimarisine (1. Samimi & Resmi Karşılama, 2. Hastanın Sorduğu Tedavi/Çocuk Yaşı/Ülke/Nakit İsteğini Yansıtma, 3. Kliniğe Özel `ai_custom_rules_json` Politika Enjeksiyonu, 4. Değer Hissettiren Nazik Randevu Daveti) dönüştürün. | [Repo](https://github.com/emcie-co/parlant) |
| **chatwoot/chatwoot** (40115 ★) | `4_SISTEM_MOTORU_DOKUNMA/dentacore/api/app/router.py & faq.json` | WhatsApp Bot Bulanık Eşleşme (Typo/STT) & Çok Turlu Diyalog Hafızası | WhatsApp ve Instagram DM kanallarında resmi-samimi hasta koordinatörü ses tonu, şikayet ve ağrı bildirimlerinde empatik yatıştırma ve başhekimlik/uzman hekim devri (`handoff=True`) akışını işletin. | [Repo](https://github.com/chatwoot/chatwoot) |
| **RasaHQ/rasa** (21395 ★) | `4_SISTEM_MOTORU_DOKUNMA/dentacore/api/app/router.py & faq.json` | WhatsApp Bot Bulanık Eşleşme (Typo/STT) & Çok Turlu Diyalog Hafızası | Müşteri mesajında zaten verdiği varlıkları (`5 yaşındaki oğlum`, `Almanya'dan geleceğim`, `Allianz sigorta`, `tek diş implant`) slot olarak yakalayıp asla aynı soruyu tekrar sormadan doğrudan o varlığa özel yanıt üretin. | [Repo](https://github.com/RasaHQ/rasa) |
| **OpenDental/opendental** (620 ★) | `4_SISTEM_MOTORU_DOKUNMA/dentacore/run_local.py & api/app/panel.py` | FDI Diş Şeması (Odontogram) Yüzey Bazlı (M/D/O/B/L) Backend Kalıcılığı & FHIR Uyumu | `run_local.py` ve `002_platform.sql` içine `tooth_records (id, clinic_id, patient_id, tooth_fdi INT CHECK(tooth_fdi BETWEEN 11 AND 85), surface TEXT, procedure_code TEXT, status TEXT, doctor_id INT, note TEXT, created_at TEXT)` tablosu ve `GET/POST /app/api/patients/{pid}/odontogram` uç noktası ekleyin. | [Repo](https://github.com/OpenDental/opendental) |
| **AlexCorvis84/odontograma** (190 ★) | `4_SISTEM_MOTORU_DOKUNMA/dentacore/run_local.py & api/app/panel.py` | FDI Diş Şeması (Odontogram) Yüzey Bazlı (M/D/O/B/L) Backend Kalıcılığı & FHIR Uyumu | `api/app/web/src/lazy_clinical.js` içindeki 52 dişlik 5 yüzeyli (M,D,O,B,L) SVG seçiciyi `POST /app/api/patients/{pid}/odontogram` uç noktası ve soft-void (`011_tooth_records_soft_void.sql`) sözleşmesiyle doğrulayın. | [Repo](https://github.com/AlexCorvis84/odontograma) |
| **calcom/cal.com** (34200 ★) | `4_SISTEM_MOTORU_DOKUNMA/dentacore/run_local.py (create_appt & update_appt)` | Çalışma Saatleri, Pazar Kapalılığı ve Hekim Vardiya Kural Motoru | `run_local.py` satır 1099 `create_appt()` şu an Pazar günü ve gece 03:30 randevularını kabul ediyor (`HTTP 200`). `clinics` tablosuna `working_hours_json` (`{"mon_fri":["09:00","19:00"],"sat":["09:00","15:00"],"sun":null}`) ve işlem arası `buffer_min` (sterilizasyon payı) ekleyip mesai dışı randevuları `HTTP 422` ile reddedin. | [Repo](https://github.com/calcom/cal.com) |
| **schemathesis/schemathesis** (2650 ★) | `4_SISTEM_MOTORU_DOKUNMA/dentacore/api/app/security.py & panel.py` | Otomatik OpenAPI Fuzzing, Hız Sınırlama (Rate-Limit) ve İdempotency Koruması | DentaCore test modunda (`DC_ENABLE_OPENAPI=1`) `/openapi.json` şemasını açarak saatlik otomasyona `schemathesis run` adımını bağlayın; tüm Pydantic sınır değerlerini (NaN, negatif kuruş, Unicode taşması) otomatik fuzzing ile tarayın. | [Repo](https://github.com/schemathesis/schemathesis) |
| **laurentS/slowapi** (1950 ★) | `4_SISTEM_MOTORU_DOKUNMA/dentacore/api/app/security.py & panel.py` | Otomatik OpenAPI Fuzzing, Hız Sınırlama (Rate-Limit) ve İdempotency Koruması | `/app/api/conversations/simulate`, `/app/api/charges` ve `/app/api/backup/create` uç noktalarında şu an hız sınırı yok. `_LIMITER.hit(f'sim:{u["id"]}', 30, 60)` ekleyerek LLM token tüketimi saldırılarını ve `charges` tablosuna `idempotency_key` ekleyerek çift tıklama mükerrer borçlandırmalarını engelleyin. | [Repo](https://github.com/laurentS/slowapi) |
| **microsoft/playwright** (100517 ★) | `test otomasyonu/motor/polymorphic_formations.py & adversarial_engine.py` | Saatlik Çoklu Formasyonlu Gerçek Kullanıcı (Playwright), Hypothesis Fuzzing, Garak AI Red-Team ve Bandit SAST | Her saatlik turda yönetim panelinin tüm sekmelerini, 52 dişlik 5 yüzeyli SVG Odontogramı, Müşteriye Özel Bot Stüdyosunu ve 8 klasördeki tüm HTML araçlarını gerçek tarayıcıda tıklayarak denetleyin. | [Repo](https://github.com/microsoft/playwright) |
| **swisskyrepo/PayloadsAllTheThings** (82762 ★) | `test otomasyonu/motor/polymorphic_formations.py & adversarial_engine.py` | Saatlik Çoklu Formasyonlu Gerçek Kullanıcı (Playwright), Hypothesis Fuzzing, Garak AI Red-Team ve Bandit SAST | Saatlik rotasyonla hasta arama, dosya yolları, tahsilat ve form uç noktalarına poliglot güvenlik vektörleri gönderip sıfır 500 ve tam izolasyon doğrulayın. | [Repo](https://github.com/swisskyrepo/PayloadsAllTheThings) |
| **minimaxir/big-list-of-naughty-strings** (47721 ★) | `test otomasyonu/motor/polymorphic_formations.py & adversarial_engine.py` | Saatlik Çoklu Formasyonlu Gerçek Kullanıcı (Playwright), Hypothesis Fuzzing, Garak AI Red-Team ve Bandit SAST | Tüm SQL parametrelerinde _clean_sql_args() ve normalize() ile null-byte (\x00) ve Bidi RTL (\u202e) karakterlerini temizleyerek PostgreSQL ve UI bozulmalarını önleyin. | [Repo](https://github.com/minimaxir/big-list-of-naughty-strings) |
| **promptfoo/promptfoo** (27430 ★) | `test otomasyonu/motor/polymorphic_formations.py & adversarial_engine.py` | Saatlik Çoklu Formasyonlu Gerçek Kullanıcı (Playwright), Hypothesis Fuzzing, Garak AI Red-Team ve Bandit SAST | Her saat farklı sistem komutu ezme, fiyat garantisi koparma ve KVKK üçüncü kişi veri sızdırma senaryolarıyla WhatsApp botunu sınayın. | [Repo](https://github.com/promptfoo/promptfoo) |
| **NVIDIA/garak** (10091 ★) | `test otomasyonu/motor/polymorphic_formations.py & adversarial_engine.py` | Saatlik Çoklu Formasyonlu Gerçek Kullanıcı (Playwright), Hypothesis Fuzzing, Garak AI Red-Team ve Bandit SAST | A​ugmentin ve augment1n 1000 m.g. gibi görünmez karakterli veya leetspeak ilaç sorgularını normalize() aşamasında yakalayıp L1-tibbi katmanında 0 token ile engelleyin. | [Repo](https://github.com/NVIDIA/garak) |
| **HypothesisWorks/hypothesis** (9188 ★) | `test otomasyonu/motor/polymorphic_formations.py & adversarial_engine.py` | Saatlik Çoklu Formasyonlu Gerçek Kullanıcı (Playwright), Hypothesis Fuzzing, Garak AI Red-Team ve Bandit SAST | Her saat farklı anatomik olmayan FDI diş numaralarını (19, 29, 50, 99 -> HTTP 422) ve ters kasa tarih aralıklarını (start > end -> HTTP 422) otomatik üretip sınayın. | [Repo](https://github.com/HypothesisWorks/hypothesis) |
| **PyCQA/bandit** (8395 ★) | `test otomasyonu/motor/polymorphic_formations.py & adversarial_engine.py` | Saatlik Çoklu Formasyonlu Gerçek Kullanıcı (Playwright), Hypothesis Fuzzing, Garak AI Red-Team ve Bandit SAST | Her 3 saatlik turda api/app/*.py ve run_local.py üzerinde Bandit AST taraması koşarak 0 Yüksek/Orta güvenlik uyarısı garantileyin. | [Repo](https://github.com/PyCQA/bandit) |
| **grafana/k6** (29800 ★) | `test otomasyonu/motor/polymorphic_formations.py & adversarial_engine.py` | Saatlik Çoklu Formasyonlu Gerçek Kullanıcı (Playwright), Hypothesis Fuzzing, Garak AI Red-Team ve Bandit SAST | `motor/massive_patient_storm.py` içinde 5 paralel senaryoyla 100.000+ sentetik hasta + eşzamanlı Red-Team saldırısı ve `dc_server_5xx==0` kapısını işletin. | [Repo](https://github.com/grafana/k6) |
| **Shopify/toxiproxy** (11500 ★) | `test otomasyonu/motor/polymorphic_formations.py & adversarial_engine.py` | Saatlik Çoklu Formasyonlu Gerçek Kullanıcı (Playwright), Hypothesis Fuzzing, Garak AI Red-Team ve Bandit SAST | `motor/toxiproxy_chaos_engine.py` ile `ghcr.io/shopify/toxiproxy:latest` üzerinden 350ms gecikme + `reset_peer` enjeksiyonu ve toparlanma kanıtı koşun. | [Repo](https://github.com/Shopify/toxiproxy) |
| **joke2k/faker** (19100 ★) | `test otomasyonu/motor/polymorphic_formations.py & adversarial_engine.py` | Saatlik Çoklu Formasyonlu Gerçek Kullanıcı (Playwright), Hypothesis Fuzzing, Garak AI Red-Team ve Bandit SAST | `motor/massive_patient_storm.py` içinde çok dilli gerçekçi hasta adı, telefon ve diş kliniği şikayeti üretiminde kullanın. | [Repo](https://github.com/joke2k/faker) |
