"""FlowGet - glassmorphism UI (PySide6). Download logic lives in engine.py."""
import os, sys, base64, ctypes, tempfile, subprocess, threading, urllib.parse
from ctypes import c_int, c_uint, c_void_p, c_size_t, Structure, wintypes
from PySide6.QtCore import Qt, QTimer, Signal, QSize, QEvent, QByteArray, QLockFile, QUrl
from PySide6.QtGui import (QPainter, QPen, QLinearGradient, QRadialGradient, QColor, QIcon, QPixmap, QCursor,
                           QShortcut, QKeySequence, QDesktopServices)
from PySide6.QtWidgets import (QApplication, QWidget, QDialog, QDialogButtonBox, QVBoxLayout, QHBoxLayout,
                               QFormLayout, QGridLayout, QLabel, QPlainTextEdit, QComboBox, QLineEdit, QPushButton,
                               QListWidget, QListWidgetItem, QFileDialog, QMessageBox, QFrame, QProgressBar,
                               QSpinBox, QCheckBox, QSystemTrayIcon, QMenu, QStyle, QSizePolicy, QStackedWidget)
import engine as E
import music_playlist as MP
import torrent_dl as TD

QUALITY = [("Best", "best"), ("1080p", "1080"), ("720p", "720"), ("480p", "480"), ("360p", "360")]
VFMT = ["mp4", "mkv", "webm"]
AFMT = ["mp3", "m4a", "opus", "flac"]

DARK = dict(
    text="#f2f2fa", muted="rgba(242,242,250,150)", disabled="rgba(242,242,250,70)",
    card_bg="rgba(255,255,255,20)", card_border="rgba(255,255,255,48)",
    input_bg="rgba(0,0,0,70)", input_border="rgba(255,255,255,40)",
    btn_bg="rgba(255,255,255,24)", btn_border="rgba(255,255,255,55)",
    btn_hover="rgba(255,255,255,44)", btn_press="rgba(255,255,255,16)",
    popup_bg="#1d1b30", popup_border="rgba(255,255,255,40)", dialog_bg="#17162b",
    check_bg="rgba(0,0,0,70)", check_border="rgba(255,255,255,90)",
    item_sel="rgba(139,92,246,60)", bar_bg="rgba(255,255,255,28)", scroll="rgba(255,255,255,70)",
    plist_bg="rgba(0,0,0,50)", ok="#4ade80", err="#f87171", warn="#fbbf24", ctl_hover="rgba(255,255,255,35)")
LIGHT = dict(
    text="#1b1b2f", muted="rgba(27,27,47,185)", disabled="rgba(27,27,47,80)",
    card_bg="rgba(255,255,255,165)", card_border="rgba(110,100,190,60)",
    input_bg="rgba(255,255,255,175)", input_border="rgba(40,40,90,45)",
    btn_bg="rgba(255,255,255,140)", btn_border="rgba(40,40,90,45)",
    btn_hover="rgba(255,255,255,215)", btn_press="rgba(255,255,255,100)",
    popup_bg="#ffffff", popup_border="rgba(40,40,90,50)", dialog_bg="#f1f3fb",
    check_bg="rgba(255,255,255,210)", check_border="rgba(40,40,90,110)",
    item_sel="rgba(139,92,246,45)", bar_bg="rgba(40,40,90,35)", scroll="rgba(40,40,90,90)",
    plist_bg="rgba(255,255,255,140)", ok="#15803d", err="#dc2626", warn="#b45309", ctl_hover="rgba(0,0,0,22)")
CUR = {"pal": DARK, "theme": None}                                                       # palette currently in use

QSS_T = """
* { font-family: 'Segoe UI Variable Text','Segoe UI',sans-serif; font-size: 13px; color: @text@; }
QDialog { background: @dialog_bg@; }
QFrame#card { background: @card_bg@; border: 1px solid @card_border@; border-radius: 18px; }
QLabel { background: transparent; border: none; }
QPushButton#title { font-size: 26px; font-weight: 700; background: transparent; border: none; padding: 0; text-align: left; }
QPushButton#title:hover { color: @a2l@; }
QWidget#titleBar { background: transparent; }
QLabel#windowTitle { font-size: 12px; font-weight: 600; background: transparent; }
QPushButton#windowControl { background: transparent; border: none; border-radius: 6px; padding: 0; font-size: 15px; }
QPushButton#windowControl:hover { background: @ctl_hover@; }
QPushButton#closeControl:hover { background: #c42b1c; color: #ffffff; }
QLabel#muted { color: @muted@; font-size: 12px; }
QLabel#emptyTitle { font-size: 18px; font-weight: 600; }
QPushButton#mini { padding: 4px 13px; border-radius: 9px; font-size: 12px; }
QPlainTextEdit, QLineEdit, QSpinBox { background: @input_bg@; border: 1px solid @input_border@;
    border-radius: 12px; padding: 7px 9px; selection-background-color: @a2@; selection-color: #ffffff; }
QComboBox { background: @input_bg@; border: 1px solid @input_border@; border-radius: 12px; padding: 7px 12px; }
QComboBox:disabled, QSpinBox:disabled { color: @disabled@; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { background: @popup_bg@; border: 1px solid @popup_border@;
    selection-background-color: @a2d@; selection-color: #ffffff; outline: 0; }
QCheckBox { spacing: 8px; background: transparent; }
QCheckBox::indicator, QListView::indicator { width: 16px; height: 16px; border-radius: 5px;
    border: 1px solid @check_border@; background: @check_bg@; }
QCheckBox::indicator:checked, QListView::indicator:checked { background: @a2@; border-color: @a2@; }
QPushButton { background: @btn_bg@; border: 1px solid @btn_border@; border-radius: 12px; padding: 8px 16px; }
QPushButton:hover { background: @btn_hover@; }
QPushButton:pressed { background: @btn_press@; }
QPushButton#accent { border: none; font-weight: 600; padding: 10px 16px; color: @on_accent@;
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 @a1@, stop:1 @a2@); }
QPushButton#accent:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 @a1l@, stop:1 @a2l@); }
QListWidget { background: transparent; border: none; outline: 0; }
QListWidget::item { background: transparent; border-radius: 18px; }
QListWidget::item:selected { background: @item_sel@; }
QListWidget#plist { background: @plist_bg@; border: 1px solid @input_border@; border-radius: 12px; }
QListWidget#plist::item { border-radius: 8px; padding: 5px; }
QProgressBar { background: @bar_bg@; border: none; border-radius: 4px; }
QProgressBar::chunk { border-radius: 4px;
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 @a1@, stop:1 @a2l@); }
QMenu { background: @popup_bg@; border: 1px solid @popup_border@; padding: 4px; }
QMenu::item { padding: 6px 20px; border-radius: 6px; }
QMenu::item:selected { background: @a2d@; color: #ffffff; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: @scroll@; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
"""


THEMES = {                       # a1/a2 = accent gradient; dark/light = window background (top, bottom)
    "Aurora": dict(a1="#22d3ee", a2="#8b5cf6", dark=((18, 16, 40), (8, 20, 38)), light=((246, 247, 255), (224, 236, 252))),
    "Sunset": dict(a1="#fb923c", a2="#ec4899", dark=((42, 16, 26), (30, 12, 36)), light=((255, 247, 242), (253, 229, 238))),
    "Ocean":  dict(a1="#38bdf8", a2="#2563eb", dark=((8, 20, 42), (6, 34, 50)), light=((240, 249, 255), (219, 234, 254))),
    "Forest": dict(a1="#86efac", a2="#059669", dark=((10, 30, 22), (8, 22, 32)), light=((240, 253, 244), (218, 244, 232))),
    "Sakura": dict(a1="#f9a8d4", a2="#c084fc", dark=((40, 16, 36), (26, 14, 42)), light=((255, 245, 251), (246, 232, 255))),
    "Ember":  dict(a1="#fde047", a2="#ef4444", dark=((38, 18, 12), (28, 12, 16)), light=((255, 250, 235), (254, 232, 226))),
    "Mono":   dict(a1="#e5e7eb", a2="#9ca3af", dark=((24, 24, 26), (12, 12, 14)), light=((248, 248, 249), (228, 228, 232))),
}
GLASS = ["Solid", "Frosted", "Light glass", "Tinted glass"]    # Solid > Frosted (blurred) > see-through levels
CLEAR = ("Light glass", "Tinted glass")                          # truly see-through: no blur, desktop shows through


