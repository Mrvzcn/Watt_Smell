# WattSmell sunucusu (FastAPI)

Web arayüzünden gelen kodu (tek dosya, zip ya da GitHub deposu) analiz motoruna (`engine/`) verir ve sonucu
ortak veri biçiminde (`docs/veri-bicimi.md`) JSON olarak döndürür.

**Yüklenen kod hiçbir zaman derlenmez veya çalıştırılmaz.** Dosyalar geçici bir klasöre
yazılır, motor tarafından metin olarak okunur ve analiz bitince silinir.

## Güvenlik (Görev 18, `guvenlik.py` ve `github.py`)

- Zip en fazla 50 MB; açılınca toplam en fazla 200 MB, tek dosya en fazla 5 MB, en fazla 50.000 girdi (zip bombası)
- `../` ya da mutlak yol içeren girdi varsa zip tamamen reddedilir (Zip Slip)
- Sembolik bağlantılar atlanır; zip'ten yalnızca `.java` ve `.kt` dosyaları çıkarılır
- GitHub için yalnızca `https://github.com/<kullanıcı>/<depo>` kabul edilir; indirme her zaman
  `codeload.github.com` adresinden, yönlendirme izlenmeden yapılır (başka siteye/iç ağa istek atılamaz)

## Kurulum ve çalıştırma (depo kökünden)

```
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r server/requirements.txt
alembic -c server/alembic.ini upgrade head     # veritabanı tablolarını oluşturur / günceller
uvicorn server.main:app --reload
```

Deneme sayfası: http://127.0.0.1:8000/docs. Kilitli endpoint'leri denemek için önce
`/api/hesap/kayit` ya da `/api/hesap/giris` ile token alın, sağ üstteki **Authorize** düğmesine yapıştırın.

## Ayarlar (`ayarlar.py`, `.env.example`)

Ayarlar ortam değişkenlerinden ya da `server/.env` dosyasından okunur. **`.env` depoya girmez.**
Hiçbiri zorunlu değildir; `.env` yoksa geliştirme için şu varsayılanlar kullanılır:

| Ayar | Varsayılan | Yayında |
|---|---|---|
| `VERITABANI_URL` | `server/wattsmell.db` (SQLite dosyası, depoya girmez) | `postgresql+psycopg://kullanici:sifre@sunucu:5432/wattsmell` |
| `JWT_GIZLI_ANAHTAR` | Her açılışta rastgele (yeniden başlayınca tekrar giriş gerekir) | Uzun, rastgele, gizli bir değer (zorunlu) |
| `JWT_GECERLILIK_DAKIKA` | 1440 (1 gün) | |
| `CORS_ADRESLERI` | `http://localhost:5173,http://127.0.0.1:5173` | Sitenin adresi |

Kod SQLAlchemy ile yazıldığı için SQLite ile PostgreSQL arasında geçiş yalnızca `VERITABANI_URL` değişikliğidir.

## Veritabanı (`veritabani.py`, `migrations/`)

Tablolar: `kullanicilar`, `projeler`, `analizler`, `geri_bildirimler` ve `puanlar`. Her analiz onu yapan kullanıcıya ve bir
projeye bağlıdır; aynı adla (zip adı / depo adı) yapılan analizler aynı projede toplanır.
Listeler ve pano büyük sonuç JSON'unu okumaz; analiz kaydedilirken tutulan özet sayıları kullanır (`ozet.py`).
Projenin "açık koku" sayısı ve pano sayıları her projenin **en son** analizine göre hesaplanır.
Tablolar Alembic migration'larıyla oluşturulur. Bir model değişince:

```
alembic -c server/alembic.ini revision --autogenerate -m "ne değişti"   # yeni migration üretir
alembic -c server/alembic.ini upgrade head                              # uygular
```

Üretilen dosya `server/migrations/versions/` altına gelir; kontrol edip modelle birlikte commit'lenir.
CI, migration'ların modellerle uyumlu olduğunu `alembic check` ile denetler.

## Geri bildirim ve puan (`geri_bildirim.py`)

- Kullanıcı her uyarı için "Doğru mu?" sorusuna oy verir. Oy, uyarının kokusu ve kuralıyla birlikte saklanır;
  böylece hangi kuralın ne kadar isabetli olduğu ölçülebilir.
- Dashboard'daki **Uyarı doğruluğu** = doğru oyları / tüm oylar. Aracın isabetini gösterdiği için
  tüm kullanıcıların oylarından hesaplanır; hiç oy yoksa boş (`null`) döner.
- "Yanlış" (`down`) oyuna isteğe bağlı **neden** (`baska_yerde`, `bilincli`, `yanlis_okuma`, `diger`) ve en fazla
  500 karakterlik **açıklama** eklenebilir. Oy "doğru"ya dönerse neden silinir. Uyarının dosyası ve satırı da
  oyla birlikte saklanır (admin sayfalarında göstermek için).
