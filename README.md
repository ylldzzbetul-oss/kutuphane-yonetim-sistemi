# Kütüphane Yönetim Sistemi

Python Flask ve SQLite ile hazırlanmış, mobil uyumlu bir kütüphane yönetim paneli.

## Özellikler
- Dashboard: kitap, stok, üye ve ödünç istatistikleri
- Kitap ekleme, listeleme, arama ve silme
- Üye ekleme, listeleme ve silme
- 14 günlük ödünç verme ve iade alma
- Geciken iadeleri takip etme
- Kategori ve envanter raporu
- SQLite veritabanı (ilk çalıştırmada otomatik oluşur)

## Bilgisayarda çalıştırma
1. ZIP dosyasını çıkar.
2. Proje klasöründe terminal aç.
3. `pip install -r requirements.txt`
4. `python app.py`
5. Tarayıcıda `http://127.0.0.1:5000` adresini aç.

## Replit'te çalıştırma
1. Replit'te yeni bir **Python** projesi oluştur.
2. ZIP içindeki dosyaları projeye yükle (app.py, requirements.txt, templates ve static klasörleri).
3. Shell/Console bölümünde `pip install -r requirements.txt` çalıştır.
4. `python app.py` komutunu çalıştır. Replit'in verdiği web önizleme bağlantısından aç.

## Not
Bu sürüm ders projesi için çalışan bir başlangıç uygulamasıdır. Örnek kayıtlar içerir; gerçek kullanıcı verileriyle yayınlamadan önce yönetici girişi, parola güvenliği, yedekleme ve dağıtım ayarları eklenmelidir.
