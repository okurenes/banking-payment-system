# Banking Payment System API

QA / Test Otomasyonu portfolyo projesi: bankacılık benzeri bir **ödeme
sistemi REST API'si** ve bu API için yazılmış **kapsamlı test paketi**.

> Bu proje, 4 kişilik bir QA ekibinin (Test Mühendisi → Kıdemli Test
> Mühendisi → QA Lead → QA Manager) iteratif inceleme/revizyon süreciyle
> geliştirilmiştir. Detaylar için `docs/` klasörüne bakın.

## Özellikler

- 🔐 JWT tabanlı kimlik doğrulama (kayıt / giriş)
- 🏦 Hesap yönetimi: oluşturma, listeleme, bakiye sorgulama
- 💰 Para yatırma / çekme (2 ondalık hassasiyet, `Decimal` ile)
- 🔁 Hesaplar arası transfer (para birimi kontrolü + günlük limit: 10.000)
- 🔄 Hesap durumu state machine: `active` ⇄ `frozen` → `closed`
- 🧾 İşlem geçmişi (transaction history)
- ✅ 65 otomatik test, **%97 kod kapsamı**, CI/CD pipeline (GitHub Actions)

## Mimari

```
app/
├── main.py        # FastAPI route'ları
├── models.py      # SQLAlchemy ORM modelleri (User, Account, Transaction)
├── schemas.py     # Pydantic request/response şemaları
├── crud.py        # İş kuralları (deposit/withdraw/transfer/state-machine)
├── auth.py        # JWT + parola hashleme (pbkdf2_sha256)
└── exceptions.py  # Domain hataları -> HTTP durum kodları eşlemesi

tests/
├── conftest.py                     # İzole test DB + fixture'lar
├── test_auth.py                    # Kimlik doğrulama (happy path)
├── test_accounts.py                # Hesap işlemleri (happy path)
├── test_transactions.py            # Yatırma/çekme/transfer (happy path)
├── test_negative_cases.py          # Negatif & yetkilendirme testleri
├── test_state_transitions.py       # Hesap durumu state-transition testleri
├── test_boundary_value_analysis.py # BVA (sınır değer analizi)
└── test_equivalence_partitioning.py# EP (eşdeğer sınıf testleri)

docs/
├── TEST_PLAN.md           # Test stratejisi, kapsam, onay kriterleri
├── TRACEABILITY_MATRIX.md # Gereksinim <-> test eşlemesi
└── BUG_REPORTS.md         # Bulunan ve çözülen hatalar

postman/
└── banking_api_collection.json  # Manuel test koleksiyonu
```

## Kurulum

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
```

## API'yi Çalıştırma

```bash
uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000
- Etkileşimli dokümantasyon (Swagger UI): http://127.0.0.1:8000/docs
- Sağlık kontrolü: `GET /health`

Varsayılan olarak `./banking.db` adlı bir SQLite dosyası kullanılır.
Farklı bir veritabanı (örn. PostgreSQL) için `DATABASE_URL` ortam
değişkenini ayarlayın:

```bash
export DATABASE_URL="postgresql://user:pass@localhost:5432/banking"
```

## Testleri Çalıştırma

```bash
pytest
```

Bu komut otomatik olarak:
- Tüm 65 testi izole, bellek içi SQLite veritabanlarıyla çalıştırır
- Terminal + HTML kapsam raporu üretir (`htmlcov/index.html`)

Tek bir test dosyasını çalıştırmak için:

```bash
pytest tests/test_boundary_value_analysis.py -v
```

## Örnek Kullanım (curl)

```bash
# 1) Kayıt
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@example.com","full_name":"Demo User","password":"DemoPass123"}'

# 2) Giriş -> token al
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login \
  -d "username=demo&password=DemoPass123" | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# 3) Hesap aç
curl -X POST http://127.0.0.1:8000/accounts \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"account_type":"checking","currency":"TRY"}'

# 4) Para yatır (ACCOUNT_NUMBER yukarıdaki yanıttan alınır)
curl -X POST http://127.0.0.1:8000/accounts/ACCOUNT_NUMBER/deposit \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"amount":"500.00","description":"ilk yatirim"}'
```

## Postman ile Manuel Test

`postman/banking_api_collection.json` dosyasını Postman'e import edin.
Koleksiyon, `base_url` collection variable'ı ile çalışır (varsayılan
`http://127.0.0.1:8000`). İstekler sırasıyla çalıştırılmalıdır:
Register → Login → Create Account(s) → Deposit/Withdraw/Transfer.

## QA Süreci

Bu proje, dört farklı QA rolünün incelemesinden geçmiştir:

| Round | Rol | Odak |
|---|---|---|
| 1 | Test Mühendisi | Happy-path fonksiyonel testler |
| 1 | Kıdemli Test Mühendisi | Negatif senaryolar, yetkilendirme, iş kuralları |
| 2 | QA Lead | BVA / EP / State Transition teknikleri, CI/CD, test planı, traceability |
| 3 | QA Manager | Dokümantasyon, bug raporları, Postman koleksiyonu, sign-off |

Detaylı bilgi için `docs/TEST_PLAN.md`, `docs/TRACEABILITY_MATRIX.md` ve
`docs/BUG_REPORTS.md` dosyalarına bakın.

## Lisans

Bu proje bir portfolyo/eğitim projesidir; serbestçe kullanılabilir.
