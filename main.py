from pathlib import Path
import re
import threading
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.progressbar import ProgressBar
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from github_sync_engine import run_folder_upload

ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")

ARABIC_FORMS: dict[str, tuple[str, str, str, str, bool]] = {
    "\u0627": ("\uFE8D", "\uFE8E", "\uFE8D", "\uFE8E", False),
    "\u0623": ("\uFE83", "\uFE84", "\uFE83", "\uFE84", False),
    "\u0625": ("\uFE87", "\uFE88", "\uFE87", "\uFE88", False),
    "\u0622": ("\uFE81", "\uFE82", "\uFE81", "\uFE82", False),
    "\u0624": ("\uFE85", "\uFE86", "\uFE85", "\uFE86", False),
    "\u0648": ("\uFEED", "\uFEEE", "\uFEED", "\uFEEE", False),
    "\u0629": ("\uFE93", "\uFE94", "\uFE93", "\uFE94", False),
    "\u062F": ("\uFEA9", "\uFEAA", "\uFEA9", "\uFEAA", False),
    "\u0630": ("\uFEAB", "\uFEAC", "\uFEAB", "\uFEAC", False),
    "\u0631": ("\uFEAD", "\uFEAE", "\uFEAD", "\uFEAE", False),
    "\u0632": ("\uFEAF", "\uFEB0", "\uFEAF", "\uFEB0", False),
    "\u0649": ("\uFEEF", "\uFEF0", "\uFEEF", "\uFEF0", False),
    "\u0621": ("\uFE80", "\uFE80", "\uFE80", "\uFE80", False),
    "\u0626": ("\uFE89", "\uFE8A", "\uFE8B", "\uFE8C", True),
    "\u0628": ("\uFE8F", "\uFE90", "\uFE91", "\uFE92", True),
    "\u062A": ("\uFE95", "\uFE96", "\uFE97", "\uFE98", True),
    "\u062B": ("\uFE99", "\uFE9A", "\uFE9B", "\uFE9C", True),
    "\u062C": ("\uFE9D", "\uFE9E", "\uFE9F", "\uFEA0", True),
    "\u062D": ("\uFEA1", "\uFEA2", "\uFEA3", "\uFEA4", True),
    "\u062E": ("\uFEA5", "\uFEA6", "\uFEA7", "\uFEA8", True),
    "\u0633": ("\uFEB1", "\uFEB2", "\uFEB3", "\uFEB4", True),
    "\u0634": ("\uFEB5", "\uFEB6", "\uFEB7", "\uFEB8", True),
    "\u0635": ("\uFEB9", "\uFEBA", "\uFEBB", "\uFEBC", True),
    "\u0636": ("\uFEBD", "\uFEBE", "\uFEBF", "\uFEC0", True),
    "\u0637": ("\uFEC1", "\uFEC2", "\uFEC3", "\uFEC4", True),
    "\u0638": ("\uFEC5", "\uFEC6", "\uFEC7", "\uFEC8", True),
    "\u0639": ("\uFEC9", "\uFECA", "\uFECB", "\uFECC", True),
    "\u063A": ("\uFECD", "\uFECE", "\uFECF", "\uFED0", True),
    "\u0641": ("\uFED1", "\uFED2", "\uFED3", "\uFED4", True),
    "\u0642": ("\uFED5", "\uFED6", "\uFED7", "\uFED8", True),
    "\u0643": ("\uFED9", "\uFEDA", "\uFEDB", "\uFEDC", True),
    "\u0644": ("\uFEDD", "\uFEDE", "\uFEDF", "\uFEE0", True),
    "\u0645": ("\uFEE1", "\uFEE2", "\uFEE3", "\uFEE4", True),
    "\u0646": ("\uFEE5", "\uFEE6", "\uFEE7", "\uFEE8", True),
    "\u0647": ("\uFEE9", "\uFEEA", "\uFEEB", "\uFEEC", True),
    "\u064A": ("\uFEF1", "\uFEF2", "\uFEF3", "\uFEF4", True),
}


def has_arabic(text: str) -> bool:
    return bool(ARABIC_CHAR_RE.search(text or ""))


