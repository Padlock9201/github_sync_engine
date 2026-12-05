# =============================================================================
# main.py - Modern Multi-Cloud Kivy Front End (GitHub, Google Drive, OneDrive)
# Designed and programmed by Mr.T
# =============================================================================

import json
from pathlib import Path
import re
import threading

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from android_permissions import has_storage_permission, request_storage_permission
from gdrive_sync_engine import run_gdrive_upload
from github_sync_engine import run_folder_upload
from onedrive_sync_engine import run_onedrive_upload

COL_BG = (0.051, 0.067, 0.090, 1)
COL_CARD = (0.086, 0.106, 0.133, 1)
COL_CARD_INNER = (0.059, 0.075, 0.102, 1)
COL_BORDER = (0.188, 0.212, 0.239, 1)
COL_BORDER_FOCUS = (0.220, 0.545, 0.992, 1)

COL_TEXT_PRIMARY = (0.941, 0.965, 0.988, 1)
COL_TEXT_MUTED = (0.545, 0.580, 0.620, 1)
COL_TEXT_ACCENT = (0.345, 0.651, 1.000, 1)

COL_EMERALD = (0.137, 0.525, 0.212, 1)
COL_EMERALD_DIM = (0.102, 0.267, 0.165, 1)
COL_EMERALD_TXT = (0.247, 0.725, 0.314, 1)

COL_GDRIVE = (0.102, 0.451, 0.910, 1)
COL_GDRIVE_BORDER = (0.400, 0.678, 1.000, 1)

COL_ONEDRIVE = (0.059, 0.424, 0.741, 1)
COL_ONEDRIVE_BORDER = (0.384, 0.722, 0.996, 1)

COL_BTN_SEC = (0.129, 0.149, 0.176, 1)
COL_BTN_BLUE = (0.122, 0.329, 0.576, 1)

COL_WARN_BG = (0.247, 0.180, 0.063, 1)
COL_WARN_TXT = (0.824, 0.600, 0.133, 1)

COL_STAT_CREATED_BG = (0.067, 0.184, 0.118, 1)
COL_STAT_UPDATED_BG = (0.063, 0.153, 0.255, 1)
COL_STAT_SKIPPED_BG = (0.114, 0.133, 0.161, 1)
COL_STAT_FAILED_BG = (0.220, 0.086, 0.106, 1)
COL_STAT_FAILED_TXT = (0.973, 0.318, 0.286, 1)

PROVIDER_CONFIG = {
    "github": {
        "label": "GitHub",
        "action": "Sync to GitHub",
        "fill": COL_EMERALD,
        "border": COL_EMERALD_TXT,
        "badge": "Differential Git SHA-1 Sync",
    },
    "gdrive": {
        "label": "Google Drive",
        "action": "Sync to Google Drive",
        "fill": COL_GDRIVE,
        "border": COL_GDRIVE_BORDER,
        "badge": "Differential MD5 • Resumable Chunked Upload",
    },
    "onedrive": {
        "label": "OneDrive",
        "action": "Sync to OneDrive",
        "fill": COL_ONEDRIVE,
        "border": COL_ONEDRIVE_BORDER,
        "badge": "Differential QuickXor/SHA-256 • Personal & School",
    },
}

TOKEN_GUIDE_TEXT = (
    "[b][color=#3FB950]1. GITHUB (Personal Access Token)[/color][/b]\n"
    "• Open GitHub -> [b]Settings -> Developer settings -> Personal access tokens -> Fine-grained tokens[/b].\n"
    "• Tap [b]Generate new token[/b], choose your target repository under [b]Repository access[/b].\n"
    "• Under [b]Repository permissions[/b], set [b]Contents[/b] to [b]Read and write[/b].\n"
    "• Copy the token (`github_pat_...`) and paste it directly or save it in a local `.txt` file outside your repo.\n\n"
    "[b][color=#66ADFF]2. GOOGLE DRIVE (Access Token or OAuth JSON)[/color][/b]\n"
    "• [b]Quick Test Token:[/b] Open [b]developers.google.com/oauthplayground[/b], select [b]Drive API v3 -> https://www.googleapis.com/auth/drive.file[/b] (or `.../auth/drive`), click [b]Authorize APIs[/b], then [b]Exchange authorization code for tokens[/b] and copy the [b]Access token[/b] (`ya29...`).\n"
    "• [b]Long-Term Auto-Refresh JSON:[/b] Create an OAuth Client ID (Desktop App) in Google Cloud Console and save a `.json` file containing `client_id`, `client_secret`, and `refresh_token`.\n\n"
    "[b][color=#62B8FE]3. ONEDRIVE (Microsoft Graph Token or OAuth JSON)[/color][/b]\n"
    "• [b]Quick Test Token:[/b] Open [b]developer.microsoft.com/graph/graph-explorer[/b], sign in with your Personal or School/Work account, click [b]Modify permissions[/b], consent to [b]Files.ReadWrite[/b] (or `Files.ReadWrite.All`), then open the [b]Access token[/b] tab and copy it.\n"
    "• [b]Tenant Setting:[/b] Keep [b]common[/b] for Personal Microsoft accounts, or use [b]organizations[/b] for School/Work accounts.\n"
    "• [b]Long-Term Auto-Refresh JSON:[/b] Register an app in Microsoft Entra ID and save a `.json` file with `client_id`, `refresh_token`, and optional `client_secret`."
)

ARABIC_CHAR_RE = re.compile(
    r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]"
)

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


def _flush_arabic_run(result: list[str], arabic_run: list[str]) -> None:
    if not arabic_run:
        return
    trailing_spaces: list[str] = []
    while arabic_run and arabic_run[-1].isspace():
        trailing_spaces.append(arabic_run.pop())
    if arabic_run:
        result.append("".join(reversed(arabic_run)))
        arabic_run.clear()
    if trailing_spaces:
        result.append("".join(reversed(trailing_spaces)))


