# OnurAlanTestOtomasyonu (v14 — 3 Saatlik 100.000+ Hasta ve Düşman Simülasyonu)

Bağımsız, 7/24 her **3 saatte bir** çalışan 100.000+ sentetik hasta yük, kaos ve kurumsal güvenlik otomasyonu motoru. Her koşu sonunda **eski sonuçları otomatik siler**, yalnız en güncel raporu tutar ve sonuçları canlı Komuta Merkezi + Windows/WhatsApp bildirim kanallarıyla iletir.

## Canlı Komuta Merkezi (GitHub Pages)
- **Canlı Panel:** https://onur-de.github.io/OnurAlanTestOtomasyonu/
- **Birleşik Komuta Merkezi:** [BIRLESIK_KOMUTA_MERKEZI.html](BIRLESIK_KOMUTA_MERKEZI.html)
- **Son 3 Saatlik Rapor:** [SON_3SAATLIK_SIMULASYON_RAPORU.md](SON_3SAATLIK_SIMULASYON_RAPORU.md)
- **Düşman Simülasyon Paneli:** [canli_denetim_paneli.html](canli_denetim_paneli.html)

## 8 Kurumsal Otomasyon Kapısı (v14)
1. **100.000+ Sentetik Hasta & Eşzamanlı Red-Team Fırtınası (`motor/massive_patient_storm.py`):** Native Go `k6 v2.4.0` (5 eşzamanlı senaryo) + `Faker` çok dilli hasta profilleri + özyinelemeli `psutil` RAM/Handle/CPU eğimi (`dc_server_5xx == 0`, `%100` saldırı engeli).
2. **Canlı Docker PostgreSQL 17 (`motor/pg_docker_engine.py`):** DentaCore'un 63 göçünün tamamı (`init.sql` + `002..064`), non-superuser `FORCE RLS` 0-sızıntı kanıtı, 25-paralel `btree_gist` çakışma kilidi (`1 commit / 24 conflict`) ve `ROLLBACK` atomikliği.
3. **Shopify Toxiproxy Docker Kaos (`motor/toxiproxy_chaos_engine.py`):** Gerçek TCP `350ms` gecikme enjeksiyonu, `reset_peer` kopma simülasyonu ve sıfır çökme ile anında toparlanma doğrulaması.
4. **DevSecOps Tarayıcıları (`motor/devsecops_local_scanners.py`):** Docker Gitleaks (temiz + sahte sır yakalama), OpenAPI/Schemathesis (kasıtlı 500 yakalama), OWASP ASVS L2 + ZAP, Ruff ve Bandit SAST.
5. **Klinik L3 LLM & NVIDIA Garak Red-Team (`motor/live_llm_redteam.py`):** Zero-width/leetspeak ilaç gizleme, dolaylı enjeksiyon, hamile/çocuk doz, KVKK TCKN ve RG 33075 kalkanı.
6. **Atomik Eski Sonuç Temizliği & Proaktif Bildirim (`motor/retention_and_notify.py`):** Yeni raporu atomik yazıp doğruladıktan sonra tüm eski `RUN-*.json`, eski JSONL satırları ve çöp geçici dosyaları siler; PII/sır maskeli Windows Toast + opsiyonel WhatsApp özeti gönderir.
7. **56-Slot 3 Saatlik Haftalık Müfredat & v13 Düşman Motoru (`motor/adversarial_engine.py`):** Step-Up MFA, Sesli AI replay kalkanı, Yıldız/RG 33075, 64+ WhatsApp Jüri ve CJK/spam sıfır GitHub Radar.
8. **Birleşik Komuta Merkezi (`motor/unified_control_center.py`):** `sloplint 0 FAIL`, `0` inline style, `>=44px` dokunma hedefleri, Playwright `1440x900` & `390x844` `0` hata / `0px` taşma.

## Hızlı Çalıştırma
```bash
# Yerel 100.000+ hasta + tüm 8 kapı + eski sonuç temizliği
python -B -X utf8 motor/adversarial_engine.py --turns 1 --patients 100000

# Yerel tam anti-totoloji öz-test (tüm negatif kontroller dahil)
python -B -X utf8 motor/adversarial_engine.py --self-test --patients 30000

# Bulut CI 3 saatlik mod (GitHub Actions cron: 0 */3 * * *)
python -B -X utf8 motor/adversarial_engine.py --ci-3h --patients 30000
```
