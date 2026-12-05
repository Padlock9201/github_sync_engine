# Complete Guide: How to Publish **GitSync Cloud Studio (`v1.2.0`)** on GitHub

*Prepared for **Mr.T** — Covers Security Pre-Checks, Web/Mobile Upload, Git CLI Upload on Windows 10, Token Setup, and Releases.*

---

## Part 1: Pre-Publish Security & Quality Checklist

Before uploading any code to GitHub (especially a **Public** repository), verify these four rules:

1. **Never place personal tokens inside the project folder:**
   - Keep `gh_token.txt`, `gdrive_token.json`, `onedrive_token.json`, or `.env` in a separate private directory (for example, `/data/user/0/ru.iiec.pydroid3/files/` on Android or `C:\Users\<You>\Secrets\` on Windows).
   - Even though `.gitignore` and `sync_security.py` block common secret filenames, keeping credential files completely outside the repository folder eliminates any risk of accidental upload.
2. **Verify no hardcoded secrets exist in source files:**
   - All six Python files (`main.py`, `github_sync_engine.py`, `gdrive_sync_engine.py`, `onedrive_sync_engine.py`, `sync_security.py`, `android_permissions.py`) have been audited and contain **zero** hardcoded tokens, passwords, or private API keys.
3. **Include `.gitignore` in the repository root:**
   - Ensure the hidden `.gitignore` file from this ZIP is uploaded to the root of your GitHub repository so `__pycache__/`, `.buildozer/`, `bin/`, and `*token*` files are ignored automatically.
4. **Choose Public vs. Private Repository Visibility:**
   - **Public:** Anyone can view and clone your code (great for showcasing your portfolio and using free unlimited GitHub Actions minutes).
   - **Private:** Only you (and collaborators you invite) can view the repository.

---

## Part 2: Generate a Secure GitHub Fine-Grained Personal Access Token

You need a GitHub token both to push code via Git CLI (or GitHub Desktop) and to use the **GitHub** tab inside **GitSync Cloud Studio**.

1. Sign in to [GitHub](https://github.com) and open **Settings** (tap your profile picture in the top-right corner -> **Settings**).
2. Scroll down the left sidebar and select **Developer settings**.
3. Click **Personal access tokens** -> **Fine-grained tokens** -> **Generate new token**.
4. Configure the token:
   - **Token name:** `GitSync-Studio-Token`
   - **Expiration:** Choose `30 days` or `90 days` (recommended for security).
   - **Repository access:** Select **Only select repositories** and choose your target repository (or create the repository first in Part 3, then generate the token).
   - **Permissions -> Repository permissions:**
     - **Contents:** `Read and write` *(required to create/update files and commits)*.
     - **Metadata:** `Read-only` *(selected automatically)*.
5. Click **Generate token** and **copy it immediately** (GitHub only displays it once). Store it in a safe password manager or an external token file outside your project folder.

---

## Part 3: Create the Repository on GitHub

1. Go to [https://github.com/new](https://github.com/new) (or tap the **`+`** icon in the top-right corner of GitHub -> **New repository**).
2. Fill in the repository details:
   - **Repository name:** `GitSync-Cloud-Studio` *(or your preferred name without spaces)*.
   - **Description:** `Multi-cloud differential folder sync utility for GitHub, Google Drive, and OneDrive (Kivy / Android / Python).`
   - **Visibility:** Select **Public** or **Private**.
   - **Initialize this repository with:** Leave **Add a README file**, **Add .gitignore**, and **Choose a license** **unchecked** (because this ZIP already contains `README.md` and `.gitignore`, keeping the initial commit conflict-free).
3. Click **Create repository**.

---

## Part 4: Publish Your Files (Choose Method A or Method B)

### Method A: Upload Directly via Web Browser (Works on Android & Windows — No Git Required)

1. Extract `GitSync_Cloud_Studio_v1.2.0_MrT.zip` into a clean folder on your phone or PC.
2. On your newly created empty GitHub repository page, click the link **"uploading an existing file"**.
3. Select all files from the extracted folder:
   - `main.py`
   - `github_sync_engine.py`
   - `gdrive_sync_engine.py`
   - `onedrive_sync_engine.py`
   - `sync_security.py`
   - `android_permissions.py`
   - `requirements.txt`
   - `buildozer.spec`
   - `README.md`
   - `GITHUB_PUBLISH_GUIDE.md`
   - `.gitignore` *(Note: on Android/Windows file pickers, enable "Show hidden files" if `.gitignore` is hidden)*
4. Scroll down to **Commit changes**:
   - **Commit message:** `Initial release: GitSync Cloud Studio v1.2.0`
   - Select **Commit directly to the `main` branch**.
   - Click **Commit changes**.
5. **Upload the `assets/icon.png` subfolder:**
   - GitHub's web uploader preserves subfolders if you drag-and-drop the `assets` folder on a PC, OR on mobile:
   - Click **Add file** -> **Create new file**.
   - In the file name box, type `assets/icon.png` (typing `/` automatically creates the `assets` folder), or upload `icon.png` inside `assets/`.

---

### Method B: Publish via Git Command Line (Windows 10 / Termux)

1. Extract `GitSync_Cloud_Studio_v1.2.0_MrT.zip` to a local folder (for example, `E:\Python TEST\GitSync-Cloud-Studio`).
2. Open **Command Prompt** or **PowerShell** inside that folder and run:
   ```bash
   git init
   git branch -M main
   git status
   ```
   *Check the `git status` output carefully to confirm no token or `.env` files are listed.*
3. Stage and commit all project files:
   ```bash
   git add .
   git commit -m "Initial release: GitSync Cloud Studio v1.2.0"
   ```
4. Link your GitHub repository and push (replace `<YOUR_USERNAME>` and `<REPO_NAME>`):
   ```bash
   git remote add origin https://github.com/<YOUR_USERNAME>/<REPO_NAME>.git
   git push -u origin main
   ```
   - When prompted for a password, paste your **Fine-Grained Personal Access Token** (not your GitHub account password).

---

### Method C: Self-Sync Future Updates Using GitSync Cloud Studio Itself!

Once your repository exists on GitHub:
1. Open **GitSync Cloud Studio** (`main.py`).
2. Select the **GitHub** tab.
3. Paste your Fine-Grained Token (or select your external token file).
4. Enter your **Repo Owner**, **Repository Name**, and Branch (`main`).
5. Pick your local `GitSync_Cloud_Studio_v1.2.0_MrT` folder and tap **Sync to GitHub**.
6. Only modified files will be uploaded automatically via Git Blob SHA-1 comparison!

---

## Part 5: Create a GitHub Release (`v1.2.0`)

Creating a Release bookmarks your stable `v1.2.0` version and lets users download packaged ZIP or APK files cleanly:

1. Open your repository page on GitHub and click **Releases** (on the right sidebar) -> **Create a new release**.
2. Click **Choose a tag**, type `v1.2.0`, and click **Create new tag: v1.2.0 on publish**.
3. Set **Release title** to `GitSync Cloud Studio v1.2.0`.
4. Add release notes summarizing the multi-cloud differential sync engines (GitHub, Google Drive, OneDrive) and security hardening.
5. *(Optional)* Attach `GitSync_Cloud_Studio_v1.2.0_MrT.zip` (or a compiled `.apk`) under **Attach binaries by dropping them here or selecting them**.
6. Click **Publish release**.

---

## Part 6: Post-Publish Security & Maintenance Best Practices

- **Enable Secret Scanning & Push Protection:** In your repository's **Settings** -> **Code security and analysis**, enable **Secret scanning** and **Push protection** so GitHub automatically blocks any accidental commit containing a token.
- **Rotate Tokens Periodically:** Regenerate your Fine-Grained Personal Access Token every 60–90 days and revoke old tokens in **Developer settings**.
- **Keep Dependencies Updated:** Periodically review `requests` and `kivy` versions in `requirements.txt` for security patches.

---

*Designed and programmed by Mr.T*