def shape_arabic_for_kivy(text: str) -> str:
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
    arabic_glyph_re = re.compile(r"[\u0600-\u06FF\uFE70-\uFEFF]")

    for ch in shaped_chars:
        if arabic_glyph_re.match(ch):
            arabic_run.append(ch)
        elif ch.isspace() and arabic_run:
            arabic_run.append(ch)
        else:
            _flush_arabic_run(result, arabic_run)
            result.append(ch)

    _flush_arabic_run(result, arabic_run)
    return "".join(result)


def find_arabic_font() -> str | None:
    base_dir = Path(__file__).resolve().parent
    assets_dir = base_dir / "assets"
    candidates = [
        assets_dir / "myfont.ttf",
        assets_dir / "NotoNaskhArabic-Regular.ttf",
        assets_dir / "Amiri-Regular.ttf",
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


def _load_github_token_from_file(file_path_str: str) -> str:
    raw_content = Path(file_path_str).read_text(encoding="utf-8").strip()
    if not raw_content:
        raise ValueError("Selected GitHub token file is empty.")
    if raw_content.startswith("{"):
        parsed = json.loads(raw_content)
        if isinstance(parsed, dict):
            for key in ("token", "access_token", "github_token", "pat"):
                val = parsed.get(key)
                if isinstance(val, str) and val.strip():
                    return val.strip()
        raise ValueError("JSON file does not contain a valid 'token' or 'access_token' field.")
    return raw_content


class ModernCard(BoxLayout):
    def __init__(self, bg_color=COL_CARD, border_color=COL_BORDER, radius=12, **kwargs):
        super().__init__(**kwargs)
        self._bg_color = bg_color
        self._border_color = border_color
        self._radius = dp(radius)

        with self.canvas.before:
            self._bg_instr = Color(*self._bg_color)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])
            self._border_instr = Color(*self._border_color)
            self._border_line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, self._radius),
                width=1.05,
            )
        self.bind(pos=self._update_canvas, size=self._update_canvas)

    def _update_canvas(self, *_args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._border_line.rounded_rectangle = (
            self.x,
            self.y,
            self.width,
            self.height,
            self._radius,
        )

    def set_colors(self, bg_color, border_color=None):
        self._bg_instr.rgba = bg_color
        if border_color is not None:
            self._border_instr.rgba = border_color


class PillButton(Button):
    def __init__(self, fill_color=COL_BTN_SEC, border_color=COL_BORDER, radius=9, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_disabled_normal = ""
        self.background_color = (0, 0, 0, 0)
        self.color = kwargs.get("color", COL_TEXT_PRIMARY)

        self._fill_normal = fill_color
        self._fill_down = (
            min(fill_color[0] + 0.08, 1.0),
            min(fill_color[1] + 0.08, 1.0),
            min(fill_color[2] + 0.08, 1.0),
            fill_color[3],
        )
        self._fill_disabled = (0.14, 0.17, 0.20, 0.75)
        self._radius = dp(radius)

        with self.canvas.before:
            self._fill_instr = Color(*self._fill_normal)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])
            self._border_instr = Color(*border_color)
            self._border_line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, self._radius),
                width=1.0,
            )
        self.bind(
            pos=self._sync_graphics,
            size=self._sync_graphics,
            state=self._sync_state,
            disabled=self._sync_state,
        )

    def _sync_graphics(self, *_args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._border_line.rounded_rectangle = (
            self.x,
            self.y,
            self.width,
            self.height,
            self._radius,
        )

    def _sync_state(self, *_args):
        if self.disabled:
            self._fill_instr.rgba = self._fill_disabled
        elif self.state == "down":
            self._fill_instr.rgba = self._fill_down
        else:
            self._fill_instr.rgba = self._fill_normal

    def set_style(self, new_fill, new_border=None, new_text_color=None):
        self._fill_normal = new_fill
        self._fill_down = (
            min(new_fill[0] + 0.08, 1.0),
            min(new_fill[1] + 0.08, 1.0),
            min(new_fill[2] + 0.08, 1.0),
            new_fill[3],
        )
        if new_border is not None:
            self._border_instr.rgba = new_border
        if new_text_color is not None:
            self.color = new_text_color
        self._sync_state()


class ModernProgressBar(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._value = 0.0
        self._max = 100.0
        self.size_hint_y = None
        self.height = dp(8)

        with self.canvas:
            Color(*COL_BTN_SEC)
            self._track = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(4)])
            self._fill_color = Color(*COL_EMERALD_TXT)
            self._fill = RoundedRectangle(pos=self.pos, size=(0, self.height), radius=[dp(4)])

        self.bind(pos=self._redraw, size=self._redraw)

    def set_bar_color(self, color_tuple):
        self._fill_color.rgba = color_tuple

    @property
    def max(self) -> float:
        return self._max

    @max.setter
    def max(self, val: float):
        self._max = max(float(val), 1.0)
        self._redraw()

    @property
    def value(self) -> float:
        return self._value

    @value.setter
    def value(self, val: float):
        self._value = max(0.0, min(float(val), self._max))
        self._redraw()

    def _redraw(self, *_args):
        self._track.pos = self.pos
        self._track.size = self.size
        ratio = self._value / self._max if self._max > 0 else 0.0
        fill_w = self.width * ratio
        self._fill.pos = self.pos
        self._fill.size = (fill_w if fill_w > dp(4) else (dp(4) if ratio > 0 else 0), self.height)


class StatBadge(ModernCard):
    def __init__(self, title: str, bg_color, accent_color, **kwargs):
        super().__init__(bg_color=bg_color, border_color=COL_BORDER, radius=10, **kwargs)
        self.orientation = "vertical"
        self.padding = [dp(4), dp(6)]
        self.spacing = dp(1)

        self.count_lbl = Label(
            text="0",
            font_size="16sp",
            bold=True,
            color=accent_color,
            halign="center",
            valign="middle",
        )
        self.count_lbl.bind(size=self.count_lbl.setter("text_size"))

        self.title_lbl = Label(
            text=title.upper(),
            font_size="9.5sp",
            bold=True,
            color=COL_TEXT_MUTED,
            halign="center",
            valign="middle",
        )
        self.title_lbl.bind(size=self.title_lbl.setter("text_size"))

        self.add_widget(self.count_lbl)
        self.add_widget(self.title_lbl)

    def set_count(self, value: int):
        self.count_lbl.text = str(value)