def hex_rgb(h):
    h = h.lstrip("#"); return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix_hex(h, other, t):
    """Blend colour h toward `other` (an (r,g,b) tuple) by t (0..1)."""
    c = hex_rgb(h)
    return "#%02x%02x%02x" % tuple(round(c[i] + (other[i] - c[i]) * t) for i in range(3))


def swatch_icon(name, size=18):
    """Round sample of a theme: its accent gradient with a window-background ring."""
    th = THEMES[name]; pm = QPixmap(size, size); pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    bg = th["dark"][0]
    p.setPen(QPen(QColor(255, 255, 255, 120), 1)); p.setBrush(QColor(*bg))
    p.drawEllipse(1, 1, size - 2, size - 2)
    g = QLinearGradient(0, 0, size, size); g.setColorAt(0, QColor(*hex_rgb(th["a1"]))); g.setColorAt(1, QColor(*hex_rgb(th["a2"])))
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(g); p.drawEllipse(4, 4, size - 8, size - 8)
    p.end()
    return QIcon(pm)


def make_palette(dark, style, glass):
    th = THEMES.get(style, THEMES["Aurora"]); pal = dict(DARK if dark else LIGHT)
    r, g, b = hex_rgb(th["a2"]); top = th["dark" if dark else "light"][0]
    lum = sum(0.299 * x + 0.587 * y + 0.114 * z for x, y, z in (hex_rgb(th["a1"]), hex_rgb(th["a2"]))) / 510
    pal.update(a1=th["a1"], a2=th["a2"], a1l=mix_hex(th["a1"], (255, 255, 255), 0.35),
               a2l=mix_hex(th["a2"], (255, 255, 255), 0.30), a2d=mix_hex(th["a2"], (0, 0, 0), 0.15),
               on_accent="#0b0b18" if lum > 0.5 else "#ffffff",
               item_sel=f"rgba({r},{g},{b},{60 if dark else 45})",
               dialog_bg="#%02x%02x%02x" % top, popup_bg="#%02x%02x%02x" % top)
    if glass in CLEAR:                                            # glass panes: keep text readable over any wallpaper
        if dark:
            pal.update(card_bg="rgba(10,10,24,%d)" % (70 if glass == "Light glass" else 105), card_border="rgba(255,255,255,80)",
                       input_bg="rgba(0,0,0,95)", btn_bg="rgba(255,255,255,28)", plist_bg="rgba(0,0,0,80)")
        else:
            pal.update(card_bg="rgba(255,255,255,%d)" % (120 if glass == "Light glass" else 150), card_border="rgba(255,255,255,210)",
                       input_bg="rgba(255,255,255,175)", btn_bg="rgba(255,255,255,120)", plist_bg="rgba(255,255,255,130)")
    return pal


def build_qss(pal):
    out = QSS_T
    for k, v in pal.items():
        out = out.replace(f"@{k}@", v)
    return out


def resolve_theme(pref):
    """'dark' / 'light' as chosen, or follow Windows when pref is 'system'."""
    if pref in ("dark", "light"):
        return pref
    try:
        return "light" if QApplication.styleHints().colorScheme() == Qt.ColorScheme.Light else "dark"
    except Exception:
        return "dark"
def app_icon():
    """The FlowGet icon, built from icon_data.py (embedded at build time, so no icon folder is needed)."""
    ic = QIcon()
    try:
        import icon_data
        for b64 in icon_data.ICONS.values():
            pm = QPixmap()
            if pm.loadFromData(base64.b64decode(b64), "PNG"): ic.addPixmap(pm)
    except Exception:
        pass
    return ic if not ic.isNull() else QApplication.style().standardIcon(QStyle.StandardPixmap.SP_ArrowDown)


def icon_pixmap(size):
    return app_icon().pixmap(QSize(size, size))


def enable_blur(hwnd, dark=True, tint=None, blur=True):
    """Native acrylic blur behind the window. Returns True if applied."""
    if sys.platform != "win32":
        return False
    try:
        dwm = ctypes.windll.dwmapi
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(c_int(1 if dark else 0)), 4)   # dark/light title bar
        if sys.getwindowsversion().build >= 22000:                            # Windows 11: rounded corners
            dwm.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(c_int(2)), 4)
        if sys.getwindowsversion().build >= 22621:                            # Windows 11 22H2+
            dwm.DwmSetWindowAttribute(hwnd, 38, ctypes.byref(c_int(3 if blur else 1)), 4)   # acrylic / none

            class MARGINS(Structure):
                _fields_ = [(n, c_int) for n in ("l", "r", "t", "b")]
            m = -1 if blur else 0                                     # clear glass: no frame extension, no blur
            dwm.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(MARGINS(m, m, m, m)))
            return True

        class ACCENT(Structure):                                              # Windows 10 / early 11
            _fields_ = [("State", c_int), ("Flags", c_int), ("Color", c_uint), ("Anim", c_int)]

        class WCA(Structure):
            _fields_ = [("Attr", c_int), ("Data", c_void_p), ("Size", c_size_t)]
        col = 0x99201510 if dark else 0x99FCF4F0
        if tint: col = (tint[3] << 24) | (tint[2] << 16) | (tint[1] << 8) | tint[0]
        acc = ACCENT(4 if blur else 0, 2, col, 0)                                  # AABBGGRR tint
        data = WCA(19, ctypes.cast(ctypes.pointer(acc), c_void_p), ctypes.sizeof(acc))
        ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(data))
        return True
    except Exception:
        return False


def reveal(path, folder):
    """Show a file in Explorer (an unfinished download shows its .part file); fall back to the folder."""
    if os.name != "nt":
        return
    for cand in (path, (path or "") + ".part"):
        if cand and os.path.exists(cand):
            subprocess.Popen(["explorer", "/select," + os.path.normpath(cand)]); return
    if os.path.isdir(folder):
        os.startfile(folder)


RISKY = {".exe", ".msi", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".jse", ".wsf", ".jar", ".scr", ".com",
         ".lnk", ".hta", ".reg", ".dll", ".cpl", ".msc", ".appx", ".msix"}


class Card(QFrame):
    def __init__(s):
        super().__init__(); s.setObjectName("card")


class DownloadCard(Card):
    def __init__(s, task, on_open, on_folder):
        super().__init__()
        s.task, s.on_open, s.on_folder, s._sig = task, on_open, on_folder, None
        lay = QVBoxLayout(s); lay.setContentsMargins(16, 12, 16, 10); lay.setSpacing(6)
        row = QHBoxLayout()
        s.name = QLabel(); s.name.setStyleSheet("font-weight:600; font-size:14px;")
        s.name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        s.state = QLabel(); s.state.setAlignment(Qt.AlignmentFlag.AlignRight)
        row.addWidget(s.name, 1); row.addWidget(s.state)
        s.bar = QProgressBar(); s.bar.setRange(0, 1000); s.bar.setTextVisible(False); s.bar.setFixedHeight(8)
        bottom = QHBoxLayout(); bottom.setSpacing(6)
        s.meta = QLabel(); s.meta.setObjectName("muted"); s.meta.setWordWrap(True)
        s.meta.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        s.act = QPushButton(); s.act.setObjectName("mini"); s.act.clicked.connect(s.primary)
        s.fol = QPushButton("Folder"); s.fol.setObjectName("mini")
        s.fol.setToolTip("Show in folder"); s.fol.clicked.connect(lambda: s.on_folder(s.task))
        bottom.addWidget(s.meta, 1); bottom.addWidget(s.act); bottom.addWidget(s.fol)
        lay.addLayout(row); lay.addWidget(s.bar); lay.addLayout(bottom)
        s.refresh()

    def primary(s):
        t = s.task
        if t.status in ("Downloading", "Queued"): t.pause()
        elif t.status in ("Paused", "Error"): t.resume()
        elif t.status == "Completed": s.on_open(t)

    def refresh(s):
        t = s.task; pal = CUR["pal"]
        pct = 1.0 if t.status == "Completed" else (min(1.0, t.done / t.size) if t.size else 0)
        col = {"Completed": pal["ok"], "Error": pal["err"], "Paused": pal["warn"]}.get(t.status, pal["muted"])
        if t.status == "Error" and t.err:
            meta = t.err[:140]
        else:
            tag = {"file": "File", "video": "Video", "audio": "Audio", "torrent": "Torrent"}.get(t.kind, "")
            size = f"{E.fmt_size(t.done)} / {E.fmt_size(t.size)}" if t.size else E.fmt_size(t.done)
            live = t.status == "Downloading" and t.speed > 0
            meta = f"{tag}  \u2022  {int(pct * 100)}%  \u2022  {size}"
            if live: meta += f"  \u2022  {E.fmt_size(t.speed)}/s"
            if live and t.eta(): meta += f"  \u2022  {t.eta()} left"
            if t.status == "Downloading" and getattr(t, "info", ""): meta += f"  \u2022  {t.info}"
        label = {"Paused": "Resume", "Error": "Retry", "Completed": "Open"}.get(t.status, "Pause")
        name = t.name if len(t.name) < 70 else t.name[:67] + "..."
        sig = (name, int(pct * 1000), t.status, meta, label, col)
        if sig == s._sig:
            return                                                 # nothing changed: skip the repaint
        s._sig = sig
        s.name.setText(name); s.name.setToolTip(t.name)
        s.name.setTextFormat(Qt.TextFormat.PlainText)
        s.bar.setValue(int(pct * 1000))
        s.state.setStyleSheet(f"color:{col}; font-size:12px;"); s.state.setText(t.status)
        s.meta.setText(meta); s.act.setText(label)


