# All sizes and colours. Change values here to tune the look.
WIN_W, WIN_H = 440, 136
PAD, GAP = 8, 4
LINE_H = 24
TILE_H, HEADER_H, ROW_H, ROW_SEL_H, BTN, ICON, SIDE_W = 38, 36, 36, 52, 28, 16, 96
BG, PANEL, CARD, CARD_SEL = "#080b0f", "#0d1117", "#131920", "#1f2833"
BORDER, TEXT, MUTED = "#222b36", "#d7dce2", "#728496"

GOLD = "#d4af5f"

QSS = f"""
QWidget {{ background: transparent; color: {TEXT}; font-family: "Segoe UI Variable Text", "Segoe UI"; font-size: 13px; }}
#window {{ background: {BG}; }}
#header {{ background: {PANEL}; border-bottom: 1px solid {BORDER}; }}
#title {{ font-weight: 700; }}
#muted {{ color: {MUTED}; font-size: 12px; }}
#vline {{ background: {BORDER}; }}
#segment {{ border: 1px solid {BORDER}; border-radius: 6px; }}
#tab {{ border: none; border-radius: 4px; color: {MUTED}; font-weight: 700; }}
#tab:checked {{ background: {CARD_SEL}; color: {TEXT}; }}
#panel {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 6px; }}
#row {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 6px; }}
#row[selected="true"] {{ background: {CARD_SEL}; border-color: #34465a; }}
#icon, #tile {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 6px; }}
#tileText {{ font-size: 12px; font-weight: 700; }}
#more {{ border: none; color: {MUTED}; font-size: 12px; }}
#title {{ font-weight: 600; letter-spacing: 0.5px; }}
#num {{ color: {GOLD}; font-size: 12px; font-weight: 600; }}
#tab:checked {{ color: {GOLD}; }}
#tile {{ font-weight: 600; letter-spacing: 1px; }}
#icon:hover, #tile:hover {{ border-color: {GOLD}; }}
QPushButton:hover, QToolButton:hover {{ background: {CARD_SEL}; }}
QPushButton:focus, QToolButton:focus {{ border: 1px solid {GOLD}; }}
"""