def shape_arabic_for_kivy(text: str) -> str:
    """Shape connected Arabic letters and reverse Arabic runs for Kivy labels."""
    if not text or not has_arabic(text):
        return text

    n = len(text)
    shaped_chars: list[str] = []

    for i, ch in enumerate(text):
        if ch not in ARABIC_FORMS:
            shaped_chars.append(ch)
            continue

        iso, fin, ini, med, can_connect_next = ARABIC_FORMS[ch]
        prev_ch = text[i - 1] if i > 0 else ""
        next_ch = text[i + 1] if i + 1 < n else ""

        prev_connects = prev_ch in ARABIC_FORMS and ARABIC_FORMS[prev_ch][4]
        next_is_arabic = next_ch in ARABIC_FORMS

        if prev_connects and can_connect_next and next_is_arabic:
            shaped_chars.append(med)
        elif prev_connects and (not can_connect_next or not next_is_arabic):
            shaped_chars.append(fin)
        elif (not prev_connects) and can_connect_next and next_is_arabic:
            shaped_chars.append(ini)
        else:
            shaped_chars.append(iso)

    result: list[str] = []
    arabic_run: list[str] = []
    run_pattern = re.compile(r"[\u0600-\u06FF\uFE70-\uFEFF\s]")

    for ch in shaped_chars:
        if run_pattern.match(ch):
            arabic_run.append(ch)
        else:
            if arabic_run:
                result.append("".join(reversed(arabic_run)))
                arabic_run.clear()
            result.append(ch)

    if arabic_run:
        result.append("".join(reversed(arabic_run)))

    return "".join(result)


def find_arabic_font() -> str | None:
    """Return a path to a .ttf font supporting Arabic if found, else None."""
    base_dir = Path(__file__).resolve().parent
    candidates = [
        base_dir / "myfont.ttf",
        base_dir / "NotoNaskhArabic-Regular.ttf",
        base_dir / "Amiri-Regular.ttf",
        Path("/system/fonts/NotoNaskhArabic-Regular.ttf"),
        Path("/system/fonts/DroidSansArabic.ttf"),
    ]
    for path in candidates:
        if path.exists() and path.is_file() and path.suffix.lower() == ".ttf":
            return str(path)
    return None


def load_token_from_file(file_path_str: str) -> str:
    """Read a token safely from a local file without exposing or logging secrets."""
    cleaned = file_path_str.strip().strip('"').strip("'")
    if not cleaned:
        return ""
    secret_path = Path(cleaned)
    if not secret_path.exists() or not secret_path.is_file():
        return ""
    try:
        return secret_path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


