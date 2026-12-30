"""Standalone homepage preview with dummy data. Run: python ui_preview.py"""
import sys
from PySide6.QtCore import Qt, QSize, QByteArray
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QLinearGradient
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import *
import theme as t

ICONS = {
    "copy": '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M4 16a2 2 0 0 1-1-2V5a2 2 0 0 1 2-2h9a2 2 0 0 1 2 1"/>',
    "popout": '<path d="M14 3h7v7M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "edit": '<path d="M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7M18 3a2 2 0 0 1 3 3l-9 9-4 1 1-4Z"/>',
    "up": '<path d="m18 15-6-6-6 6"/>',
    "down": '<path d="m6 9 6 6 6-6"/>',
}

def icon(name, size=t.ICON, color=t.TEXT):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
           f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
    pm = QPixmap(size * 3, size * 3)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    QSvgRenderer(QByteArray(svg.encode())).render(p)
    p.end()
    return QIcon(pm)

def label(text, name=""):
    w = QLabel(text)
    w.setObjectName(name)
    return w

def box(layout_cls, parent=None, margin=0, spacing=0):
    lay = layout_cls(parent) if parent else layout_cls()
    lay.setContentsMargins(margin, margin, margin, margin)
    lay.setSpacing(spacing)
    return lay

def icon_button(name, tip):
    b = QPushButton()
    b.setObjectName("icon")
    b.setIcon(icon(name))
    b.setIconSize(QSize(t.ICON, t.ICON))
    b.setFixedSize(t.BTN, t.BTN)
    b.setToolTip(tip)
    return b

class Tile(QPushButton):
    def __init__(self, text, name):
        super().__init__(text, objectName="tile")
        self.setIcon(icon(name, color=t.GOLD))
        self.setIconSize(QSize(t.ICON, t.ICON))
        self.setFixedSize(t.SIDE_W, t.TILE_H)
        self.setToolTip("Create new recording" if name == "plus" else "Edit existing recording")

class Fade(QWidget):
    """Fades line 3 into the panel to show there is more below."""
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def paintEvent(self, event):
        g = QLinearGradient(0, 0, 0, self.height())
        start, end = QColor(t.PANEL), QColor(t.PANEL)
        start.setAlpha(40)
        g.setColorAt(0, start)
        g.setColorAt(1, end)
        QPainter(self).fillRect(self.rect(), g)

class ListPanel(QFrame):
    """List panel whose action bar appears on the first line."""
    def __init__(self):
        super().__init__(objectName="panel")
        self.bar = QWidget(self)
        self.fade = Fade(self)

    def resizeEvent(self, event):
        self.fade.setGeometry(1, 6 + 2 * t.LINE_H, self.width() - 2, t.LINE_H)
        self.fade.raise_()
        self.bar.adjustSize()
        self.bar.move(self.width() - self.bar.width() - 6, 6 + (t.LINE_H - self.bar.height()) // 2)

class Home(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("window")
        self.setAttribute(Qt.WA_StyledBackground)
        root = box(QVBoxLayout, self)

        header = QFrame(objectName="header")
        header.setFixedHeight(t.HEADER_H)
        h = box(QHBoxLayout, header, spacing=t.PAD)
        h.setContentsMargins(t.PAD, 0, t.PAD, 1)
        h.addWidget(label("30/12/2026", "title"))
        line = QFrame(objectName="vline")
        line.setFixedSize(1, 18)
        h.addWidget(line)
        h.addWidget(label("SHORES OF VENGEANCE", "title"), 1)
        h.addWidget(label("Format", "muted"))
        seg = QFrame(objectName="segment")
        seg.setFixedSize(t.SIDE_W, t.BTN)
        tabs = box(QHBoxLayout, seg, margin=1)
        group = QButtonGroup(self)
        for name in "ABC":
            b = QPushButton(name, objectName="tab")
            b.setCheckable(True)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            group.addButton(b)
            tabs.addWidget(b)
        group.buttons()[0].setChecked(True)
        h.addWidget(seg)
        root.addWidget(header)

        body = box(QHBoxLayout, margin=t.PAD, spacing=t.PAD)
        root.addLayout(body, 1)
        panel = ListPanel()
        col = box(QVBoxLayout, panel, margin=6)
        self.lines = []
        for n in range(1, 16):
            line = QWidget()
            line.setFixedHeight(t.LINE_H)
            row = box(QHBoxLayout, line, spacing=t.PAD)
            row.setContentsMargins(t.PAD, 0, t.PAD, 0)
            num = label(f"{n}.", "num")
            num.setFixedWidth(20)
            row.addWidget(num)
            row.addWidget(label("---"), 1)
            line.setVisible(n <= 3)
            col.addWidget(line)
            self.lines.append(line)
        col.addStretch()
        bar = box(QHBoxLayout, panel.bar, spacing=t.GAP)
        self.more = icon_button("down", "Show all 15 waves")
        self.more.setFixedSize(t.LINE_H, t.LINE_H)
        self.more.clicked.connect(self.toggle)
        bar.addWidget(self.more)
        for name, tip in (("copy", "Copy in selected output format"), ("popout", "Pop-out")):
            b = icon_button(name, tip)
            b.setFixedSize(t.LINE_H, t.LINE_H)
            bar.addWidget(b)
        self.panel = panel
        body.addWidget(panel, 1)

        side = box(QVBoxLayout, spacing=t.PAD)
        side.addWidget(Tile("NEW", "plus"))
        side.addWidget(Tile("EDIT", "edit"))
        body.addLayout(side)
        self.expanded = False

    def toggle(self):
        self.expanded = not self.expanded
        for line in self.lines[3:]:
            line.setVisible(self.expanded)
        self.more.setIcon(icon("up" if self.expanded else "down"))
        self.more.setToolTip("Show less" if self.expanded else "Show all 15 waves")
        self.panel.fade.setVisible(not self.expanded)
        full = t.HEADER_H + 2 * t.PAD + 15 * t.LINE_H + 12
        self.setFixedHeight(full if self.expanded else t.WIN_H)
        self.resize(self.width(), self.height())

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(t.QSS)
    w = Home()
    w.setWindowTitle("SpawnTracker preview")
    w.resize(t.WIN_W, t.WIN_H)
    w.setFixedHeight(t.WIN_H)
    w.show()
    if "--shot" in sys.argv:
        app.processEvents()
        w.grab().save("preview.png")
        w.toggle()
        app.processEvents()
        w.grab().save("preview_expanded.png")
        print(w.size(), w.minimumSizeHint())
    else:
        sys.exit(app.exec())
