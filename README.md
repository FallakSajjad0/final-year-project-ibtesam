# AI-Powered RG Garments Shopping Application

A production-ready, database-backed e-commerce & AI garment recommendation platform built with **Python Flask**, **Supabase PostgreSQL (free tier) / SQLAlchemy**, **TF-IDF recommendations**, **Bootstrap 5**, and **Flutter (Android)**.

All data (products, categories, images, user accounts, shopping cart, orders, stock levels, and analytics) is stored and served live from the database—no dummy or hardcoded data.

## Project Structure

- `backend/` — Flask REST API, TF-IDF + attribute recommendation engine, Fashion Assistant, and Bootstrap 5 Admin Web Panel.
- `mobile_app/` — Flutter Android customer application.
- `docker-compose.yml` — Gunicorn Flask API connected to Supabase PostgreSQL (no local database container).

## Supabase Free-Tier Setup

1. Create a free project at [supabase.com](https://supabase.com). 
2. In **Project Settings → Database**, copy the Direct (or Session/Transaction Pooler) connection string and set `DATABASE_URL` in `backend/.env`.
3. In **Project Settings → API / API Keys**, copy the Project URL and publishable/anon key into `SUPABASE_URL` and `SUPABASE_ANON_KEY`.
4. Tables and the admin account are created automatically on first start.

## Quick Start (Backend + Admin Panel)

### Option A: Docker (Gunicorn + Supabase)
```bash
docker compose up --build -d
```
- Admin Panel: `http://localhost:5000/admin`
- API Health Check: `http://localhost:5000/api/health`

### Option B: Local Python Virtual Environment
```powershell
cd backend
.\.venv\Scripts\python.exe wsgi.py
```
Optionally populate starter categories and sample products (idempotent):
```powershell
cd backend
.\.venv\Scripts\python.exe seed.py
```
- Admin Panel: `http://127.0.0.1:5000/admin`
- Default Admin (configured via `.env`): `admin@smartgarments.com` / `ChangeMe123!` (change immediately in `.env`).

## Running Automated Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

## Building / Running the Flutter Android App
1. Ensure Android SDK / Flutter dependencies are fetched:
   ```powershell
   cd mobile_app
   flutter pub get
   ```
2. Run on Android Emulator (connects to `http://10.0.2.2:5000` by default):
   ```powershell
   flutter run
   ```
3. Build release APK pointing to your deployed server:
   ```powershell
   flutter build apk --release --dart-define=API_BASE_URL=https://your-deployed-api.com
   ```
4. Build an APK for a **physical phone on the same Wi-Fi** (replace the IP with your PC's local IP, e.g. `192.168.1.13`):
   ```powershell
   flutter build apk --release --dart-define=API_BASE_URL=http://192.168.1.13:5000
   ```
   Copy `mobile_app\build\app\outputs\flutter-apk\app-release.apk` to your phone, enable **Install unknown apps**, install it, and make sure `python wsgi.py` is running on your PC (bound to `0.0.0.0:5000`) while the phone is on the same Wi-Fi.
   - Android build prerequisites: JDK 17, Android SDK Platform 36 / Build-Tools 35, CMake 3.22.1, and NDK `27.0.12077973` (NDK r27c). `android/local.properties` must point `flutter.sdk` to the **same Flutter SDK** as your `flutter` CLI.

## Web Admin vs Mobile Customer App
- **Web** (`http://<PC-IP>:5000/` or `/admin`): Admin console only.
- **Android app**: Customer storefront only (browse, cart, checkout, orders, AI stylist).

To point the Android app at your laptop over a mobile hotspot, rebuild with your laptop's current Wi-Fi IP:
```powershell
cd mobile_app
flutter build apk --release --dart-define=API_BASE_URL=http://<PC-IP>:5000
```
Then uninstall the old APK on the phone and install the new one from `mobile_app\build\app\outputs\flutter-apk\app-release.apk`.
