# Test Planı — Banking Payment System API

## 1. Giriş ve Kapsam

Bu doküman, **Banking Payment System API** için hazırlanan test stratejisini,
kapsamını, kullanılan test tasarım tekniklerini ve onay kriterlerini tanımlar.
Proje, hesap yönetimi, para yatırma/çekme, hesaplar arası transfer ve hesap
durumu (aktif/donmuş/kapalı) yönetimi özelliklerini içeren bir REST API'dir.

Test seviyeleri (ISTQB SDLC/STLC ile uyumlu):

| Seviye | Karşılık | Bu projede |
|---|---|---|
| Unit | Tekil fonksiyon/iş kuralı | `crud.py` içindeki iş kuralları (örtük olarak entegrasyon testleriyle kapsanır) |
| Integration | Servis + veritabanı | Tüm `tests/` paketi (FastAPI `TestClient` + SQLite test DB) |
| System | Uçtan uca API akışı | `test_transactions.py`, transfer senaryoları |
| Acceptance / UAT | İş gereksinimi onayı | Bu dokümandaki "Onay Kriterleri" + 4 kişilik ekip onay süreci |

## 2. Test Kapsamı

### Kapsam İçi
- Kullanıcı kaydı ve kimlik doğrulama (JWT)
- Hesap oluşturma, listeleme, bakiye sorgulama
- Para yatırma / çekme
- Hesaplar arası transfer (aynı para birimi, günlük limit)
- Hesap durumu state machine: `active` ⇄ `frozen` → `closed`
- Yetkilendirme (kullanıcı sadece kendi hesabına erişebilir)
- Girdi doğrulama (Pydantic: tip, aralık, format)

### Kapsam Dışı
- Gerçek ödeme ağı / 3. parti banka entegrasyonu (mock/yok)
- Çoklu para birimi döviz çevirisi
- Performans / yük testleri (ayrı bir faz olarak planlanabilir)
- Frontend / UI testleri (proje API-only)

## 3. Test Tasarım Teknikleri ve Eşlemeleri

| Teknik (ISTQB) | Uygulandığı Dosya | Örnek |
|---|---|---|
| Equivalence Partitioning (EP) | `tests/test_equivalence_partitioning.py` | Geçerli/geçersiz para birimi, hesap tipi, e-posta formatı |
| Boundary Value Analysis (BVA) | `tests/test_boundary_value_analysis.py` | Tutar = 0.00 / 0.01; günlük limit = 9999.99 / 10000.00 / 10000.01 |
| State Transition Testing | `tests/test_state_transitions.py` | Hesap durumu: active → frozen → closed ve geçersiz geçişler |
| Negative Testing | `tests/test_negative_cases.py` | Yetkisiz erişim, yetersiz bakiye, hatalı kimlik bilgisi |
| Functional / Smoke (happy path) | `test_auth.py`, `test_accounts.py`, `test_transactions.py` | Kayıt, giriş, hesap açma, yatırma/çekme/transfer |
| Regression | Tüm paket (CI'da her commit'te otomatik çalışır) | `.github/workflows/ci.yml` |

## 4. Test Ortamı

- Python 3.11 / 3.12
- FastAPI `TestClient` (in-process, ağ gerektirmez)
- Her test fonksiyonu için izole, bellek içi SQLite veritabanı (`tests/conftest.py`)
- CI: GitHub Actions, her push/PR'da otomatik çalışır

## 5. Test Verisi Stratejisi

- Her test kendi kullanıcı/hesap verisini oluşturur (test izolasyonu)
- `conftest.py` içindeki fixture'lar (`auth_headers`, `funded_account`,
  `empty_account`) tekrar eden kurulum adımlarını merkezi hale getirir
- "White-box" senaryolarda (örn. donmuş hesap) `db_session` fixture'ı ile
  veritabanı doğrudan manipüle edilir

## 6. Hata Yönetimi ve Raporlama

- Tüm iş kuralı hataları `BankingError` alt sınıfları ile standart HTTP
  durum kodlarına ve JSON `{"detail": "..."}` formatına eşlenir (bkz.
  `app/exceptions.py`, `app/main.py`)
- Bulunan hatalar `docs/BUG_REPORTS.md` içinde örnek formatla raporlanır

## 7. Onay Kriterleri (Sign-off Criteria)

Proje aşağıdaki kriterler karşılandığında **tamamlanmış** sayılır:

1. ✅ Tüm test paketi başarıyla geçer (`pytest`)
2. ✅ Kod kapsamı (coverage) ≥ %90
3. ✅ CI pipeline yeşil (her commit'te otomatik test)
4. ✅ Traceability matrix'teki tüm gereksinimler en az bir test ile eşleşir
5. ✅ Aşağıdaki 4 rolün tamamı onay verir:
   - Test Mühendisi
   - Kıdemli Test Mühendisi
   - QA Lead
   - QA Manager

## 8. Riskler ve Varsayımlar

| Risk | Etki | Azaltım |
|---|---|---|
| JWT secret'ın varsayılan değerle bırakılması | Yüksek (üretimde) | `JWT_SECRET_KEY` ortam değişkeni ile override edilmeli |
| SQLite'ın eşzamanlılık limitleri | Orta | Üretimde PostgreSQL/MySQL'e geçiş (`DATABASE_URL` ile destekleniyor) |
| Decimal/float serileştirme tutarsızlığı | Orta | v1'de tespit edildi ve `BalanceOut` şeması ile düzeltildi |
