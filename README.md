# GitHub Folder Sync

**GitHub Folder Sync** is a lightweight, touch-friendly Android application built with Python and Kivy that synchronizes local directories directly to a GitHub repository. Designed for mobile workflows, it uses the GitHub Contents API with Git blob SHA verification to upload only new or modified files, includes full Arabic text shaping and font support, and builds automatically via GitHub Actions.

---

## Features

- **Smart Differential Sync:** Computes local Git blob SHA-1 hashes (`blob <size>\0<content>`) and compares them against remote repository files, skipping unchanged files to save bandwidth and API calls.
- **Touch-Friendly Directory Browser:** Built-in folder picker popup with quick-jump shortcuts (`0/ Root`, `Documents`, `.. Up`) tailored for Android storage navigation.
- **Arabic & Bilingual UI Support:** Bundles custom `.ttf` typography (`myfont.ttf`) alongside a built-in pure-Python Arabic presentation-form shaper for clean, connected right-to-left folder and file names without external C-extension dependencies.
- **Security-First Token Handling:** Never stores credentials in source code or repository files. Supports runtime paste input or reading a fine-grained Personal Access Token from a private local file outside the repository.
- **Non-Blocking Background Engine:** Runs directory scanning, hashing, and API uploads on a background worker thread with live progress bar updates and detailed per-file status logs (`Created`, `Updated`, `Skipped`, `Failed`).
- **Automated Cloud APK Builds:** Includes a complete Buildozer configuration and GitHub Actions CI pipeline to compile and package Android APKs automatically.

---

## Project Structure

```text
github_sync_engine/
├── .github/
│   └── workflows/
│       └── build-apk.yml       # GitHub Actions workflow for automated APK builds
├── .gitignore                  # Excludes build artifacts, caches, and token files
├── buildozer.spec              # Buildozer Android packaging configuration
├── github_sync_engine.py       # Core GitHub Contents API & Git SHA sync engine
├── main.py                     # Kivy mobile UI, folder picker, and Arabic shaper
├── myfont.ttf                  # Bundled TrueType font supporting Arabic glyphs
└── README.md                   # Project documentation
```

---

## Security & Token Setup

For maximum security, **never commit your GitHub token** to this repository.

1. Generate a **Fine-Grained Personal Access Token** on GitHub with **Contents: Read and write** permission scoped only to your target repository.
2. Store the token securely in a password manager (such as Bitwarden).
3. When using the app on Android, either:
   - Paste the token directly into the **GitHub Token** password field at runtime, **or**
   - Save it in a private file outside your synced folders (e.g., `/data/user/0/ru.iiec.pydroid3/files/gh_token.txt`) and provide that path in the app.

---

## Running Locally (Android / Pydroid 3)

1. Install **Pydroid 3** on your Android device.
2. Ensure `requests` and `kivy` are installed via Pydroid's Pip manager.
3. Place `main.py`, `github_sync_engine.py`, and `myfont.ttf` in the same directory.
4. Open `main.py` in Pydroid 3 and tap **Run**.

---

## Building the Android APK (GitHub Actions)

This repository is pre-configured to build a debug or signed release APK automatically on Ubuntu runners:

1. Push changes to the `main` branch or open the **Actions** tab on GitHub and run **Build APK** manually via `workflow_dispatch`.
2. *(Optional)* To produce a signed release APK instead of a debug build, add `KEYSTORE_BASE64` and `KEYSTORE_PASSWORD` under **Settings → Secrets and variables → Actions**.
3. Once the workflow completes, download the compiled `.apk` from the **Artifacts** section of the workflow run.

---

## Author

Designed and programmed by **Mr.T**.
