# Bug Raporları

Proje geliştirme sürecinde QA ekibi tarafından bulunan ve çözülen hatalar,
standart bug raporu formatında aşağıda listelenmiştir.

---

## BUG-001 — `/balance` endpoint'i tutarı `float` olarak döndürüyor

| Alan | Değer |
|---|---|
| **Bulan** | Test Mühendisi (v1 inceleme) |
| **Önem (Severity)** | Orta |
| **Öncelik (Priority)** | Yüksek |
| **Durum** | ✅ Çözüldü |
| **İlgili Test** | `tests/test_accounts.py::test_get_account_balance` |

**Adımlar:**
1. Bir hesap oluştur ve 1000.00 yatır.
2. `GET /accounts/{account_number}/balance` çağır.

**Beklenen:** `{"balance": "1000.00", ...}` — diğer tüm para tutarı alanlarıyla
(`deposit`, `withdraw`, `transfer`) aynı string/Decimal formatı.

**Gerçekleşen:** `{"balance": 1000.0, ...}` — JSON `float` olarak döner.
Finansal bir API'de tutarların `float` olarak temsil edilmesi yuvarlama
hatalarına ve istemci tarafında tutarsız parse'a yol açabilir.

**Kök Neden:** Endpoint, Pydantic `response_model` kullanmadan ham `dict`
döndürüyordu; FastAPI bu durumda `Decimal` değerini `jsonable_encoder` ile
`float`'a çeviriyor.

**Düzeltme:** `schemas.BalanceOut` (Pydantic modeli, `balance: Decimal`)
eklendi ve endpoint'e `response_model=schemas.BalanceOut` tanımlandı. Diğer
tüm Pydantic modelleri zaten `Decimal`'i string olarak serileştiriyor, artık
tutarlı.

---

## BUG-002 — Transfer işlemlerinde günlük limit kontrolü yoktu

| Alan | Değer |
|---|---|
| **Bulan** | Kıdemli Test Mühendisi / QA Lead (test tasarımı sırasında) |
| **Önem (Severity)** | Yüksek |
| **Öncelik (Priority)** | Yüksek |
| **Durum** | ✅ Çözüldü (yeni iş kuralı olarak eklendi) |
| **İlgili Testler** | `tests/test_negative_cases.py::test_transfer_exceeding_daily_limit_returns_400`, `tests/test_boundary_value_analysis.py` (6 BVA senaryosu) |

**Tanım:** İlk implementasyonda `/transfers` endpoint'i, kaynak hesapta
yeterli bakiye olduğu sürece sınırsız tutarda ve sınırsız sayıda transfere
izin veriyordu. Bankacılık BT süreçlerinde günlük işlem limiti standart bir
kontrol gereksinimidir ve test tasarımı (BVA) sırasında bu kontrolün eksik
olduğu fark edildi.

**Düzeltme:** `crud.py` içine `DAILY_TRANSFER_LIMIT = 10000.00` sabiti ve
`_today_transferred_out_total()` fonksiyonu eklendi; `transfer()` artık
günün toplam çıkış tutarını + yeni tutarı limitle karşılaştırıyor ve aşım
durumunda `DailyTransferLimitExceededError` (HTTP 400) fırlatıyor.

---

## BUG-003 — Test çalıştırmalarında `passlib`/`bcrypt` uyarısı ve yavaş testler

| Alan | Değer |
|---|---|
| **Bulan** | QA Lead (CI pipeline kurulumu sırasında) |
| **Önem (Severity)** | Düşük |
| **Öncelik (Priority)** | Orta |
| **Durum** | ✅ Çözüldü |
| **İlgili Test** | Tüm test paketi (performans gözlemi) |

**Tanım:** `passlib`'in `bcrypt` şeması, yüklü `bcrypt` paketinin yeni
sürümüyle (`__about__` modülü kaldırılmış) uyumsuz olduğu için stderr'e
hata izi yazıyordu. Ayrıca bcrypt'in varsayılan 12 round maliyeti, 65 testlik
paketin çalışma süresini ~32 saniyeye çıkarıyordu (her kullanıcı kaydında
hash hesaplanıyor).

**Düzeltme:** Parola hashleme algoritması `pbkdf2_sha256` olarak
değiştirildi (saf Python, harici derlenmiş bağımlılık yok, `passlib` ile
tam uyumlu). Sonuç: test süresi ~32s → ~7s, gürültülü stderr çıktısı
ortadan kalktı.

---

## Açık / İzlenen Konular (Kapsam Dışı, Gelecek Faz)

- Performans/yük testleri (örn. eşzamanlı transferlerde race condition)
  için ayrı bir test fazı planlanmalı.
- Üretim ortamı için `JWT_SECRET_KEY` zorunlu hale getirilmeli (şu anda
  geliştirme için varsayılan bir değeri var).