def make_styled_input(text="", hint="", password=False, height=38) -> TextInput:
    return TextInput(
        text=text,
        hint_text=hint,
        password=password,
        multiline=False,
        size_hint_y=None,
        height=dp(height),
        font_size="13sp",
        padding=[dp(10), dp(9)],
        background_normal="",
        background_active="",
        background_color=COL_CARD_INNER,
        foreground_color=COL_TEXT_PRIMARY,
        hint_text_color=COL_TEXT_MUTED,
        cursor_color=COL_TEXT_ACCENT,
        selection_color=(0.22, 0.55, 0.99, 0.35),
    )


class TokenGuidePopup(Popup):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.title = "How to Get Cloud Tokens & OAuth JSON"
        self.title_color = COL_TEXT_PRIMARY
        self.title_size = "15sp"
        self.separator_color = COL_BORDER
        self.background = ""
        self.background_color = COL_CARD
        self.size_hint = (0.94, 0.84)

        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))

        guide_card = ModernCard(
            bg_color=COL_CARD_INNER,
            border_color=COL_BORDER,
            radius=10,
            padding=[dp(10), dp(8)],
        )
        scroll = ScrollView(size_hint_y=1)
        guide_lbl = Label(
            text=TOKEN_GUIDE_TEXT,
            markup=True,
            font_size="12sp",
            color=COL_TEXT_PRIMARY,
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        guide_lbl.bind(
            width=lambda instance, value: setattr(instance, "text_size", (value, None)),
            texture_size=lambda instance, value: setattr(
                instance, "height", value[1] + dp(16)
            ),
        )
        scroll.add_widget(guide_lbl)
        guide_card.add_widget(scroll)
        root.add_widget(guide_card)

        close_btn = PillButton(
            text="Close Guide",
            bold=True,
            font_size="13.5sp",
            size_hint_y=None,
            height=dp(42),
            fill_color=COL_BTN_BLUE,
            border_color=COL_BORDER_FOCUS,
        )
        close_btn.bind(on_press=self.dismiss)
        root.add_widget(close_btn)

        self.content = root


class PathPickerPopup(Popup):
    def __init__(
        self,
        start_path: str,
        on_select_callback,
        font_name: str | None = None,
        pick_files: bool = False,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.pick_files = pick_files
        self.title = "Choose Credential File (.json / .txt)" if pick_files else "Choose Local Source Folder"
        self.title_color = COL_TEXT_PRIMARY
        self.title_size = "15sp"
        self.separator_color = COL_BORDER
        self.background = ""
        self.background_color = COL_CARD
        self.size_hint = (0.94, 0.86)
        self.on_select_callback = on_select_callback
        self.font_name = font_name

        try:
            initial = (
                Path(start_path.strip().strip('"').strip("'"))
                if start_path
                else Path("/storage/emulated/0")
            )
            if initial.is_file():
                initial = initial.parent
            if not initial.exists() or not initial.is_dir():
                fallback = Path("/storage/emulated/0")
                initial = fallback if fallback.exists() and fallback.is_dir() else Path.home()
            self.current_dir = initial.resolve()
        except OSError:
            self.current_dir = Path.home().resolve()

        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))

        path_card = ModernCard(
            bg_color=COL_CARD_INNER,
            border_color=COL_BORDER,
            radius=8,
            size_hint_y=None,
            height=dp(42),
            padding=[dp(10), dp(4)],
        )
        self.path_label = Label(
            text=shape_arabic_for_kivy(str(self.current_dir)),
            font_size="11.5sp",
            color=COL_TEXT_ACCENT,
            halign="left",
            valign="middle",
        )
        if self.font_name and has_arabic(str(self.current_dir)):
            self.path_label.font_name = self.font_name
        self.path_label.bind(size=self.path_label.setter("text_size"))
        path_card.add_widget(self.path_label)
        root.add_widget(path_card)

        nav_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        up_btn = PillButton(text="Up ..", font_size="12sp", size_hint_x=0.22)
        up_btn.bind(on_press=self._go_up)

        sd_btn = PillButton(text="Storage", font_size="12sp", size_hint_x=0.26)
        sd_btn.bind(on_press=lambda _btn: self._open_dir(Path("/storage/emulated/0")))

        docs_btn = PillButton(text="Documents", font_size="12sp", size_hint_x=0.28)
        docs_btn.bind(on_press=lambda _btn: self._open_dir(Path("/storage/emulated/0/Documents")))

        dl_btn = PillButton(text="Download", font_size="12sp", size_hint_x=0.24)
        dl_btn.bind(on_press=lambda _btn: self._open_dir(Path("/storage/emulated/0/Download")))

        nav_row.add_widget(up_btn)
        nav_row.add_widget(sd_btn)
        nav_row.add_widget(docs_btn)
        nav_row.add_widget(dl_btn)
        root.add_widget(nav_row)

        list_card = ModernCard(
            bg_color=COL_CARD_INNER,
            border_color=COL_BORDER,
            radius=10,
            padding=[dp(6), dp(6)],
        )
        scroll = ScrollView(size_hint_y=1)
        self.list_box = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(5),
            padding=[0, dp(2), 0, dp(2)],
        )
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        scroll.add_widget(self.list_box)
        list_card.add_widget(scroll)
        root.add_widget(list_card)

        action_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        if not self.pick_files:
            select_btn = PillButton(
                text="Use This Folder",
                bold=True,
                font_size="13.5sp",
                fill_color=COL_EMERALD,
                border_color=COL_EMERALD_TXT,
            )
            select_btn.bind(on_press=self._confirm_folder)
            action_row.add_widget(select_btn)

        cancel_btn = PillButton(
            text="Cancel",
            font_size="13sp",
            size_hint_x=0.36 if not self.pick_files else 1.0,
            fill_color=COL_BTN_SEC,
            border_color=COL_BORDER,
        )
        cancel_btn.bind(on_press=self.dismiss)
        action_row.add_widget(cancel_btn)
        root.add_widget(action_row)

        self.content = root
        self._refresh_listing()

    def _go_up(self, *_args):
        parent = self.current_dir.parent
        if parent and parent != self.current_dir:
            self._open_dir(parent)

    def _open_dir(self, target: Path):
        try:
            resolved = target.resolve()
            if not resolved.exists() or not resolved.is_dir():
                self.path_label.text = f"Unavailable: {target}"
                return
            list(resolved.iterdir())
        except OSError as exc:
            self.path_label.text = f"Access denied: {exc}"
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
            entries = list(self.current_dir.iterdir())
            subdirs = sorted([p for p in entries if p.is_dir()], key=lambda p: p.name.lower())
            files = (
                sorted(
                    [
                        p
                        for p in entries
                        if p.is_file() and p.suffix.lower() in (".json", ".txt", ".key", ".token", "")
                    ],
                    key=lambda p: p.name.lower(),
                )
                if self.pick_files
                else []
            )
        except OSError as exc:
            err_lbl = Label(
                text=f"Cannot list contents: {exc}",
                font_size="12sp",
                color=COL_STAT_FAILED_TXT,
                size_hint_y=None,
                height=dp(42),
            )
            self.list_box.add_widget(err_lbl)
            return

        if not subdirs and not files:
            empty_lbl = Label(
                text="No matching items inside this directory",
                font_size="12sp",
                color=COL_TEXT_MUTED,
                size_hint_y=None,
                height=dp(40),
            )
            self.list_box.add_widget(empty_lbl)
            return

        for sub in subdirs:
            label_txt = f"[DIR]  {shape_arabic_for_kivy(sub.name)}"
            btn = PillButton(
                text=label_txt,
                font_size="13sp",
                size_hint_y=None,
                height=dp(40),
                halign="left",
                valign="middle",
                padding=[dp(10), dp(4)],
                fill_color=COL_CARD,
                border_color=COL_BORDER,
            )
            if self.font_name and has_arabic(sub.name):
                btn.font_name = self.font_name
            btn.bind(size=btn.setter("text_size"))
            btn.bind(on_press=lambda _btn, folder_path=sub: self._open_dir(folder_path))
            self.list_box.add_widget(btn)

        for f_item in files:
            label_txt = f"[FILE] {shape_arabic_for_kivy(f_item.name)}"
            btn = PillButton(
                text=label_txt,
                font_size="13sp",
                size_hint_y=None,
                height=dp(40),
                halign="left",
                valign="middle",
                padding=[dp(10), dp(4)],
                fill_color=COL_EMERALD_DIM,
                border_color=COL_EMERALD_TXT,
            )
            if self.font_name and has_arabic(f_item.name):
                btn.font_name = self.font_name
            btn.bind(size=btn.setter("text_size"))
            btn.bind(on_press=lambda _btn, fp=f_item: self._confirm_file(fp))
            self.list_box.add_widget(btn)

    def _confirm_folder(self, *_args):
        if callable(self.on_select_callback):
            self.on_select_callback(str(self.current_dir))
        self.dismiss()

    def _confirm_file(self, file_path: Path):
        if callable(self.on_select_callback):
            self.on_select_callback(str(file_path))
        self.dismiss()


class FolderUploaderLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = [dp(12), dp(8)]
        self.spacing = dp(7)
        self._is_running = False
        self._token_visible = False
        self._active_provider = "github"
        self.font_name = find_arabic_font()

        header_card = ModernCard(
            bg_color=COL_CARD,
            border_color=COL_BORDER,
            radius=12,
            size_hint_y=None,
            height=dp(62),
            padding=[dp(12), dp(7)],
            orientation="vertical",
            spacing=dp(3),
        )
        top_title_row = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(6))
        title_lbl = Label(
            text="GitSync Cloud Studio",
            font_size="16sp",
            bold=True,
            color=COL_TEXT_PRIMARY,
            halign="left",
            valign="middle",
        )
        title_lbl.bind(size=title_lbl.setter("text_size"))

        help_btn = PillButton(
            text="Token Guide",
            font_size="10.5sp",
            bold=True,
            size_hint=(None, None),
            size=(dp(84), dp(22)),
            fill_color=COL_BTN_BLUE,
            border_color=COL_BORDER_FOCUS,
        )
        help_btn.bind(on_press=self.open_token_guide)

        ver_badge = ModernCard(
            bg_color=COL_EMERALD_DIM,
            border_color=COL_EMERALD_TXT,
            radius=8,
            size_hint=(None, None),
            size=(dp(52), dp(22)),
        )
        ver_lbl = Label(
            text="v1.2.2",
            font_size="10.5sp",
            bold=True,
            color=COL_EMERALD_TXT,
            halign="center",
            valign="middle",
        )
        ver_badge.add_widget(ver_lbl)

        top_title_row.add_widget(title_lbl)
        top_title_row.add_widget(help_btn)
        top_title_row.add_widget(ver_badge)

        self.subtitle_lbl = Label(
            text="Designed and programmed by Mr.T  •  Differential Git SHA-1 Sync",
            font_size="10sp",
            color=COL_TEXT_MUTED,
            size_hint_y=None,
            height=dp(22),
            halign="left",
            valign="middle",
        )
        self.subtitle_lbl.bind(size=self.subtitle_lbl.setter("text_size"))

        header_card.add_widget(top_title_row)
        header_card.add_widget(self.subtitle_lbl)
        self.add_widget(header_card)

        self.perm_card = ModernCard(
            bg_color=COL_EMERALD_DIM,
            border_color=COL_EMERALD_TXT,
            radius=10,
            size_hint_y=None,
            height=dp(36),
            padding=[dp(10), dp(3)],
            spacing=dp(8),
        )
        self.perm_label = Label(
            text="Storage Access: Checking...",
            font_size="11sp",
            bold=True,
            color=COL_EMERALD_TXT,
            halign="left",
            valign="middle",
        )
        self.perm_label.bind(size=self.perm_label.setter("text_size"))

        self.perm_btn = PillButton(
            text="Grant Access",
            font_size="11sp",
            bold=True,
            size_hint=(None, None),
            size=(dp(94), dp(26)),
            pos_hint={"center_y": 0.5},
            fill_color=COL_WARN_BG,
            border_color=COL_WARN_TXT,
            color=COL_WARN_TXT,
        )
        self.perm_btn.bind(on_press=self._trigger_permission_request)

        self.perm_card.add_widget(self.perm_label)
        self.perm_card.add_widget(self.perm_btn)
        self.add_widget(self.perm_card)

        tabs_card = ModernCard(
            bg_color=COL_CARD,
            border_color=COL_BORDER,
            radius=11,
            size_hint_y=None,
            height=dp(44),
            padding=[dp(4), dp(4)],
            spacing=dp(5),
        )
        self.provider_buttons: dict[str, PillButton] = {}
        for key in ("github", "gdrive", "onedrive"):
            btn = PillButton(
                text=PROVIDER_CONFIG[key]["label"],
                bold=True,
                font_size="12.5sp",
                radius=8,
            )
            btn.bind(on_press=lambda _b, prov=key: self.select_provider(prov))
            self.provider_buttons[key] = btn
            tabs_card.add_widget(btn)
        self.add_widget(tabs_card)

        form_scroll = ScrollView(size_hint_y=None, height=dp(276))
        form_stack = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(7),
        )
        form_stack.bind(minimum_height=form_stack.setter("height"))

        self.provider_card = ModernCard(
            bg_color=COL_CARD,
            border_color=COL_BORDER,
            radius=12,
            size_hint_y=None,
            height=dp(206),
            padding=[dp(10), dp(9)],
            orientation="vertical",
            spacing=dp(5),
        )

        self.token_field_lbl = self._make_field_label("GITHUB ACCESS TOKEN")
        self.provider_card.add_widget(self.token_field_lbl)

        token_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        self.token_input = make_styled_input(
            hint="Paste fine-grained token (runtime only)",
            password=True,
            height=36,
        )
        self.toggle_token_btn = PillButton(
            text="Show",
            font_size="11.5sp",
            size_hint_x=0.22,
            fill_color=COL_BTN_SEC,
            border_color=COL_BORDER,
        )
        self.toggle_token_btn.bind(on_press=self._toggle_token_visibility)
        token_row.add_widget(self.token_input)
        token_row.add_widget(self.toggle_token_btn)
        self.provider_card.add_widget(token_row)

        token_file_row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
        self.token_file_input = make_styled_input(
            hint="Optional external token/JSON file path (outside repo)",
            height=34,
        )
        self.token_file_input.font_size = "11.5sp"
        self.pick_token_file_btn = PillButton(
            text="Key File",
            font_size="11sp",
            size_hint_x=0.22,
            fill_color=COL_BTN_SEC,
            border_color=COL_BORDER,
        )
        self.pick_token_file_btn.bind(on_press=self.open_token_file_picker)
        token_file_row.add_widget(self.token_file_input)
        token_file_row.add_widget(self.pick_token_file_btn)
        self.provider_card.add_widget(token_file_row)

        self.dynamic_fields_box = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(106),
        )
        self.provider_card.add_widget(self.dynamic_fields_box)

        self.owner_input = make_styled_input(hint="e.g. Padlock9201", height=36)
        self.repo_input = make_styled_input(hint="e.g. Testing", height=36)
        self.branch_input = make_styled_input(text="main", hint="main", height=36)
        self.prefix_input = make_styled_input(hint="Blank = repo root", height=36)

        self.gdrive_folder_input = make_styled_input(
            hint="e.g. Backups/School or id:<FolderID> (blank = My Drive root)",
            height=36,
        )

        self.onedrive_folder_input = make_styled_input(
            hint="e.g. Backups/School (blank = OneDrive root)",
            height=36,
        )
        self.onedrive_tenant_input = make_styled_input(
            text="common",
            hint="common / organizations / consumers",
            height=36,
        )

        self._provider_containers = {
            "github": self._build_github_fields(),
            "gdrive": self._build_gdrive_fields(),
            "onedrive": self._build_onedrive_fields(),
        }

        form_stack.add_widget(self.provider_card)

        folder_card = ModernCard(
            bg_color=COL_CARD,
            border_color=COL_BORDER,
            radius=12,
            size_hint_y=None,
            height=dp(64),
            padding=[dp(10), dp(7)],
            orientation="vertical",
            spacing=dp(4),
        )
        folder_card.add_widget(self._make_field_label("LOCAL SOURCE FOLDER"))
        folder_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        self.folder_input = make_styled_input(
            text="/storage/emulated/0/Documents/Pydroid 3",
            hint="/storage/emulated/0/Documents/...",
            height=36,
        )
        self.pick_btn = PillButton(
            text="Browse",
            bold=True,
            font_size="12.5sp",
            size_hint_x=0.26,
            fill_color=COL_BTN_BLUE,
            border_color=COL_BORDER_FOCUS,
        )
        self.pick_btn.bind(on_press=self.open_folder_picker)
        folder_row.add_widget(self.folder_input)
        folder_row.add_widget(self.pick_btn)
        folder_card.add_widget(folder_row)

        form_stack.add_widget(folder_card)
        form_scroll.add_widget(form_stack)
        self.add_widget(form_scroll)

        btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self.sync_btn = PillButton(
            text="Sync to GitHub",
            bold=True,
            font_size="14sp",
            fill_color=COL_EMERALD,
            border_color=COL_EMERALD_TXT,
        )
        self.sync_btn.bind(on_press=self.start_sync)

        self.clear_btn = PillButton(
            text="Clear",
            font_size="13sp",
            size_hint_x=0.26,
            fill_color=COL_BTN_SEC,
            border_color=COL_BORDER,
        )
        self.clear_btn.bind(on_press=self.clear_log)

        btn_row.add_widget(self.sync_btn)
        btn_row.add_widget(self.clear_btn)
        self.add_widget(btn_row)

        telemetry_card = ModernCard(
            bg_color=COL_CARD,
            border_color=COL_BORDER,
            radius=12,
            size_hint_y=1,
            padding=[dp(10), dp(8)],
            orientation="vertical",
            spacing=dp(6),
        )

        self.progress_bar = ModernProgressBar()
        telemetry_card.add_widget(self.progress_bar)

        self.status_label = Label(
            text="Idle — Ready to sync",
            font_size="12sp",
            bold=True,
            color=COL_TEXT_PRIMARY,
            size_hint_y=None,
            height=dp(19),
            halign="left",
            valign="middle",
        )
        self.status_label.bind(size=self.status_label.setter("text_size"))
        telemetry_card.add_widget(self.status_label)

        stats_row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        self.stat_created = StatBadge("Created", COL_STAT_CREATED_BG, COL_EMERALD_TXT)
        self.stat_updated = StatBadge("Updated", COL_STAT_UPDATED_BG, COL_TEXT_ACCENT)
        self.stat_skipped = StatBadge("Skipped", COL_STAT_SKIPPED_BG, COL_TEXT_MUTED)
        self.stat_failed = StatBadge("Failed", COL_STAT_FAILED_BG, COL_STAT_FAILED_TXT)
        stats_row.add_widget(self.stat_created)
        stats_row.add_widget(self.stat_updated)
        stats_row.add_widget(self.stat_skipped)
        stats_row.add_widget(self.stat_failed)
        telemetry_card.add_widget(stats_row)

        log_box = ModernCard(
            bg_color=COL_CARD_INNER,
            border_color=COL_BORDER,
            radius=8,
            size_hint_y=1,
            padding=[dp(8), dp(6)],
        )
        self.log_scroll = ScrollView(size_hint_y=1)
        self.log_label = Label(
            text="Ready. Choose GitHub, Google Drive, or OneDrive, enter credentials (tap 'Token Guide' for help), and tap Sync.",
            font_size="11.5sp",
            color=COL_TEXT_MUTED,
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        self.log_label.bind(
            width=lambda instance, value: setattr(instance, "text_size", (value, None)),
            texture_size=lambda instance, value: setattr(
                instance, "height", max(value[1] + dp(10), dp(70))
            ),
        )
        self.log_scroll.add_widget(self.log_label)
        log_box.add_widget(self.log_scroll)
        telemetry_card.add_widget(log_box)

        self.add_widget(telemetry_card)

        self.select_provider("github")
        self.refresh_permission_banner()

    def _make_field_label(self, text: str, size_hint_x: float = 1.0) -> Label:
        lbl = Label(
            text=text,
            font_size="9.8sp",
            bold=True,
            color=COL_TEXT_MUTED,
            size_hint=(size_hint_x, None),
            height=dp(14),
            halign="left",
            valign="middle",
        )
        lbl.bind(size=lbl.setter("text_size"))
        return lbl

    def _build_github_fields(self) -> BoxLayout:
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(106), spacing=dp(4))

        row1_lbls = BoxLayout(size_hint_y=None, height=dp(14), spacing=dp(8))
        row1_lbls.add_widget(self._make_field_label("REPO OWNER"))
        row1_lbls.add_widget(self._make_field_label("REPOSITORY NAME"))
        box.add_widget(row1_lbls)

        row1 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        row1.add_widget(self.owner_input)
        row1.add_widget(self.repo_input)
        box.add_widget(row1)

        row2_lbls = BoxLayout(size_hint_y=None, height=dp(14), spacing=dp(8))
        row2_lbls.add_widget(self._make_field_label("BRANCH", size_hint_x=0.36))
        row2_lbls.add_widget(
            self._make_field_label("TARGET SUBFOLDER (OPTIONAL)", size_hint_x=0.64)
        )
        box.add_widget(row2_lbls)

        row2 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        self.branch_input.size_hint_x = 0.36
        self.prefix_input.size_hint_x = 0.64
        row2.add_widget(self.branch_input)
        row2.add_widget(self.prefix_input)
        box.add_widget(row2)
        return box

    def _build_gdrive_fields(self) -> BoxLayout:
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(106), spacing=dp(4))
        box.add_widget(
            self._make_field_label("TARGET GOOGLE DRIVE FOLDER (PATH OR id:<FOLDER_ID>)")
        )
        box.add_widget(self.gdrive_folder_input)

        hint_lbl = Label(
            text="Tip: Leave folder blank for My Drive root, or use 'id:<FolderID>' for shared folders.",
            font_size="10.5sp",
            color=COL_TEXT_MUTED,
            size_hint_y=None,
            height=dp(34),
            halign="left",
            valign="middle",
        )
        hint_lbl.bind(size=hint_lbl.setter("text_size"))
        box.add_widget(hint_lbl)
        return box

    def _build_onedrive_fields(self) -> BoxLayout:
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(106), spacing=dp(4))

        row_lbls = BoxLayout(size_hint_y=None, height=dp(14), spacing=dp(8))
        row_lbls.add_widget(self._make_field_label("TARGET ONEDRIVE FOLDER", size_hint_x=0.66))
        row_lbls.add_widget(self._make_field_label("TENANT", size_hint_x=0.34))
        box.add_widget(row_lbls)

        row_vals = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        self.onedrive_folder_input.size_hint_x = 0.66
        self.onedrive_tenant_input.size_hint_x = 0.34
        row_vals.add_widget(self.onedrive_folder_input)
        row_vals.add_widget(self.onedrive_tenant_input)
        box.add_widget(row_vals)

        hint_lbl = Label(
            text="Supports Personal ('common') & School/Work ('organizations') OneDrive accounts.",
            font_size="10.5sp",
            color=COL_TEXT_MUTED,
            size_hint_y=None,
            height=dp(34),
            halign="left",
            valign="middle",
        )
        hint_lbl.bind(size=hint_lbl.setter("text_size"))
        box.add_widget(hint_lbl)
        return box

    def select_provider(self, provider_key: str):
        if self._is_running:
            return
        self._active_provider = provider_key
        cfg = PROVIDER_CONFIG[provider_key]

        for key, btn in self.provider_buttons.items():
            if key == provider_key:
                p_cfg = PROVIDER_CONFIG[key]
                btn.set_style(p_cfg["fill"], p_cfg["border"], COL_TEXT_PRIMARY)
            else:
                btn.set_style(COL_CARD_INNER, COL_BORDER, COL_TEXT_MUTED)

        self.subtitle_lbl.text = f"Designed and programmed by Mr.T  •  {cfg['badge']}"
        self.sync_btn.text = cfg["action"]
        self.sync_btn.set_style(cfg["fill"], cfg["border"], COL_TEXT_PRIMARY)
        self.progress_bar.set_bar_color(cfg["border"])

        if provider_key == "github":
            self.token_field_lbl.text = "GITHUB PERSONAL ACCESS TOKEN"
            self.token_input.hint_text = "Paste fine-grained token (runtime only)"
            self.token_file_input.hint_text = "Optional local token/JSON file path (outside repo)"
        elif provider_key == "gdrive":
            self.token_field_lbl.text = "GOOGLE DRIVE ACCESS TOKEN OR OAUTH JSON"
            self.token_input.hint_text = "Paste Bearer token or OAuth refresh JSON"
            self.token_file_input.hint_text = "Or pick local gdrive_token.json / token.txt file"
        elif provider_key == "onedrive":
            self.token_field_lbl.text = "ONEDRIVE GRAPH TOKEN OR OAUTH JSON"
            self.token_input.hint_text = "Paste Microsoft Graph token or OAuth refresh JSON"
            self.token_file_input.hint_text = "Or pick local onedrive_token.json / token.txt file"

        self.dynamic_fields_box.clear_widgets()
        target_container = self._provider_containers[provider_key]
        if target_container.parent is not None:
            target_container.parent.remove_widget(target_container)
        self.dynamic_fields_box.add_widget(target_container)

    def open_token_guide(self, *_args):
        TokenGuidePopup().open()

    def _toggle_token_visibility(self, *_args):
        self._token_visible = not self._token_visible
        self.token_input.password = not self._token_visible
        self.toggle_token_btn.text = "Hide" if self._token_visible else "Show"

    def _trigger_permission_request(self, *_args):
        request_storage_permission()
        Clock.schedule_once(lambda _dt: self.refresh_permission_banner(), 0.4)

    def refresh_permission_banner(self):
        granted = has_storage_permission()
        if granted:
            self.perm_card.set_colors(COL_EMERALD_DIM, COL_EMERALD_TXT)
            self.perm_label.color = COL_EMERALD_TXT
            self.perm_label.text = "Storage Access: Granted (All Files Ready)"
            self.perm_btn.disabled = True
            self.perm_btn.opacity = 0.0
            self.perm_btn.size_hint_x = None
            self.perm_btn.width = dp(0)
        else:
            self.perm_card.set_colors(COL_WARN_BG, COL_WARN_TXT)
            self.perm_label.color = COL_WARN_TXT
            self.perm_label.text = "Storage Access Required — Enable 'All files access'"
            self.perm_btn.disabled = False
            self.perm_btn.opacity = 1.0
            self.perm_btn.width = dp(96)

    def _set_display_text(self, label_widget: Label, raw_text: str):
        label_widget.text = shape_arabic_for_kivy(raw_text)
        if self.font_name and has_arabic(raw_text):
            label_widget.font_name = self.font_name

    def _reset_stats(self):
        self.stat_created.set_count(0)
        self.stat_updated.set_count(0)
        self.stat_skipped.set_count(0)
        self.stat_failed.set_count(0)

    def open_folder_picker(self, *_args):
        if self._is_running:
            return
        if not has_storage_permission():
            self.refresh_permission_banner()
            request_storage_permission()
            return
        popup = PathPickerPopup(
            start_path=self.folder_input.text,
            on_select_callback=lambda p: setattr(self.folder_input, "text", p),
            font_name=self.font_name,
            pick_files=False,
        )
        popup.open()

    def open_token_file_picker(self, *_args):
        if self._is_running:
            return
        if not has_storage_permission():
            self.refresh_permission_banner()
            request_storage_permission()
            return
        popup = PathPickerPopup(
            start_path=self.token_file_input.text or "/storage/emulated/0/Download",
            on_select_callback=lambda p: setattr(self.token_file_input, "text", p),
            font_name=self.font_name,
            pick_files=True,
        )
        popup.open()

    def clear_log(self, *_args):
        if self._is_running:
            return
        self.progress_bar.value = 0
        self._reset_stats()
        self.log_label.color = COL_TEXT_MUTED
        self._set_display_text(self.log_label, "Log cleared.")
        self._set_display_text(self.status_label, "Idle — Ready to sync")

    def start_sync(self, *_args):
        if self._is_running:
            return

        if not has_storage_permission():
            self.refresh_permission_banner()
            self.status_label.color = COL_WARN_TXT
            self._set_display_text(
                self.status_label,
                "Action required — Allow 'All files access' first",
            )
            request_storage_permission()
            return

        provider = self._active_provider
        raw_token = self.token_input.text.strip()
        token_file = self.token_file_input.text.strip()
        folder = self.folder_input.text.strip()

        if not raw_token and not token_file:
            self.status_label.color = COL_STAT_FAILED_TXT
            self._set_display_text(
                self.status_label,
                f"Missing credentials — Enter {PROVIDER_CONFIG[provider]['label']} token or tap 'Token Guide'",
            )
            return

        folder_path = Path(folder)
        if not folder or not folder_path.exists() or not folder_path.is_dir():
            self.status_label.color = COL_STAT_FAILED_TXT
            self._set_display_text(
                self.status_label,
                "Invalid folder — Choose an existing local folder",
            )
            return

        if provider == "github":
            owner = self.owner_input.text.strip()
            repo = self.repo_input.text.strip()
            if not owner or not repo:
                self.status_label.color = COL_STAT_FAILED_TXT
                self._set_display_text(
                    self.status_label,
                    "Missing repository — Enter Repo Owner and Repository Name",
                )
                return

        params = {
            "provider": provider,
            "folder": folder,
            "raw_token": raw_token,
            "token_file": token_file,
            "owner": self.owner_input.text.strip(),
            "repo": self.repo_input.text.strip(),
            "branch": self.branch_input.text.strip() or "main",
            "prefix": self.prefix_input.text.strip(),
            "gdrive_folder": self.gdrive_folder_input.text.strip(),
            "onedrive_folder": self.onedrive_folder_input.text.strip(),
            "onedrive_tenant": self.onedrive_tenant_input.text.strip() or "common",
        }

        self._is_running = True
        self.sync_btn.disabled = True
        self.sync_btn.text = "Syncing..."
        self.pick_btn.disabled = True
        self.pick_token_file_btn.disabled = True
        self.progress_bar.value = 0
        self._reset_stats()

        self.status_label.color = COL_TEXT_ACCENT
        self._set_display_text(
            self.status_label,
            f"Scanning folder for {PROVIDER_CONFIG[provider]['label']} sync...",
        )
        self.log_label.color = COL_TEXT_PRIMARY
        self._set_display_text(self.log_label, "Starting folder scan and sync...")

        worker = threading.Thread(target=self._run_worker, args=(params,), daemon=True)
        worker.start()

    def _run_worker(self, params: dict):
        def handle_progress(current: int, total: int, line: str):
            Clock.schedule_once(lambda _dt: self._on_ui_progress(current, total, line), 0)

        try:
            provider = params["provider"]
            excluded: set[Path] = set()
            cleaned_token_file = params["token_file"].strip().strip('"').strip("'")
            if cleaned_token_file:
                excluded.add(Path(cleaned_token_file))

            if provider == "github":
                token_val = params["raw_token"]
                if not token_val and cleaned_token_file:
                    token_val = _load_github_token_from_file(cleaned_token_file)

                report = run_folder_upload(
                    local_folder=params["folder"],
                    owner=params["owner"],
                    repo=params["repo"],
                    token=token_val,
                    branch=params["branch"],
                    remote_prefix=params["prefix"],
                    on_progress=handle_progress,
                    excluded_files=excluded,
                )
            elif provider == "gdrive":
                report = run_gdrive_upload(
                    local_folder=params["folder"],
                    credential_input=params["raw_token"],
                    credential_file=params["token_file"],
                    remote_folder_path=params["gdrive_folder"],
                    on_progress=handle_progress,
                    excluded_files=excluded,
                )
            else:
                report = run_onedrive_upload(
                    local_folder=params["folder"],
                    credential_input=params["raw_token"],
                    credential_file=params["token_file"],
                    remote_folder_path=params["onedrive_folder"],
                    tenant=params["onedrive_tenant"],
                    on_progress=handle_progress,
                    excluded_files=excluded,
                )
        except Exception as exc:
            report = {
                "counts": {"created": 0, "updated": 0, "skipped": 0, "failed": 1},
                "logs": [f"[ERROR] {type(exc).__name__}: {exc}"],
            }

        Clock.schedule_once(lambda _dt: self._on_ui_complete(report), 0)

    def _on_ui_progress(self, current: int, total: int, line: str):
        if total > 0:
            self.progress_bar.max = total
            self.progress_bar.value = current
        self._set_display_text(
            self.status_label,
            f"Syncing ({current} / {total}) — Checking & transferring...",
        )
        shaped_line = shape_arabic_for_kivy(line)
        if self.font_name and has_arabic(line):
            self.log_label.font_name = self.font_name
        if self.log_label.text in ("Starting folder scan and sync...", "Log cleared."):
            self.log_label.text = shaped_line
        else:
            self.log_label.text = f"{self.log_label.text}\n{shaped_line}"
        self.log_scroll.scroll_y = 0

    def _on_ui_complete(self, report: dict):
        counts = report.get("counts", {})
        logs = report.get("logs", [])

        c_val = int(counts.get("created", 0))
        u_val = int(counts.get("updated", 0))
        s_val = int(counts.get("skipped", 0))
        f_val = int(counts.get("failed", 0))
        total_processed = c_val + u_val + s_val + f_val

        self.stat_created.set_count(c_val)
        self.stat_updated.set_count(u_val)
        self.stat_skipped.set_count(s_val)
        self.stat_failed.set_count(f_val)

        self.progress_bar.max = max(total_processed, 1)
        self.progress_bar.value = total_processed

        if f_val > 0:
            self.status_label.color = COL_WARN_TXT
            self._set_display_text(
                self.status_label,
                f"Completed with warnings — {total_processed} checked ({f_val} failed)",
            )
        elif total_processed == 0:
            self.status_label.color = COL_TEXT_MUTED
            self._set_display_text(
                self.status_label,
                "Done — No eligible files found in selected folder",
            )
        else:
            self.status_label.color = COL_EMERALD_TXT
            self._set_display_text(
                self.status_label,
                f"Sync Complete — {total_processed} files processed",
            )

        if logs:
            full_log = "\n".join(str(entry) for entry in logs)
            self._set_display_text(self.log_label, full_log)
            self.log_scroll.scroll_y = 0

        self._is_running = False
        self.sync_btn.disabled = False
        self.sync_btn.text = PROVIDER_CONFIG[self._active_provider]["action"]
        self.pick_btn.disabled = False
        self.pick_token_file_btn.disabled = False


class GitHubFolderSyncApp(App):
    title = "GitSync Cloud Studio"

    def build(self):
        Window.clearcolor = COL_BG
        self.root_ui = FolderUploaderLayout()
        return self.root_ui

    def on_start(self):
        if not has_storage_permission():
            self.root_ui.refresh_permission_banner()
            request_storage_permission()

    def on_resume(self):
        if hasattr(self, "root_ui"):
            self.root_ui.refresh_permission_banner()
        return True


if __name__ == "__main__":
    GitHubFolderSyncApp().run()

# Designed and programmed by Mr.T