class SettingsDialog(QDialog):
    def __init__(s, parent):
        super().__init__(parent); s.setWindowTitle("Settings"); s.setMinimumSize(520, 420); s.resize(620, 620)
        st = E.settings
        f = QFormLayout(s); f.setContentsMargins(20, 18, 20, 18); f.setVerticalSpacing(12)
        s.maxc = QSpinBox(); s.maxc.setRange(1, 16); s.maxc.setValue(st["max_concurrent"])
        s.conns = QSpinBox(); s.conns.setRange(1, 16); s.conns.setValue(st["connections"])
        s.speed = QSpinBox(); s.speed.setRange(0, 10_000_000); s.speed.setSuffix(" KB/s")
        s.speed.setSpecialValueText("Unlimited"); s.speed.setValue(st["speed_kbps"])
        s.ips = QLineEdit(st.get("bind_ips", "")); s.ips.setPlaceholderText("Automatic (leave empty)")
        s.ips.setToolTip("Local IP of each connection to use together, e.g. 192.168.1.20, 192.168.0.15\n"
                         "Downloads are spread over all of them. This only adds speed when the connections are\n"
                         "separate internet lines (two ISPs, or Wi-Fi + a phone hotspot). Wi-Fi and LAN on the same\n"
                         "router share one line, so leave this empty.")
        det = QPushButton("Detect"); det.clicked.connect(s.detect)
        ir = QHBoxLayout(); ir.addWidget(s.ips, 1); ir.addWidget(det)
        s.up = QSpinBox(); s.up.setRange(0, 10_000_000); s.up.setSuffix(" KB/s"); s.up.setSpecialValueText("Unlimited")
        s.up.setValue(st.get("torrent_upload_kbps", 0))
        s.up.setToolTip("Upload limit for torrents. Leaving some upload free keeps torrent downloads fast.")
        s.folder = QLineEdit(st["folder"])
        br = QPushButton("Browse"); br.clicked.connect(s.browse)
        fr = QHBoxLayout(); fr.addWidget(s.folder, 1); fr.addWidget(br)
        s.cookies = QComboBox(); s.cookies.addItems(["None", "firefox", "chrome", "edge", "brave", "opera"])
        s.cookies.setCurrentText(st["cookies_browser"] or "None")
        s.cookies.setToolTip("Use your logged-in browser session for age-restricted / members-only videos.\n"
                             "Firefox is the most reliable; newer Chrome/Edge versions can fail to share cookies.")
        s.theme = QComboBox(); s.theme.addItems(["System", "Dark", "Light"])
        s.theme.setCurrentText(st["theme"].capitalize())
        s.style_box = QComboBox(); s.style_box.addItems(list(THEMES)); s.style_box.setCurrentText(st.get("style", "Aurora"))
        s.glass = QComboBox(); s.glass.addItems(GLASS); s.glass.setCurrentText(st.get("glass", "Frosted"))
        s.auto = QCheckBox("Keep yt-dlp and Deno up to date automatically"); s.auto.setChecked(st["auto_engine_update"])
        s.clip = QCheckBox("Detect links copied to the clipboard"); s.clip.setChecked(st["clipboard"])
        s.notify = QCheckBox("Show notifications when downloads finish"); s.notify.setChecked(st["notify"])
        f.addRow("Downloads at once", s.maxc); f.addRow("Connections per file", s.conns)
        f.addRow("Speed limit (total)", s.speed); f.addRow("Network adapters", ir); f.addRow("Torrent upload limit", s.up); f.addRow("Default folder", fr)
        f.addRow("Mode", s.theme); f.addRow("Style", s.style_box); f.addRow("Glass", s.glass)
        f.addRow("Use cookies from", s.cookies); f.addRow("", s.auto); f.addRow("", s.clip); f.addRow("", s.notify)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(s.accept); bb.rejected.connect(s.reject); f.addRow(bb)

    def detect(s):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try: ips = E.detect_ips()
        finally: QApplication.restoreOverrideCursor()
        if not ips:
            QMessageBox.information(s, E.APP_NAME, "No working internet adapter was found."); return
        if len(ips) == 1:
            QMessageBox.information(s, E.APP_NAME, f"Only one connection reaches the internet ({ips[0]}).\n"
                                    "Leave this empty to use it automatically."); return
        s.ips.setText(", ".join(ips))
        QMessageBox.information(s, E.APP_NAME, "Found " + str(len(ips)) + " connections: " + ", ".join(ips) +
                                "\n\nThey only add speed if they are separate internet lines (not the same router).")

    def browse(s):
        d = QFileDialog.getExistingDirectory(s, "Default folder", s.folder.text())
        if d: s.folder.setText(os.path.normpath(d))

    def apply(s):
        c = s.cookies.currentText()
        E.settings.update(max_concurrent=s.maxc.value(), connections=s.conns.value(), speed_kbps=s.speed.value(),
                          folder=s.folder.text().strip() or E.DEFAULT_DIR, bind_ips=s.ips.text().strip(), torrent_upload_kbps=s.up.value(), cookies_browser="" if c == "None" else c,
                          clipboard=s.clip.isChecked(), notify=s.notify.isChecked(),
                          auto_engine_update=s.auto.isChecked(), theme=s.theme.currentText().lower(),
                          style=s.style_box.currentText(), glass=s.glass.currentText())
        E.save_settings()