class FolderPickerPopup(Popup):
    """Touch-friendly directory browser popup for selecting a local folder."""

    def __init__(self, start_path: str, on_select_callback, font_name: str | None = None, **kwargs):
        super().__init__(**kwargs)
        self.title = "Select Folder"
        self.size_hint = (0.94, 0.85)
        self.on_select_callback = on_select_callback
        self.font_name = font_name

        initial = Path(start_path.strip().strip('"').strip("'")) if start_path else Path("/storage/emulated/0")
        if initial.is_file():
            initial = initial.parent
        if not initial.exists() or not initial.is_dir():
            fallback = Path("/storage/emulated/0")
            initial = fallback if fallback.exists() and fallback.is_dir() else Path.home()

        self.current_dir = initial.resolve()

        root = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))

        self.path_label = Label(
            text=shape_arabic_for_kivy(str(self.current_dir)),
            font_size="12sp",
            size_hint_y=None,
            height=dp(38),
            halign="left",
            valign="middle",
        )
        if self.font_name and has_arabic(str(self.current_dir)):
            self.path_label.font_name = self.font_name
        self.path_label.bind(size=self.path_label.setter("text_size"))
        root.add_widget(self.path_label)

        nav_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        up_btn = Button(text=".. Up", size_hint_x=0.25)
        up_btn.bind(on_press=self._go_up)

        sd_btn = Button(text="0/ Root", size_hint_x=0.35)
        sd_btn.bind(on_press=lambda _btn: self._open_dir(Path("/storage/emulated/0")))

        docs_btn = Button(text="Documents", size_hint_x=0.40)
        docs_btn.bind(on_press=lambda _btn: self._open_dir(Path("/storage/emulated/0/Documents")))

        nav_row.add_widget(up_btn)
        nav_row.add_widget(sd_btn)
        nav_row.add_widget(docs_btn)
        root.add_widget(nav_row)

        scroll = ScrollView(size_hint_y=1)
        self.list_box = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(4),
            padding=[0, dp(2), 0, dp(2)],
        )
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        scroll.add_widget(self.list_box)
        root.add_widget(scroll)

        action_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        select_btn = Button(
            text="Select This Folder",
            bold=True,
            background_normal="",
            background_color=(0.16, 0.55, 0.35, 1),
        )
        select_btn.bind(on_press=self._confirm_selection)

        cancel_btn = Button(
            text="Cancel",
            size_hint_x=0.35,
            background_normal="",
            background_color=(0.35, 0.35, 0.38, 1),
        )
        cancel_btn.bind(on_press=self.dismiss)

        action_row.add_widget(select_btn)
        action_row.add_widget(cancel_btn)
        root.add_widget(action_row)

        self.content = root
        self._refresh_listing()

    def _go_up(self, *_args):
        parent = self.current_dir.parent
        if parent and parent != self.current_dir:
            self._open_dir(parent)

    def _open_dir(self, target: Path):
        resolved = target.resolve()
        if not resolved.exists() or not resolved.is_dir():
            self.path_label.text = f"Unavailable: {target}"
            return
        try:
            list(resolved.iterdir())
        except OSError as exc:
            self.path_label.text = f"Access denied ({resolved}): {exc}"
            return

        self.current_dir = resolved
        self._refresh_listing()

    def _refresh_listing(self):
        current_str = str(self.current_dir)
        self.path_label.text = shape_arabic_for_kivy(current_str)
        if self.font_name and has_arabic(current_str):
            self.path_label.font_name = self.font_name

        self.list_box.clear_widgets()

        try:
            subdirs = sorted(
                [p for p in self.current_dir.iterdir() if p.is_dir()],
                key=lambda p: p.name.lower(),
            )
        except OSError as exc:
            err_lbl = Label(
                text=f"Cannot list folder contents: {exc}",
                size_hint_y=None,
                height=dp(40),
            )
            self.list_box.add_widget(err_lbl)
            return

        if not subdirs:
            empty_lbl = Label(
                text="(No subfolders inside this directory)",
                size_hint_y=None,
                height=dp(36),
                color=(0.75, 0.80, 0.85, 1),
            )
            self.list_box.add_widget(empty_lbl)
            return

        for sub in subdirs:
            label_txt = f"[Folder] {shape_arabic_for_kivy(sub.name)}"
            btn = Button(
                text=label_txt,
                size_hint_y=None,
                height=dp(42),
                halign="left",
                valign="middle",
                padding=[dp(10), dp(4)],
            )
            if self.font_name and has_arabic(sub.name):
                btn.font_name = self.font_name
            btn.bind(size=btn.setter("text_size"))
            btn.bind(on_press=lambda _btn, folder_path=sub: self._open_dir(folder_path))
            self.list_box.add_widget(btn)

    def _confirm_selection(self, *_args):
        if callable(self.on_select_callback):
            self.on_select_callback(str(self.current_dir))
        self.dismiss()


