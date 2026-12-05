# GitSync Cloud Studio (`v1.2.0`)

A lightweight, touch-friendly Android & Python Kivy multi-cloud folder synchronization utility supporting **GitHub**, **Google Drive**, and **Microsoft OneDrive** with differential hash verification—uploading only new or modified files while skipping unchanged files.

*Designed and programmed by Mr.T*

---

## Features

- **Multi-Cloud Support:**
  - **GitHub (`github_sync_engine.py`):** Differential **Git Blob SHA-1** verification against remote branch trees, supporting custom branches and target subfolders.
  - **Google Drive (`gdrive_sync_engine.py`):** Differential **MD5 checksum** verification (`md5Checksum`), **2 MiB resumable chunked uploads** for low-RAM Android devices, slash-separated folder paths or shared folder IDs (`id:<FOLDER_ID>`), and automatic OAuth2 token renewal.
  - **Microsoft OneDrive (`onedrive_sync_engine.py`):** Differential **QuickXorHash**, **SHA-256**, and **SHA-1** verification supporting both **Personal OneDrive** (`common` / `consumers`) and **School/Work OneDrive** (`organizations` / tenant ID), with 320 KiB-aligned upload sessions for files larger than 4 MiB.
- **Modern Dark UI & Arabic RTL Support (`main.py`):** Elevated card-based Kivy interface with live progress telemetry, four-metric counters (**Created**, **Updated**, **Skipped**, **Failed**), touch-friendly file/folder browser, and built-in contextual Arabic letter shaping (`shape_arabic_for_kivy`).
- **Android Storage Permission Helper (`android_permissions.py`):** Automatically handles Android 11+ **All files access** (`MANAGE_EXTERNAL_STORAGE`) and legacy runtime storage permissions.
- **Security-First Architecture (`sync_security.py`):** Zero hardcoded secrets, runtime token or external credential file loading, automatic exclusion of `.env` / token / key files during folder scans, path traversal protection, and automatic log redaction.

---

## Quick Start (Pydroid 3 / Desktop Python)

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *(On **Pydroid 3**, Kivy is pre-installed; install `requests` via the Pip menu.)*
2. Run the app:
   ```bash
   python main.py
   ```
3. Choose **GitHub**, **Google Drive**, or **OneDrive**, paste your runtime token (or select an external token/JSON file stored outside the synced folder), pick your local folder, and tap **Sync**.

---

## Project Structure

```text
GitSync_Cloud_Studio_v1.2.0_MrT/
├── main.py                    # Multi-cloud Kivy front end & Arabic RTL shaper
├── github_sync_engine.py      # Differential GitHub REST API sync backend
├── gdrive_sync_engine.py      # Differential Google Drive API v3 sync backend
├── onedrive_sync_engine.py    # Differential Microsoft Graph OneDrive backend
├── sync_security.py           # Input sanitization, secret loader & log redactor
├── android_permissions.py     # Android 11+ & legacy storage permission helper
├── requirements.txt           # Python package dependencies
├── buildozer.spec             # Android APK packaging configuration (v1.2.0)
├── assets/
│   └── icon.png               # Application launcher & presplash icon
├── .gitignore                 # Excludes secrets, tokens, cache & build artifacts
├── README.md                  # Repository overview
└── GITHUB_PUBLISH_GUIDE.md    # Step-by-step GitHub publishing & security guide
```

---

*Designed and programmed by Mr.T*