class ComponentsDialog(QDialog):
    got = Signal(list)
    msg = Signal(str)

    def __init__(s, parent):
        super().__init__(parent); s.main = parent; s._note = ""; s.cells = []
        s.setWindowTitle("Updates & components"); s.setMinimumSize(620, 380); s.resize(760, 520)
        lay = QVBoxLayout(s); lay.setContentsMargins(20, 18, 20, 16); lay.setSpacing(12)
        s.grid = QGridLayout(); s.grid.setHorizontalSpacing(22); s.grid.setVerticalSpacing(12)
        for c, h in enumerate(("Component", "Installed", "Latest", "")):
            l = QLabel(h); l.setObjectName("muted"); s.grid.addWidget(l, 0, c)
        s.grid.setColumnStretch(0, 1); lay.addLayout(s.grid)
        try:
            import PySide6; qt = PySide6.__version__
        except Exception:
            qt = "?"
        info = QLabel(f"Built with Python {sys.version.split()[0]} and PySide6 {qt}. These are bundled inside "
                      "FlowGet, so they update when a new FlowGet release is installed. yt-dlp, Deno and ffmpeg "
                      "are separate downloads and are updated here.")
        info.setObjectName("muted"); info.setWordWrap(True); lay.addWidget(info)
        s.state = QLabel("Checking..."); lay.addWidget(s.state)
        row = QHBoxLayout(); again = QPushButton("Check again"); again.clicked.connect(s.check)
        close = QPushButton("Close"); close.clicked.connect(s.accept)
        row.addWidget(again); row.addStretch(1); row.addWidget(close); lay.addLayout(row)
        s.got.connect(s.fill); s.msg.connect(s.state.setText)
        s.check()

    def check(s):
        s.state.setText("Checking...")
        def work():
            try: s.got.emit(E.check_components())
            except RuntimeError: pass                                 # dialog already closed
        threading.Thread(target=work, daemon=True).start()

    def fill(s, rows):
        for w in s.cells:
            s.grid.removeWidget(w); w.deleteLater()
        s.cells = []
        for i, r in enumerate(rows, 1):
            name = QLabel(r["name"]); name.setStyleSheet("font-weight:600;")
            inst = QLabel(r["installed"]); lat = QLabel("check failed" if r["error"] else r["latest"])
            if r["error"]: lat.setToolTip(r["error"])
            if r["update"]:
                w = QPushButton("Update"); w.setObjectName("accent")
                w.clicked.connect(lambda _=False, r=r: s.apply(r))
            else:
                w = QLabel("-" if r["error"] else "Up to date")
            for c, x in enumerate((name, inst, lat, w)):
                s.grid.addWidget(x, i, c); s.cells.append(x)
        n = sum(1 for r in rows if r["update"])
        s.state.setText(s._note + (f"{n} update(s) available" if n else "Everything is up to date"))
        s._note = ""
        s.main.update_badge(rows)

    def apply(s, r):
        if r["key"] == "app":
            s.accept(); s.main.offer(r["info"]); return
        for w in s.cells:
            if isinstance(w, QPushButton): w.setEnabled(False)
        s.state.setText(f"Updating {r['name']}...")
        def work():
            try:
                E.update_component(r["key"], s.msg.emit); s._note = f"{r['name']} updated.  "
            except Exception as e:
                s._note = f"Update failed: {e}  "
            try: s.got.emit(E.check_components())
            except RuntimeError: pass
        threading.Thread(target=work, daemon=True).start()


class PlaylistDialog(QDialog):
    def __init__(s, parent, title, items):
        super().__init__(parent); s.setWindowTitle("Choose items"); s.setMinimumSize(480, 420); s.resize(680, 600)
        lay = QVBoxLayout(s); lay.setContentsMargins(18, 16, 18, 16); lay.setSpacing(10)
        heading = QLabel(f"{title or 'Playlist'}  -  {len(items)} items")
        heading.setWordWrap(True); lay.addWidget(heading)
        s.list = QListWidget(); s.list.setObjectName("plist")
        for name, url in items:
            it = QListWidgetItem(name)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked); it.setData(Qt.ItemDataRole.UserRole, url)
            s.list.addItem(it)
        lay.addWidget(s.list, 1)
        row = QHBoxLayout()
        a = QPushButton("Select all"); n = QPushButton("Select none")
        a.clicked.connect(lambda: s.set_all(Qt.CheckState.Checked)); n.clicked.connect(lambda: s.set_all(Qt.CheckState.Unchecked))
        row.addWidget(a); row.addWidget(n); row.addStretch(1); lay.addLayout(row)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText("Download selected")
        bb.accepted.connect(s.accept); bb.rejected.connect(s.reject); lay.addWidget(bb)

    def set_all(s, state):
        for i in range(s.list.count()): s.list.item(i).setCheckState(state)

    def chosen(s):
        out = []
        for i in range(s.list.count()):
            it = s.list.item(i)
            if it.checkState() == Qt.CheckState.Checked:
                out.append((it.text(), it.data(Qt.ItemDataRole.UserRole)))
        return out


class FramelessResizeGrip(QWidget):
    """A transparent Windows resize handle for frameless window edges and corners."""
    def __init__(s, window, hit, cursor, size=12):
        super().__init__(window)
        s.window = window
        s.hit = hit
        s.setCursor(cursor)
        s.setMouseTracking(True)
        s.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        s.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)

    def mousePressEvent(s, e):
        if e.button() == Qt.MouseButton.LeftButton and sys.platform == "win32":
            try:
                hwnd = int(s.window.winId())
                user32 = ctypes.windll.user32
                user32.ReleaseCapture()
                user32.SendMessageW(hwnd, 0x00A1, s.hit, 0)
                e.accept()
                return
            except Exception:
                pass
        super().mousePressEvent(e)