class FolderUploaderLayout(BoxLayout):
    """Main touch-friendly Kivy UI for uploading/syncing folders to GitHub."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = dp(12)
        self.spacing = dp(8)
        self._is_running = False
        self.font_name = find_arabic_font()

        header = BoxLayout(size_hint_y=None, height=dp(44), orientation="vertical")
        title_lbl = Label(
            text="GitHub Folder Sync (Mr.T)",
            font_size="18sp",
            bold=True,
            halign="left",
            valign="middle",
        )
        title_lbl.bind(size=title_lbl.setter("text_size"))
        sub_lbl = Label(
            text="Designed and programmed by Mr.T • Skips unchanged files",
            font_size="12sp",
            color=(0.75, 0.85, 0.95, 1),
            halign="left",
            valign="middle",
        )
        sub_lbl.bind(size=sub_lbl.setter("text_size"))
        header.add_widget(title_lbl)
        header.add_widget(sub_lbl)
        self.add_widget(header)

        form_scroll = ScrollView(size_hint_y=None, height=dp(300))
        form_box = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(6),
            padding=[0, dp(2), 0, dp(2)],
        )
        form_box.bind(minimum_height=form_box.setter("height"))

        self.token_input = self._add_field(
            form_box,
            "GitHub Token (runtime input, not saved in code):",
            hint="Paste fine-grained token",
            password=True,
        )
        self.token_file_input = self._add_field(
            form_box,
            "Optional Local Token File Path (outside repo):",
            hint="e.g. /data/user/0/ru.iiec.pydroid3/files/gh_token.txt",
        )
        self.owner_input = self._add_field(
            form_box,
            "Repo Owner:",
            hint="GitHub username or organization",
        )
        self.repo_input = self._add_field(
            form_box,
            "Repo Name:",
            hint="e.g. Testing",
        )
        self.branch_input = self._add_field(
            form_box,
            "Branch:",
            text="main",
            hint="main",
        )

        folder_lbl = Label(
            text="Local Folder Path:",
            font_size="12sp",
            size_hint_y=None,
            height=dp(20),
            halign="left",
            valign="middle",
        )
        folder_lbl.bind(size=folder_lbl.setter("text_size"))
        form_box.add_widget(folder_lbl)

        folder_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        self.folder_input = TextInput(
            text="/storage/emulated/0/Documents/Pydroid 3",
            hint_text="/storage/emulated/0/Documents/...",
            multiline=False,
            padding=[dp(8), dp(8)],
        )
        self.pick_btn = Button(
            text="Pick Folder",
            size_hint_x=0.32,
            background_normal="",
            background_color=(0.20, 0.42, 0.72, 1),
        )
        self.pick_btn.bind(on_press=self.open_folder_picker)
        folder_row.add_widget(self.folder_input)
        folder_row.add_widget(self.pick_btn)
        form_box.add_widget(folder_row)

        self.prefix_input = self._add_field(
            form_box,
            "Target Subfolder in Repo (optional):",
            hint="Leave blank for repo root",
        )

        form_scroll.add_widget(form_box)
        self.add_widget(form_scroll)

        btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self.sync_btn = Button(
            text="Start Folder Sync",
            bold=True,
            background_normal="",
            background_color=(0.16, 0.55, 0.35, 1),
        )
        self.sync_btn.bind(on_press=self.start_sync)

        self.clear_btn = Button(
            text="Clear Log",
            size_hint_x=0.35,
            background_normal="",
            background_color=(0.30, 0.33, 0.38, 1),
        )
        self.clear_btn.bind(on_press=self.clear_log)

        btn_row.add_widget(self.sync_btn)
        btn_row.add_widget(self.clear_btn)
        self.add_widget(btn_row)

        self.progress_bar = ProgressBar(max=100, value=0, size_hint_y=None, height=dp(18))
        self.add_widget(self.progress_bar)

        self.status_label = Label(
            text="Status: Idle (0 / 0) | Created: 0 | Updated: 0 | Skipped: 0 | Failed: 0",
            font_size="12sp",
            size_hint_y=None,
            height=dp(44),
            halign="left",
            valign="middle",
        )
        self.status_label.bind(size=self.status_label.setter("text_size"))
        self.add_widget(self.status_label)

        log_scroll = ScrollView(size_hint_y=1)
        self.log_label = Label(
            text="Ready. Pick a folder or enter credentials, then tap Start Folder Sync.",
            font_size="12sp",
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        self.log_label.bind(
            width=lambda instance, value: setattr(instance, "text_size", (value, None)),
            texture_size=lambda instance, value: setattr(instance, "height", max(value[1] + dp(12), dp(120))),
        )
        log_scroll.add_widget(self.log_label)
        self.add_widget(log_scroll)

    def _set_display_text(self, label_widget: Label, raw_text: str):
        label_widget.text = shape_arabic_for_kivy(raw_text)
        if self.font_name and has_arabic(raw_text):
            label_widget.font_name = self.font_name

    def open_folder_picker(self, *_args):
        if self._is_running:
            return
        popup = FolderPickerPopup(
            start_path=self.folder_input.text,
            on_select_callback=self._on_folder_picked,
            font_name=self.font_name,
        )
        popup.open()

    def _on_folder_picked(self, selected_path: str):
        self.folder_input.text = selected_path

    def _add_field(
        self,
        parent: BoxLayout,
        label_text: str,
        text: str = "",
        hint: str = "",
        password: bool = False,
    ) -> TextInput:
        lbl = Label(
            text=label_text,
            font_size="12sp",
            size_hint_y=None,
            height=dp(20),
            halign="left",
            valign="middle",
        )
        lbl.bind(size=lbl.setter("text_size"))
        parent.add_widget(lbl)

        inp = TextInput(
            text=text,
            hint_text=hint,
            password=password,
            multiline=False,
            size_hint_y=None,
            height=dp(38),
            padding=[dp(8), dp(8)],
        )
        parent.add_widget(inp)
        return inp

    def clear_log(self, *_args):
        if self._is_running:
            return
        self.progress_bar.value = 0
        self._set_display_text(self.log_label, "Log cleared.")
        self._set_display_text(
            self.status_label,
            "Status: Idle (0 / 0) | Created: 0 | Updated: 0 | Skipped: 0 | Failed: 0",
        )

    def start_sync(self, *_args):
        if self._is_running:
            return

        token = self.token_input.text.strip() or load_token_from_file(self.token_file_input.text)
        owner = self.owner_input.text.strip()
        repo = self.repo_input.text.strip()
        branch = self.branch_input.text.strip() or "main"
        folder = self.folder_input.text.strip()
        prefix = self.prefix_input.text.strip()

        self._is_running = True
        self.sync_btn.disabled = True
        self.sync_btn.text = "Syncing..."
        self.pick_btn.disabled = True
        self.progress_bar.value = 0
        self._set_display_text(self.log_label, "Starting folder scan and sync...")

        worker = threading.Thread(
            target=self._run_worker,
            args=(folder, owner, repo, token, branch, prefix),
            daemon=True,
        )
        worker.start()

    def _run_worker(
        self,
        folder: str,
        owner: str,
        repo: str,
        token: str,
        branch: str,
        prefix: str,
    ):
        def handle_progress(current: int, total: int, line: str):
            Clock.schedule_once(lambda _dt: self._on_ui_progress(current, total, line), 0)

        report = run_folder_upload(
            local_folder=folder,
            owner=owner,
            repo=repo,
            token=token,
            branch=branch,
            remote_prefix=prefix,
            on_progress=handle_progress,
        )
        Clock.schedule_once(lambda _dt: self._on_ui_complete(report), 0)

    def _on_ui_progress(self, current: int, total: int, line: str):
        if total > 0:
            self.progress_bar.max = total
            self.progress_bar.value = current
        self._set_display_text(
            self.status_label,
            f"Status: Running ({current} / {total}) | Checking & syncing files...",
        )
        shaped_line = shape_arabic_for_kivy(line)
        if self.font_name and has_arabic(line):
            self.log_label.font_name = self.font_name
        if self.log_label.text in ("Starting folder scan and sync...", "Log cleared."):
            self.log_label.text = shaped_line
        else:
            self.log_label.text = f"{self.log_label.text}\n{shaped_line}"

    def _on_ui_complete(self, report: dict):
        counts = report.get("counts", {})
        logs = report.get("logs", [])

        c_val = counts.get("created", 0)
        u_val = counts.get("updated", 0)
        s_val = counts.get("skipped", 0)
        f_val = counts.get("failed", 0)
        total_processed = c_val + u_val + s_val + f_val

        self.progress_bar.max = max(total_processed, 1)
        self.progress_bar.value = total_processed
        self._set_display_text(
            self.status_label,
            f"Status: Done ({total_processed}) | Created: {c_val} | "
            f"Updated: {u_val} | Skipped: {s_val} | Failed: {f_val}",
        )
        if logs and self.log_label.text == "Starting folder scan and sync...":
            full_log = "\n".join(str(x) for x in logs)
            self._set_display_text(self.log_label, full_log)

        self._is_running = False
        self.sync_btn.disabled = False
        self.sync_btn.text = "Start Folder Sync"
        self.pick_btn.disabled = False


class GitHubFolderSyncApp(App):
    title = "GitHub Folder Sync"

    def build(self):
        Window.clearcolor = (0.10, 0.12, 0.16, 1)
        return FolderUploaderLayout()


if __name__ == "__main__":
    GitHubFolderSyncApp().run()

# Designed and programmed by Mr.T