- Oy ve puanı yalnızca analizi yapan kişi verebilir (admin başkasının analizini görebilir ama oylayamaz, `403`).
  Düzeltme uygula / geri al ve yok say da aynı kurala uyar.

## Admin uç noktaları (`admin.py`)

Webde: admin'in Dashboard'u = `/ozet`, Kullanıcılar sayfası = `/kullanicilar`, Geri Bildirimler sayfası = `/geri-bildirimler` + `/degerlendirmeler`.

Tüm uç noktalar `/api/admin/` altındadır ve `admin_gerekli` ile korunur (admin olmayan `403` alır).

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/admin/ozet` | Kullanıcı / analiz sayısı, yanlış alarm oranı, ortalama yıldız, kural başına isabet ve yanlış nedenleri |
| GET | `/api/admin/geri-bildirimler?koku=&oy=` | Oylar (kim, proje, kural, dosya:satır, oy, neden, açıklama), en yeni 200 |
| GET | `/api/admin/degerlendirmeler` | Yıldızlar ve yorumlar, en yeni 200 |
| GET | `/api/admin/kullanicilar` | Kullanıcılar: rol, durum, proje / analiz sayısı, son giriş |
| POST | `/api/admin/kullanicilar` | Yeni hesap aç: `{"ad", "eposta", "sifre", "rol": "user"\|"admin"}` (şifre geçici, en az 8 karakter). Aynı e-posta `409`. `201` |
| PATCH | `/api/admin/kullanicilar/{id}` | `{"rol": "user"\|"admin", "aktif": true\|false}`. Admin kendini değiştiremez, son aktif admin kaldırılamaz (`400`) |

## Şifre sıfırlama (`hesap.py`, `eposta.py`)

- "Şifremi unuttum" denince e-postaya `WEB_ADRESI/reset-password?token=...` bağlantısı gider.
  Bağlantı 60 dakika geçerli ve tek kullanımlıktır; veritabanında token'ın yalnızca SHA-256 özeti saklanır.
- E-posta için `server/.env` içinde SMTP ayarları gerekir (`.env.example`'daki Gmail örneğine bak).
  **SMTP ayarlanmamışsa e-posta gönderilmez, bağlantı sunucu konsoluna yazılır**; geliştirmede oradan kopyalanır.
- Cevap e-posta kayıtlı olsa da olmasa da aynıdır: hangi adreslerin kayıtlı olduğu öğrenilemez.

## Giriş ve yetki (`hesap.py`, `yetki.py`, `yonetim.py`)

- Şifreler Argon2 ile özetlenerek saklanır; şifrenin kendisi hiçbir yerde tutulmaz.
- Giriş başarılıysa sunucu imzalı bir JWT verir. Web arayüzü bunu her istekte
  `Authorization: Bearer <token>` başlığıyla gönderir. Analiz endpoint'lerinin hepsi giriş ister (`401`).
- Her kullanıcı yalnızca kendi analizlerini görür; başkasının analizi `404` döner. Admin hepsini görebilir.
- Rol token'dan değil veritabanından okunur; rol değişikliği hemen geçerli olur.
- Kayıt olan herkes `user` rolündedir. Admin, Kullanıcılar sayfasından başkasını admin yapabilir ya da yeni
  admin hesabı açabilir. Sistemdeki **ilk** admin komut satırından verilir (hesap önce siteden açılmalı):

```
python -m server.yonetim admin-yap ornek@eposta.com
python -m server.yonetim kullanici-yap ornek@eposta.com    # admin yetkisini geri al
```

## Uç noktalar

| Yöntem | Adres | Açıklama |
|---|---|---|
| GET | `/api/saglik` | Sunucu ayakta mı? (giriş gerektirmez) |
| POST | `/api/hesap/kayit` | JSON: `{"ad", "eposta", "sifre"}` (şifre en az 8 karakter). `201`: `{"token", "kullanici": {"id", "ad", "eposta", "rol"}}` |
| POST | `/api/hesap/giris` | JSON: `{"eposta", "sifre"}`. Cevap kayıttaki gibi |
| GET | `/api/hesap/ben` | Token'ın sahibi olan kullanıcı |
| POST | `/api/hesap/sifre-unuttum` | `{"eposta"}`: kayıtlıysa sıfırlama bağlantısı e-postalanır. Her durumda `204` |
| POST | `/api/hesap/sifre-sifirla` | `{"token", "sifre"}`: yeni şifreyi kaydeder. Geçersiz / süresi dolmuş bağlantı `400` |
| POST | `/api/analizler` | Form: `dosya` (.zip en fazla 50 MB, ya da .java/.kt en fazla 1 MB), `kokular` (isteğe bağlı, tekrarlanabilir: wakelock / location / sensor). Proje adı dosya adından alınır |
| POST | `/api/analizler/github` | JSON: `{"url": "https://github.com/kullanici/depo", "dal": "main", "kokular": ["wakelock"]}`. Proje adı depo adıdır |
| GET | `/api/projeler` | Kullanıcının projeleri (Projelerim): analiz sayısı, açık koku, diller, son analiz |
| GET | `/api/analizler?proje=ad` | Kullanıcının analizleri, en yeni başta (Analiz Geçmişi). `proje` isteğe bağlı |
| GET | `/api/pano` | Dashboard: sayılar, koku dağılımı, son 5 analiz |
| GET | `/api/analizler/son` | Kullanıcının en son analizinin kimliği: `{"analysis_id": "a_..."}` ya da `null` |
| GET | `/api/analizler/{id}` | Kayıtlı analiz sonucu |
| POST / DELETE | `/api/analizler/{id}/uyarilar/{uyari}/duzeltme` | Düzeltmeyi uygula / geri al (motordaki Command kalıbı). `204` |
| GET | `/api/analizler/{id}/uyarilar/{uyari}/duzeltilmis-dosya` | Düzeltmesi uygulanmış dosyanın tamamı (indirme) |
| GET | `/api/analizler/{id}/rapor?kod=true` | Analizin PDF raporu (`rapor.py`). `kod=false` önce/sonra kodu eklemez |
| GET | `/api/projeler/rapor?proje=AD&kod=true` | Projenin PDF raporu: tüm sürümlerin tablosu + son analizin ayrıntısı |
| GET | `/api/analizler/{id}/yok-sayilanlar` | Yok sayılan uyarıların kimlikleri |
| PUT / DELETE | `/api/analizler/{id}/uyarilar/{uyari}/yok-say` | Uyarıyı yok say / geri al. `204` |
| PUT / DELETE | `/api/analizler/{id}/uyarilar/{uyari}/geri-bildirim` | "Doğru mu?" oyu: `{"oy": "up"}` doğru, `{"oy": "down", "neden"?, "aciklama"?}` yanlış alarm / oyu geri al. `204` |
| PUT | `/api/analizler/{id}/puan` | Analizi değerlendir: `{"yildiz": 1-5, "yorum": "..."}` (yorum en fazla 1000 karakter). Tekrar verilirse güncellenir. `204` |
| GET | `/api/analizler/{id}/geri-bildirim` | Analizdeki oylar, yanlış nedenleri ve puan: `{"oylar": {"f1": "up"}, "nedenler": {"f2": {"neden", "aciklama"}}, "puan": {"yildiz", "yorum"} \| null}` |

`/api/saglik` ve `/api/hesap/kayit`, `/api/hesap/giris` dışındaki tüm uç noktalar giriş ister.
Analiz cevabı ortak veri biçimindedir (`docs/veri-bicimi.md`); `analysis_id` sunucu tarafından
benzersiz verilir.

**Saklama (`depo.py`):** Analizler Repository kalıbıyla `AnalizDeposu` üzerinden, `VeritabaniDeposu`
ile veritabanında saklanır; sunucu yeniden başlasa da kalır. Yüklenen kodun yalnızca uyarı çıkan
dosyalarının metni saklanır (düzeltilmiş dosyayı indirmek için).
Hata kodları (`detail` alanında Türkçe açıklama): `400` yanlış uzantı, boş dosya, kötü zip, geçersiz GitHub adresi ya da düzeltmesi olmayan uyarı; `401` giriş yapılmamış, yanlış şifre ya da süresi dolmuş token; `403` devre dışı hesap ya da admin yetkisi yok; `404` analiz / uyarı bulunamadı; `409` düzeltme dosyaya uygulanamadı ya da e-posta zaten kayıtlı; `413` dosya çok büyük; `422` geçersiz form bilgisi.

## PDF raporları (`rapor.py`)

fpdf2 ile sunucuda üretilir. Türkçe harfler için `fontlar/` içindeki DejaVu fontları kullanılır
(serbest lisans: `fontlar/LICENSE-DejaVu.txt`). Raporda: analiz bilgileri, sayılar, koku dağılımı,
uyarı tablosu (durum ve geri bildirim), okunamayan dosyalar, geliştiricinin yorumu ve isteğe bağlı
önce/sonra kod. Ölçüm sonuçları ölçümler sunucuya taşınınca eklenecek.

## Testler

```
pytest server/tests
```

Testler geçici bir SQLite veritabanı kullanır; geliştirme veritabanına dokunmaz (`tests/conftest.py`).

## Sonraki görevler

- Ölçümler: `measure/` CSV sonuçlarının sunucudan verilmesi
- Yayına alma (Görev 27): PostgreSQL ve `JWT_GIZLI_ANAHTAR` ortam değişkeni olarak verilir