class Main(QWidget):
    sig_msg = Signal(str)
    sig_components = Signal(list)
    sig_playlist = Signal(str, list)
    sig_music = Signal(str, list)
    sig_quit = Signal()

    def __init__(s):
        super().__init__()
        s.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        s._frameless = sys.platform == "win32"
        if s._frameless:
            s.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        s.setWindowTitle(f"{E.APP_NAME} {E.VERSION}"); s.resize(1020, 720); s.setMinimumSize(640, 480)
        s.setAcceptDrops(True); s.setMouseTracking(True)
        s._resize_grips = {}
        if s._frameless:
            grip_defs = (
                ("left", 10, Qt.CursorShape.SizeHorCursor),
                ("right", 11, Qt.CursorShape.SizeHorCursor),
                ("top", 12, Qt.CursorShape.SizeVerCursor),
                ("bottom", 15, Qt.CursorShape.SizeVerCursor),
                ("top_left", 13, Qt.CursorShape.SizeFDiagCursor),
                ("top_right", 14, Qt.CursorShape.SizeBDiagCursor),
                ("bottom_left", 16, Qt.CursorShape.SizeBDiagCursor),
                ("bottom_right", 17, Qt.CursorShape.SizeFDiagCursor),
            )
            for name, hit, cursor in grip_defs:
                grip = FramelessResizeGrip(s, hit, cursor)
                grip.raise_()
                s._resize_grips[name] = grip

        s.setWindowTitle(f"{E.APP_NAME} {E.VERSION}"); s.resize(1020, 720); s.setMinimumSize(640, 480)
        s.setAcceptDrops(True); s.setMouseTracking(True)
        if E.settings.get("geometry"):
            try: s.restoreGeometry(QByteArray.fromBase64(E.settings["geometry"].encode()))
            except Exception: pass
        s.blur = False; s._blurred = False; s.dark = True; s.rows = []; s._quitting = False; s._lastclip = ""
        s.components = []; s._advised = set(); s._app_prompted = False
        icon = app_icon()
        s.setWindowIcon(icon)

        root = QVBoxLayout(s); root.setContentsMargins(0, 0, 0, 12); root.setSpacing(0)
        if s._frameless:
            s.titlebar = QWidget(); s.titlebar.setObjectName("titleBar"); s.titlebar.setFixedHeight(38)
            titlebar = QHBoxLayout(s.titlebar); titlebar.setContentsMargins(22, 4, 12, 0); titlebar.setSpacing(4)
            caption = QLabel(f"{E.APP_NAME} {E.VERSION}"); caption.setObjectName("windowTitle")
            ico = QLabel(); ico.setPixmap(icon_pixmap(16)); ico.setFixedSize(18, 18)
            titlebar.addWidget(ico); titlebar.addWidget(caption); titlebar.addStretch(1)
            s.minimize_btn = QPushButton("\u2212"); s.minimize_btn.setObjectName("windowControl")
            s.minimize_btn.setToolTip("Minimize"); s.minimize_btn.setAccessibleName("Minimize window")
            s.minimize_btn.setFixedSize(38, 30); s.minimize_btn.clicked.connect(s.showMinimized)
            s.maximize_btn = QPushButton(); s.maximize_btn.setObjectName("windowControl")
            s.maximize_btn.setFixedSize(38, 30); s.maximize_btn.clicked.connect(s.toggle_maximized)
            s.close_btn = QPushButton("\u00d7"); s.close_btn.setObjectName("closeControl")
            s.close_btn.setToolTip("Close"); s.close_btn.setAccessibleName("Close window")
            s.close_btn.setFixedSize(38, 30); s.close_btn.clicked.connect(s.close)
            titlebar.addWidget(s.minimize_btn); titlebar.addWidget(s.maximize_btn); titlebar.addWidget(s.close_btn)
            root.addWidget(s.titlebar)
            s.update_window_controls()
        body = QWidget(s)
        content = QVBoxLayout(body); content.setContentsMargins(22, 14, 22, 18); content.setSpacing(14)
        head = QHBoxLayout(); head.setSpacing(10)
        logo = QLabel(); logo.setPixmap(icon_pixmap(40)); logo.setFixedSize(40, 40)
        s.title_toggle = QPushButton(E.APP_NAME); s.title_toggle.setObjectName("title")
        s.title_toggle.setAccessibleName("Toggle light and dark theme")
        s.title_toggle.clicked.connect(s.toggle_theme)
        s.status = QLabel("Starting..."); s.status.setObjectName("muted")
        s.status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        s.status.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        s.theme_btn = QPushButton("Theme"); s.theme_btn.clicked.connect(s.open_theme_menu)
        st = QPushButton("Settings"); st.clicked.connect(s.open_settings)
        s.upd_btn = QPushButton("Updates"); s.upd_btn.clicked.connect(s.open_updates)
        head.addWidget(logo); head.addWidget(s.title_toggle); head.addWidget(s.status, 1); head.addWidget(s.theme_btn); head.addWidget(st); head.addWidget(s.upd_btn)
        content.addLayout(head)

        add = Card(); al = QVBoxLayout(add); al.setContentsMargins(16, 14, 16, 14); al.setSpacing(10)
        s.txt = QPlainTextEdit(); s.txt.setMinimumHeight(84); s.txt.setMaximumHeight(180)
        s.txt.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        s.txt.setPlaceholderText("Paste one or more links - one per line (files, YouTube, audio, video, magnet links, .torrent...)")
        al.addWidget(s.txt)
        opts = QHBoxLayout(); opts.setSpacing(8)
        s.kind = QComboBox(); s.kind.addItems(["Auto", "Direct file", "Video", "Audio"])
        s.quality = QComboBox()
        for label, val in QUALITY: s.quality.addItem(label, val)
        s.fmt = QComboBox()
        s.playlist = QCheckBox("Playlist: pick items")
        s.kind.currentTextChanged.connect(s.on_kind); s.on_kind()
        opts.addWidget(s.kind); opts.addWidget(s.quality); opts.addWidget(s.fmt); opts.addWidget(s.playlist)
        opts.addStretch(1); al.addLayout(opts)
        dest = QHBoxLayout(); dest.setSpacing(8)
        s.folder = QLineEdit(E.settings["folder"]); s.folder.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        br = QPushButton("Browse"); br.clicked.connect(s.browse)
        tb = QPushButton(".torrent"); tb.setToolTip("Add one or more .torrent files from your PC"); tb.clicked.connect(s.pick_torrent)
        go = QPushButton("Add downloads"); go.setObjectName("accent"); go.clicked.connect(s.add_urls)
        dest.addWidget(s.folder, 1); dest.addWidget(br); dest.addWidget(tb); dest.addWidget(go); al.addLayout(dest)
        content.addWidget(add)

        bar = QHBoxLayout(); bar.setSpacing(8)
        for label, fn, tip in (("Pause", s.pause, "Pause the selected downloads (all of them if none is selected)"),
                               ("Resume", s.resume, "Resume the selected downloads (all of them if none is selected)"),
                               ("Retry failed", s.retry_failed, "Retry the failed downloads (the selected ones, or all failed ones if none is selected)"),
                               ("Remove", s.remove, "Remove the selected downloads (Delete key)"),
                               ("Clear completed", s.clear_done, "Remove finished downloads from the list"),
                               ("Show in folder", s.open_folder, "Show the selected download in Explorer")):
            b = QPushButton(label); b.setToolTip(tip); b.clicked.connect(fn); bar.addWidget(b)
        bar.addStretch(1); content.addLayout(bar)

        s.list = QListWidget(); s.list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        s.list.setSpacing(6); s.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        s.list.itemDoubleClicked.connect(s.open_item)
        s.del_key = QShortcut(QKeySequence(Qt.Key.Key_Delete), s.list)
        s.del_key.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut); s.del_key.activated.connect(s.remove)
        s.empty = QWidget(); el = QVBoxLayout(s.empty); el.setSpacing(8)
        el.setAlignment(Qt.AlignmentFlag.AlignCenter)
        eico = QLabel(); eico.setPixmap(icon_pixmap(96)); eico.setAlignment(Qt.AlignmentFlag.AlignCenter)
        etitle = QLabel("No downloads yet"); etitle.setObjectName("emptyTitle")
        etitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ehint = QLabel("Paste links above, drop them onto this window,\nor copy a link and FlowGet will pick it up.")
        ehint.setObjectName("muted"); ehint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for w_ in (eico, etitle, ehint): el.addWidget(w_)
        s.stack = QStackedWidget(); s.stack.addWidget(s.empty); s.stack.addWidget(s.list)
        content.addWidget(s.stack, 1)

        credit = QLabel('Made with <span style="color:#f43f5e;">&#10084;&#65039;</span> by '
                        '<a href="https://github.com/Pabelic1221" style="color:#f43f5e; text-decoration:none;">'
                        'Jushua Pabelic</a>')
        credit.setObjectName("muted"); credit.setTextFormat(Qt.TextFormat.RichText)
        credit.setOpenExternalLinks(True)
        s.stats = QLabel(""); s.stats.setObjectName("muted")
        foot = QHBoxLayout(); foot.addWidget(credit); foot.addStretch(1); foot.addWidget(s.stats); content.addLayout(foot)
        root.addWidget(body, 1)

        # tray icon (notifications + keep downloading in background)
        s.tray_ok = QSystemTrayIcon.isSystemTrayAvailable()
        s.tray = QSystemTrayIcon(icon, s)
        s.tray_menu = QMenu()
        s.tray_menu.addAction("Show FlowGet", s.show_normal); s.tray_menu.addAction("Quit", s.quit_app)
        s.tray.setContextMenu(s.tray_menu)
        s.tray.activated.connect(lambda r: s.show_normal() if r == QSystemTrayIcon.ActivationReason.Trigger else None)
        if s.tray_ok: s.tray.show()

        s.sig_msg.connect(s.set_status); s.sig_components.connect(s.on_components)
        s.sig_playlist.connect(s.on_playlist); s.sig_music.connect(s.on_music); s.sig_quit.connect(s.quit_app)
        QApplication.clipboard().dataChanged.connect(s.on_clip)

        for task in E.load_queue():                                   # restore previous session
            s.add_task(task)
        threading.Thread(target=E.setup_tools, args=(s.sig_msg.emit,), daemon=True).start()
        QTimer.singleShot(4000, s.check_components)
        s.comp_timer = QTimer(s); s.comp_timer.timeout.connect(s.check_components); s.comp_timer.start(12 * 3600 * 1000)
        s.timer = QTimer(s); s.timer.timeout.connect(s.tick); s.timer.start(500)
        s.saver = QTimer(s); s.saver.timeout.connect(s.save); s.saver.start(5000)
        try:                                                          # follow Windows when Theme = System
            QApplication.styleHints().colorSchemeChanged.connect(
                lambda *_: s.apply_theme() if E.settings["theme"] == "system" else None)
        except Exception:
            pass
        s.refresh_empty()
        s.apply_theme()

    # ---- theme + glass background
    def apply_theme(s):
        s.dark = resolve_theme(E.settings["theme"]) == "dark"
        style = E.settings.get("style", "Aurora"); style = style if style in THEMES else "Aurora"
        s.glass = E.settings.get("glass", "Frosted"); s.glass = s.glass if s.glass in GLASS else "Frosted"
        CUR["pal"] = make_palette(s.dark, style, s.glass); CUR["theme"] = THEMES[style]
        QApplication.instance().setStyleSheet(build_qss(CUR["pal"]))
        s.title_toggle.setToolTip("Click to switch to light mode" if s.dark else "Click to switch to dark mode")
        if s._blurred:
            s.apply_blur()
        s.update()

    def apply_blur(s):
        top = CUR["theme"]["dark" if s.dark else "light"][0]
        alpha = 255 if s.glass == "Solid" else 0x99
        s.blur = enable_blur(int(s.winId()), s.dark, (*top, alpha), blur=s.glass not in CLEAR)

    def open_theme_menu(s):
        m = QMenu(s)
        def add(menu, label, key, value, current):
            a = menu.addAction(label); a.setCheckable(True); a.setChecked(current == value)
            if key == "style": a.setIcon(swatch_icon(value))
            a.triggered.connect(lambda _=False, k=key, v=value: s.set_look(k, v))
        for title, key, opts, cur in (
                ("Mode", "theme", (("System", "system"), ("Dark", "dark"), ("Light", "light")), E.settings["theme"]),
                ("Glass", "glass", tuple((g, g) for g in GLASS), E.settings.get("glass", "Frosted")),
                ("Style", "style", tuple((n, n) for n in THEMES), E.settings.get("style", "Aurora"))):
            sub = m.addMenu(title)
            for label, val in opts: add(sub, label, key, val, cur)
        m.exec(s.theme_btn.mapToGlobal(s.theme_btn.rect().bottomLeft()))

    def set_look(s, key, value):
        E.settings[key] = value; E.save_settings(); s.apply_theme()

    def toggle_theme(s):
        E.settings["theme"] = "light" if s.dark else "dark"; E.save_settings()
        s.apply_theme()

    def update_window_controls(s):
        if not s._frameless:
            return
        maximized = s.isMaximized()
        s.maximize_btn.setText("\u2750" if maximized else "\u25a1")
        s.maximize_btn.setToolTip("Restore" if maximized else "Maximize")
        s.maximize_btn.setAccessibleName("Restore window" if maximized else "Maximize window")
        if hasattr(s, "_resize_grips"):
            for grip in s._resize_grips.values():
                grip.setVisible(not maximized)

    def toggle_maximized(s):
        s.showNormal() if s.isMaximized() else s.showMaximized()
        s.update_window_controls()

    def changeEvent(s, e):
        super().changeEvent(e)
        if e.type() == QEvent.Type.WindowStateChange:
            s.update_window_controls()

    def resizeEvent(s, e):
        super().resizeEvent(e)
        if hasattr(s, "_resize_grips"):
            w, h = s.width(), s.height()
            z = 12
            positions = {
                "left": (0, z, z, h - z * 2),
                "right": (w - z, z, z, h - z * 2),
                "top": (z, 0, w - z * 2, z),
                "bottom": (z, h - z, w - z * 2, z),
                "top_left": (0, 0, z, z),
                "top_right": (w - z, 0, z, z),
                "bottom_left": (0, h - z, z, z),
                "bottom_right": (w - z, h - z, z, z),
            }
            for name, rect in positions.items():
                grip = s._resize_grips.get(name)
                if grip:
                    grip.setGeometry(*rect)
                    grip.raise_()
        if hasattr(s, "status"):
            s._elide_status()
        if hasattr(s, "rows"):
            for _, item, card in s.rows:
                hint = card.sizeHint()
                item.setSizeHint(QSize(max(112, hint.width()), max(112, hint.height())))

    def set_status(s, text):
        s._status_full = text
        s._elide_status()

    def _elide_status(s):
        if not hasattr(s, "status"):
            return
        text = getattr(s, "_status_full", s.status.text())
        width = max(40, s.status.width())
        metrics = s.status.fontMetrics()
        s.status.setToolTip(text)
        s.status.setText(metrics.elidedText(text, Qt.TextElideMode.ElideRight, width))

    def nativeEvent(s, event_type, message):
        if s._frameless:
            try:
                if bytes(event_type) == b"windows_generic_MSG":
                    msg = wintypes.MSG.from_address(int(message))
                    if msg.message == 0x0084:                               # WM_NCHITTEST
                        hit = s._hit_test()
                        if hit: return True, hit
            except Exception:
                pass
        return super().nativeEvent(event_type, message)

    def _hit_test(s):
        """Resize borders and drag area. Uses Qt's own cursor position, so display scaling is handled correctly."""
        pos = s.mapFromGlobal(QCursor.pos())
        hit, _, _ = s._resize_geometry(pos)
        if hit:
            return hit
        title_pos = s.titlebar.mapFrom(s, pos)
        if s.titlebar.rect().contains(title_pos):
            if not any(b.geometry().contains(title_pos) for b in (s.minimize_btn, s.maximize_btn, s.close_btn)):
                return 2                                                # HTCAPTION: drag, double-click maximizes
        return 0

    def _resize_geometry(s, pos):
        """Return (edge hit-test value, Qt edges, resize cursor) for a client position."""
        if s.isMaximized() or not s._frameless:
            return 0, None, Qt.CursorShape.ArrowCursor
        border = 8
        left = pos.x() < border
        right = pos.x() >= s.width() - border
        top = pos.y() < border
        bottom = pos.y() >= s.height() - border
        edges = Qt.Edge(0)
        hit = 0
        cursor = Qt.CursorShape.ArrowCursor
        if top and left:
            hit, edges, cursor = 13, Qt.Edge.TopEdge | Qt.Edge.LeftEdge, Qt.CursorShape.SizeFDiagCursor
        elif top and right:
            hit, edges, cursor = 14, Qt.Edge.TopEdge | Qt.Edge.RightEdge, Qt.CursorShape.SizeBDiagCursor
        elif bottom and left:
            hit, edges, cursor = 16, Qt.Edge.BottomEdge | Qt.Edge.LeftEdge, Qt.CursorShape.SizeBDiagCursor
        elif bottom and right:
            hit, edges, cursor = 17, Qt.Edge.BottomEdge | Qt.Edge.RightEdge, Qt.CursorShape.SizeFDiagCursor
        elif left:
            hit, edges, cursor = 10, Qt.Edge.LeftEdge, Qt.CursorShape.SizeHorCursor
        elif right:
            hit, edges, cursor = 11, Qt.Edge.RightEdge, Qt.CursorShape.SizeHorCursor
        elif top:
            hit, edges, cursor = 12, Qt.Edge.TopEdge, Qt.CursorShape.SizeVerCursor
        elif bottom:
            hit, edges, cursor = 15, Qt.Edge.BottomEdge, Qt.CursorShape.SizeVerCursor
        return hit, edges, cursor

    def mouseMoveEvent(s, e):
        if s._frameless:
            pos = e.position().toPoint()
            _, _, cursor = s._resize_geometry(pos)
            s.setCursor(cursor)
        super().mouseMoveEvent(e)

    def mousePressEvent(s, e):
        if s._frameless and e.button() == Qt.MouseButton.LeftButton:
            pos = e.position().toPoint()
            _, edges, _ = s._resize_geometry(pos)
            if edges:
                handle = s.windowHandle()
                if handle:
                    handle.startSystemResize(edges)
                    e.accept()
                    return
        super().mousePressEvent(e)

    def leaveEvent(s, e):
        if s._frameless:
            s.unsetCursor()
        super().leaveEvent(e)

    # ---- drag & drop of links onto the window
    def dragEnterEvent(s, e):
        m = e.mimeData()
        if m.hasUrls() or m.hasText(): e.acceptProposedAction()

    def dropEvent(s, e):
        m = e.mimeData(); found = []
        if m.hasUrls():
            found += [u.toString() for u in m.urls() if u.scheme() in ("http", "https")]
            found += [os.path.normpath(u.toLocalFile()) for u in m.urls() if u.isLocalFile() and u.toLocalFile().lower().endswith(".torrent")]
        if m.hasText(): found += [l.strip() for l in m.text().splitlines() if E.valid_url(l.strip())]
        cur = s.txt.toPlainText().split(); new = []
        for u in found:
            if u not in cur and u not in new: new.append(u)
        if new:
            s.txt.setPlainText("\n".join(([s.txt.toPlainText().strip()] if s.txt.toPlainText().strip() else []) + new))
            s.sig_msg.emit(f"{len(new)} link(s) added to the box - press Add downloads")
        e.acceptProposedAction()

    def showEvent(s, e):
        super().showEvent(e)
        if not s._blurred:
            s._blurred = True; s.apply_blur(); s.update()

    def paintEvent(s, e):
        p = QPainter(s); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        th = CUR["theme"]; (t, b) = th["dark" if s.dark else "light"]
        clear = s.glass in CLEAR and s.blur
        if s.glass == "Solid" or not s.blur: a = 255
        elif s.glass == "Light glass": a = 38 if s.dark else 60          # nearly clear window glass
        elif s.glass == "Tinted glass": a = 100 if s.dark else 120       # darker / more colour, still see-through
        else: a = 95 if s.dark else 150                                  # frosted (blurred)
        top, bot = QColor(*t, a), QColor(*b, a)
        g = QLinearGradient(0, 0, s.width(), s.height())
        g.setColorAt(0, top); g.setColorAt(1, bot)
        p.fillRect(s.rect(), g)
        ga = (75 if s.glass == "Light glass" else 120) if clear else (95 if s.dark else 80)
        for cx, cy, col in ((0.12, 0.05, th["a2"]), (0.92, 0.95, th["a1"])):
            r_, g_, b_ = hex_rgb(col)
            r = QRadialGradient(s.width() * cx, s.height() * cy, max(s.width(), s.height()) * 0.55)
            r.setColorAt(0, QColor(r_, g_, b_, ga)); r.setColorAt(1, QColor(r_, g_, b_, 0)); p.fillRect(s.rect(), r)
        if clear:                                                 # glass look: colour tint, top sheen, bright edge
            tint_a = 22 if s.glass == "Light glass" else 70
            wash = QLinearGradient(0, 0, s.width(), s.height())
            wash.setColorAt(0, QColor(*hex_rgb(th["a2"]), tint_a)); wash.setColorAt(1, QColor(*hex_rgb(th["a1"]), tint_a))
            p.fillRect(s.rect(), wash)
            sheen = QLinearGradient(0, 0, 0, s.height() * 0.4)
            sheen.setColorAt(0, QColor(255, 255, 255, 40 if s.dark else 80)); sheen.setColorAt(1, QColor(255, 255, 255, 0))
            p.fillRect(s.rect(), sheen)
            p.setPen(QPen(QColor(255, 255, 255, 90 if s.dark else 180), 1))
            p.drawRect(s.rect().adjusted(0, 0, -1, -1))

    # ---- adding downloads
    def on_kind(s):
        k = s.kind.currentText()
        s.quality.setEnabled(k in ("Auto", "Video")); s.fmt.setEnabled(k != "Direct file")
        s.playlist.setEnabled(k != "Direct file")
        s.fmt.clear(); s.fmt.addItems(AFMT if k == "Audio" else VFMT)

    def browse(s):
        d = QFileDialog.getExistingDirectory(s, "Save to", s.folder.text())
        if d: s.folder.setText(os.path.normpath(d))

    def pick_torrent(s):
        files, _ = QFileDialog.getOpenFileNames(s, "Choose .torrent files", "", "Torrent files (*.torrent)")
        if files:
            cur = s.txt.toPlainText().strip()
            s.txt.setPlainText((cur + "\n" if cur else "") + "\n".join(os.path.normpath(f) for f in files))

    def make_task(s, url, media_only=False):
        k = s.kind.currentText()
        if TD.is_torrent_link(url) and (k != "Direct file" or TD.is_magnet(url) or os.path.isfile(url)):
            return E.Task(url, "torrent", os.path.normpath(s.folder.text().strip() or E.DEFAULT_DIR))
        if k == "Audio":
            kind = "audio"
        elif k == "Video" or (media_only and k != "Audio"):
            kind = "video"
        elif k == "Direct file":
            kind = "file"
        else:                                                         # Auto: guess from the URL's extension
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lstrip(".").lower()
            kind = "file" if ext in E.FILE_EXTS else "video"
        quality = s.quality.currentData() if kind == "video" else "best"
        fmt = "" if kind == "file" else s.fmt.currentText()
        return E.Task(url, kind, os.path.normpath(s.folder.text().strip() or E.DEFAULT_DIR), quality, fmt)

    def add_urls(s):
        lines = [l.strip() for l in s.txt.toPlainText().splitlines() if l.strip()]
        links = [l for l in lines if E.valid_url(l)]; n_valid = len(links)
        if not links:
            QMessageBox.warning(s, E.APP_NAME, "Paste at least one valid http(s) link, magnet link or .torrent file."); return
        folder = os.path.normpath(s.folder.text().strip() or E.DEFAULT_DIR)
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError as e:
            QMessageBox.warning(s, E.APP_NAME, f"Can't use that save folder:\n{e}"); return
        s.folder.setText(folder)
        for u in [l for l in links if TD.is_torrent_link(l) and (s.kind.currentText() != "Direct file" or TD.is_magnet(l) or os.path.isfile(l))]:
            links.remove(u); s.add_task(s.make_task(u))                  # magnet links / .torrent files go straight to the torrent engine
        music = [l for l in links if MP.is_music_link(l)]             # Spotify / Apple Music playlists
        if music:
            links = [l for l in links if l not in music]
            s.sig_msg.emit("Reading playlist...")
            for u in music:
                threading.Thread(target=s._read_music, args=(u,), daemon=True).start()
        audible = [(u, MP.audible_book_search(u)) for u in links]
        audible = [(u, lookup) for u, lookup in audible if lookup]
        if audible:
            audible_urls = {u for u, _ in audible}
            links = [u for u in links if u not in audible_urls]
            for u, (title, search_url) in audible:
                box = QMessageBox(s)
                box.setWindowTitle("Audible audiobook")
                box.setText(f"FlowGet can't download DRM-protected audiobooks.\n\nSearch Spotify's audiobook catalog for “{title}”?")
                find = box.addButton("Search Spotify", QMessageBox.ButtonRole.AcceptRole)
                box.addButton(QMessageBox.StandardButton.Cancel)
                box.exec()
                if box.clickedButton() == find and not QDesktopServices.openUrl(QUrl(search_url)):
                    s.sig_msg.emit("Could not open the Spotify catalog search.")
        if not links:
            pass
        elif s.playlist.isChecked() and s.kind.currentText() != "Direct file":
            s.sig_msg.emit("Reading link...")
            for u in links:
                threading.Thread(target=s._read_playlist, args=(u,), daemon=True).start()
        else:
            for u in links: s.add_task(s.make_task(u))
        if len(lines) > n_valid:
            s.sig_msg.emit(f"Skipped {len(lines) - n_valid} line(s) that are not valid http(s) links")
        s.txt.clear()

    def _read_playlist(s, url):
        try:
            title, items = E.fetch_playlist(url)
            s.sig_playlist.emit(title, items)
        except Exception as e:
            s.sig_msg.emit(f"Could not read link: {e}")

    def _read_music(s, url):
        try:
            title, items = MP.fetch_music_playlist(url)
            s.sig_music.emit(title, items)
        except Exception as e:
            s.sig_msg.emit(f"Could not read playlist: {e}")

    def on_music(s, title, items):
        base = os.path.normpath(s.folder.text().strip() or E.DEFAULT_DIR)
        dest = os.path.join(base, E.safe_name(title) or "Playlist")   # folder named after the playlist (title comes from the web: sanitise it)
        try:
            os.makedirs(dest, exist_ok=True)
        except OSError as e:
            s.sig_msg.emit(f"Can't create playlist folder: {e}"); return
        fmt = s.fmt.currentText() if s.kind.currentText() == "Audio" else "mp3"
        for name, query in items:
            task = E.Task(query, "audio", dest, "best", fmt); task.name = name; s.add_task(task)
        s.sig_msg.emit(f"Added {len(items)} track(s) to '{title}'")

    def on_playlist(s, title, items):
        if not items:
            s.sig_msg.emit("Nothing to download in that link."); return
        if len(items) == 1:
            chosen = items
        else:
            s.show_normal()
            dlg = PlaylistDialog(s, title, items)
            if dlg.exec() != QDialog.DialogCode.Accepted: s.sig_msg.emit("Ready"); return
            chosen = dlg.chosen()
        for name, url in chosen:
            task = s.make_task(url, media_only=True); task.name = name; s.add_task(task)
        s.sig_msg.emit(f"Added {len(chosen)} item(s)")

    def add_task(s, task):
        item = QListWidgetItem()
        card = DownloadCard(task, s.open_task, s.reveal_task)
        hint = card.sizeHint()
        item.setSizeHint(QSize(max(112, hint.width()), max(112, hint.height())))
        s.list.addItem(item); s.list.setItemWidget(item, card)
        s.rows.append((task, item, card)); s.refresh_empty()

    def refresh_empty(s):
        s.stack.setCurrentIndex(1 if s.rows else 0)

    # ---- list actions
    def selected(s): return [r for r in s.rows if r[1].isSelected()]

    def targets(s):
        sel = s.selected()
        return [r[0] for r in (sel or s.rows)]

    def pause(s):
        for t in s.targets(): t.pause()

    def resume(s):
        for t in s.targets(): t.resume()

    def retry_failed(s):
        for t in s.targets():
            if t.status == "Error": t.resume()

    def _drop(s, r):
        t = r[0]
        t.pause(); s.rows.remove(r); s.list.takeItem(s.list.row(r[1]))
        E.cleanup_task(t)                                             # delete our own partial file (retries while locked)

    def remove(s):
        for r in s.selected(): s._drop(r)
        s.refresh_empty()

    def clear_done(s):
        for r in [r for r in s.rows if r[0].status == "Completed"]:
            s.rows.remove(r); s.list.takeItem(s.list.row(r[1]))
        s.refresh_empty()

    def reveal_task(s, t): reveal(t.path, t.folder)

    def open_folder(s):
        for t, _, _ in s.selected()[:1]: s.reveal_task(t)

    def open_task(s, t):
        if t.status == "Completed" and t.path and os.path.exists(t.path) and os.name == "nt":
            if os.path.splitext(t.path)[1].lower() in RISKY:
                ask = QMessageBox.question(s, E.APP_NAME, f"{os.path.basename(t.path)} is a program or script downloaded "
                                           "from the internet.\n\nOnly run it if you trust the source. Run it now?")
                if ask != QMessageBox.StandardButton.Yes: return
            os.startfile(t.path)
        else:
            s.reveal_task(t)

    def open_item(s, item):
        for t, i, _ in s.rows:
            if i is item: s.open_task(t)

    def tick(s):
        cap = E.get_int("max_concurrent", 1, 16)
        running = sum(1 for t in s.targets() if t.status == "Downloading" or t.alive())
        down = queued = 0; total = 0.0
        for t, _, card in s.rows:
            if t.status == "Queued" and not t.alive() and running < cap:
                if t.start(): running += 1
            if t.status != "Downloading":
                t.speed = 0.0; t._t = 0.0
            elif t.kind == "file":
                t.update_speed()
            if t.status == "Downloading": down += 1; total += t.speed
            elif t.status == "Queued": queued += 1
            card.refresh()
            if t.status == "Completed" and not t.notified:
                t.notified = True
                if E.settings["notify"] and s.tray_ok:
                    s.tray.showMessage("Download complete", t.name, QSystemTrayIcon.MessageIcon.Information, 5000)
        parts = ([f"{down} downloading"] if down else []) + ([f"{queued} queued"] if queued else []) \
            + ([f"{E.fmt_size(total)}/s"] if total > 0 else [])
        s.stats.setText("  \u2022  ".join(parts))

    def save(s): E.save_queue([r[0] for r in s.rows])

    # ---- settings / clipboard
    def open_settings(s):
        dlg = SettingsDialog(s)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            dlg.apply(); s.folder.setText(E.settings["folder"]); s.apply_theme()

    def on_clip(s):
        if not E.settings["clipboard"]: return
        txt = QApplication.clipboard().text().strip()
        if E.valid_url(txt) and txt != s._lastclip:
            s._lastclip = txt
            cur = s.txt.toPlainText().strip()
            if txt not in cur: s.txt.setPlainText((cur + "\n" if cur else "") + txt)
            s.sig_msg.emit("Link detected from clipboard - press Add downloads")

    # ---- app auto-update (checksum verified)
    def open_updates(s):
        ComponentsDialog(s).exec()

    def check_components(s):
        def work():
            try:
                E.tools_ready.wait()
                s.sig_components.emit(E.check_components())
            except Exception:
                pass
        threading.Thread(target=work, daemon=True).start()

    def update_badge(s, rows):
        s.components = rows
        n = sum(1 for r in rows if r["update"])
        s.upd_btn.setText(f"Updates ({n})" if n else "Updates")

    def on_components(s, rows):
        s.update_badge(rows)
        pending = [r for r in rows if r["update"]]
        keys = {r["key"] for r in pending}
        if keys and keys != s._advised:                               # advise once per change
            s._advised = keys
            label = ", ".join(r["name"] for r in pending)
            s.sig_msg.emit(f"Updates available: {label}")
            if E.settings["notify"] and s.tray_ok:
                s.tray.showMessage("Updates available", label + "\nOpen Updates in FlowGet to install.",
                                   QSystemTrayIcon.MessageIcon.Information, 6000)
        app = next((r for r in pending if r["key"] == "app"), None)
        if app and app["info"] and not s._app_prompted:
            s._app_prompted = True; s.offer(app["info"])

    def offer(s, info):
        if QMessageBox.question(s, E.APP_NAME, f"Version {info['version']} is available. Update now?\n"
                                "(Downloads are saved and resume after the restart.)") != QMessageBox.StandardButton.Yes:
            return
        def work():
            try:
                p = os.path.join(tempfile.gettempdir(), "FlowGet-Setup.exe")
                E.download_verified(info["url"], info["sha_url"], p,
                                    lambda f: s.sig_msg.emit(f"Downloading update: {int(f * 100)}%"))
                subprocess.Popen([p, "/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"], creationflags=E.NOWIN, env=E.clean_env())
                s.sig_quit.emit()
            except Exception as e:
               
                s.sig_msg.emit(f"Update failed: {e}")
        threading.Thread(target=work, daemon=True).start()

    # ---- window lifecycle
    def show_normal(s):
        s.showNormal(); s.raise_(); s.activateWindow()

    def quit_app(s):
        s._quitting = True
        s.save()                                                      # active items resume on next launch
        for t in s.rows: t.pause()
        try: E.settings["geometry"] = bytes(s.saveGeometry().toBase64()).decode()
        except Exception: pass
        E.save_settings()
        QApplication.quit()

    def closeEvent(s, e):
        busy = any(t.status in ("Downloading", "Queued") for t, _, _ in s.rows)
        if busy and s.tray_ok and not s._quitting:
            e.ignore(); s.hide()
            s.tray.showMessage(E.APP_NAME, "Still downloading in the background. Right-click the tray icon to quit.",
                               QSystemTrayIcon.MessageIcon.Information, 4000)
        else:
            s.quit_app(); e.accept()


