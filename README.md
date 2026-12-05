# GitHub Folder Sync (Mr.T)

Designed and programmed by Mr.T

## Included Files
- `main.py` — Kivy mobile UI with folder picker, background sync worker, Arabic shaping/font support, and runtime/local-file token loading.
- `github_sync_engine.py` — GitHub Contents API folder sync engine with Git blob SHA change detection.
- `buildozer.spec` — Buildozer Android packaging configuration.
- `.gitignore` — Ignores local build artifacts and secret files.
- `.github/workflows/build-apk.yml` — GitHub Actions workflow to build the debug APK in the cloud.

## Setup Before Building APK
1. Place your `myfont.ttf` file in the root folder next to `main.py` and `github_sync_engine.py`.
2. Never commit tokens or secret files to the repository.
3. Push to the `main` branch or run the workflow manually in GitHub Actions to download the `GitHubFolderSync-APK` artifact.
