# LIMORIDE Mobile (Flutter): Kliente + Driver

Dua aplikasi native (Android + iOS) yang memakai API Django (`/api/v1/`, Django REST Framework).

| Folder | Isi |
|---|---|
| `limoride_core/` | Kode bersama: koneksi API, tema warna LIMORIDE, peta (OpenStreetMap + rute OSRM), chat, kansela, notifikasi Firebase, nada dering |
| `limoride_kliente/` | App **LIMORIDE** (klien): daftar/masuk dengan kode email, peta driver online, *Buka Otomátiku*, *Driver Besik*, tandai/hapus tujuan, tarif, bokin, lacak order (hitung mundur 2 menit), chat, riwayat |
| `limoride_driver/` | App **LIMORIDE Driver**: login email+password, Online/Offline (GPS jalan terus di background), order masuk layar penuh + berdering, Simu/Rejeita, perjalanan (Pasajeiru sa'e → Remata), navigasi Google Maps, chat, depozitu |

Peta memakai OpenStreetMap, jadi **tidak perlu API key Google Maps**.

---

## 1. Instal (sekali saja)

1. **Flutter SDK** (stable): https://docs.flutter.dev/get-started/install/windows/mobile
   Ekstrak misalnya ke `C:\src\flutter`, lalu tambahkan `C:\src\flutter\bin` ke PATH.
2. **Android Studio**: https://developer.android.com/studio
   Buka *More Actions → SDK Manager*, lalu instal *Android SDK*, *Command-line Tools*, dan *Platform-Tools*.
3. Di terminal:
   ```
   flutter doctor
   flutter doctor --android-licenses
   ```
   Semua baris Android harus ✔.
4. **iOS** hanya bisa di **Mac + Xcode**, dan butuh akun *Apple Developer* ($99/tahun) untuk menerbitkan aplikasi.

## 2. Siapkan proyek (sekali saja)

```
cd mobile
powershell -ExecutionPolicy Bypass -File .\siapkan.ps1      # Windows
bash siapkan.sh                                              # Mac / Linux
```
Skrip ini menjalankan `flutter create` untuk folder android/ios. File LIMORIDE yang sudah ada tidak diganti. Skrip juga mengatur minSdk 23, menjalankan `pub get`, dan memasang ikon logo LIMORIDE.

## 3. Firebase (notifikasi seperti WhatsApp)

1. Buka https://console.firebase.google.com → **Add project** → `limoride`.
2. Instal CLI (sekali):
   ```
   npm install -g firebase-tools
   firebase login
   dart pub global activate flutterfire_cli
   ```
3. Di **setiap** app:
   ```
   cd mobile/limoride_kliente
   flutterfire configure --project=<id-project-firebase> --platforms=android,ios
   cd ../limoride_driver
   flutterfire configure --project=<id-project-firebase> --platforms=android,ios
   ```
   Perintah ini mengganti `lib/firebase_options.dart` dan membuat `google-services.json`. File-file itu tidak masuk git, karena repo Limoride publik.
4. **Server** (agar Django bisa mengirim notifikasi):
   Firebase console → ⚙ *Project settings* → **Service accounts** → **Generate new private key**.
   Upload file JSON itu ke PythonAnywhere, misalnya `/home/tulahau/tulahau/firebase-service-account.json` (**rahasia, jangan dikirim ke git atau chat**), lalu tambahkan ke `~/tulahau/.env`:
   ```
   FCM_PROJECT_ID=<id-project-firebase>
   FCM_KREDENSIAL=/home/tulahau/tulahau/firebase-service-account.json
   ```
   Lalu **Reload** web app.
5. **iOS saja** (di Xcode, `ios/Runner.xcworkspace`):
   - *Signing & Capabilities* → **+ Push Notifications** dan **+ Background Modes** (centang *Remote notifications*; untuk Driver juga *Location updates*).
   - Seret file `ios/Runner/pedidu.wav` ke grup **Runner** (centang *Copy items if needed* + target Runner), supaya nada order berbunyi di iPhone.
   - Firebase console → Project settings → **Cloud Messaging** → upload **APNs Authentication Key** (.p8) dari akun Apple Developer.

Tanpa Firebase, aplikasi **tetap jalan** (order dan status lewat polling setiap 3 detik), tetapi notifikasi saat aplikasi ditutup tidak masuk.

## 4. Jalankan & build

HP Android dengan *USB debugging* aktif, atau emulator:
```
cd mobile/limoride_kliente
flutter run                         # coba di HP
flutter build apk --release         # APK siap dibagikan: build/app/outputs/flutter-apk/app-release.apk
flutter build appbundle --release   # untuk Google Play Store
```
Lakukan hal yang sama di `mobile/limoride_driver`.

Server default: `https://tulahau.pythonanywhere.com/api/v1/`. Untuk server lain (misalnya laptop di jaringan yang sama):
```
flutter run --dart-define=API_URL=http://192.168.1.10:8000/api/v1/
```

iOS (Mac): `flutter build ipa --release`, lalu upload lewat Xcode atau Transporter ke App Store Connect / TestFlight.

## 5. Bahasa (4 bahasa, sama dengan web)

Teks aplikasi diambil dari kamus web `Main/disionariu.py` (Tetun, Indonesia, English, Português). Kamusnya juga disalin ke dalam aplikasi, jadi tetap tampil tanpa internet.
Kalau kamus di web berubah, jalankan lalu build ulang APK:
```
python manage.py eksporta_lian
```

## 6. Cara kerja (ringkas)

- **Klien**: buka app → modal *"Driver besik liu hetan ona!"* muncul otomatis → **Tandai fatin & Bokin** → sentuh tujuan di peta (atau cari nama tempat) → tarif → **Haruka Bokin**.
  - Driver punya **2 menit** untuk menerima. Kalau tidak, sistem membatalkan dan mengalihkan ke driver terdekat berikutnya secara otomatis.
  - Setelah naik, titik klien **bergerak bersama kendaraan** ke tujuan.
- **Driver**: geser **ONLINE**. GPS dikirim setiap 5 detik, termasuk saat app di background (ada notifikasi "LIMORIDE Driver online").
  - Order masuk → layar penuh **berdering** + notifikasi kanal "Pedidu foun" (nada `pedidu.wav`, getar panjang) walaupun app ditutup.
  - Alurnya: **SIMU** → *Pasajeiru sa'e ona* → *Remata viajen*. Potongan aplikasi otomatis diambil dari depozitu.

## 7. Endpoint API (`/api/v1/`, header `Authorization: Token <token>`, `X-Lian: tet|id|en|pt`)

| Metode | Endpoint | Untuk |
|---|---|---|
| GET | `auth/nasaun/` | daftar kode telepon negara |
| POST | `auth/kliente/rejistu/` | `{naran_kompletu, email, nasaun, numeru_telefone}` → kode ke email |
| POST | `auth/kliente/tama/` | `{email}` → kode ke email |
| POST | `auth/kliente/haruka-fali/` | kirim ulang kode |
| POST | `auth/kliente/konfirma/` | `{email, kodigu}` → `{token}` |
| POST | `auth/driver/login/` | `{email, password}` → `{token}` |
| POST | `auth/troka-password/` | `{password_tuan, password_foun}` |
| POST | `auth/logout/` | `{device}` (token FCM) |
| GET | `ime/` | profil + bintang (+ saldo/status driver) |
| POST/DELETE | `device/` | `{token, platforma}` token FCM |
| GET | `kliente/driver/?lat=&lng=&jenis=` | driver online yang bisa dibokin, urut jarak |
| POST | `kliente/estimasaun/` | km + tarif sebelum bokin |
| POST | `kliente/bokin/` | bokin (`driver` kosong = otomatis driver terdekat) |
| GET | `pedidu/`, `pedidu/<id>/` | daftar / detail (posisi driver live, `resta`, `pedidu_foun`) |
| POST | `pedidu/<id>/kansela/` | `{razaun, deskrisaun}` |
| GET/POST | `pedidu/<id>/chat/` | chat (teks JSON / foto multipart) |
| GET | `razaun-kansela/` | alasan kansela sesuai role |
| POST | `driver/lokasaun/` | `{lat, lng}` |
| POST | `driver/status/` | `{status, deskrisaun_halangan}` |
| GET | `driver/pedidu/` | order baru + perjalanan aktif |
| POST | `driver/pedidu/<id>/simu|rejeita|kaer|remata|multa-lunas/` | aksi driver |
| GET | `driver/depozitu/` | saldo + transaksi |

Format error selalu: `{"erro": "pesan", "kodigu": "kode"}`.