def install_excepthook(get_window):
   
    """Log unexpected errors instead of failing silently, and tell the user."""
    def hook(et, ev, tb):
        E.log.error("Unhandled exception", exc_info=(et, ev, tb))
        w = get_window()
        if w is not None:
            try: w.sig_msg.emit(f"Unexpected error: {ev} (details in flowget.log)")
            except Exception: pass
    sys.excepthook = hook
    threading.excepthook = lambda a: hook(a.exc_type, a.exc_value, a.exc_traceback)


if __name__ == "__main__":
    if sys.platform == "win32":                                       # own taskbar identity -> shows our icon
        try: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("FlowGet.App")
        except Exception: pass
    app = QApplication(sys.argv)
    app.setWindowIcon(app_icon())
    app.setQuitOnLastWindowClosed(False)
    lock = QLockFile(os.path.join(E.DATA, "flowget.lock")); lock.setStaleLockTime(0)
    if not lock.tryLock(200):                                         # two copies would fight over the same queue
        ask = QMessageBox.question(None, E.APP_NAME, "FlowGet seems to be running already (check the system tray).\n\n"
                                   "If it is not, for example after a crash, choose Yes to start anyway.")
        if ask != QMessageBox.StandardButton.Yes:
            sys.exit(0)
        lock.removeStaleLockFile(); lock.tryLock(200)
    window = None
    install_excepthook(lambda: window)
    window = Main(); window.show()
    sys.exit(app.exec())