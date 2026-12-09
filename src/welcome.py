"""FR-17: 처음 실행할 때 이 프로그램을 어떻게 쓰는지 알려 주는 안내 창. 메뉴 "사용법 보기"로 다시 볼 수 있다.

"뭐라노?" 비둘기 테마: 연보라 배경, 진한 갈색 테두리의 크림색 카드, 노란 키보드 키 모양 단축키.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from src import icons

INK, CREAM, LAVENDER, PURPLE, YELLOW = "#2A1113", "#FFF8F0", "#E9DBFF", "#B98CF5", "#FFD966"
STYLE = f"""
QDialog {{ background: {LAVENDER}; }}
QLabel {{ color: {INK}; font-family: 'Malgun Gothic'; font-size: 14px; }}
QLabel#title {{ font-size: 30px; font-weight: 800; color: {INK}; }}
QLabel#subtitle {{ font-size: 14px; color: #5A4A66; }}
QLabel#cardTitle {{ font-size: 16px; font-weight: 800; color: {INK}; }}
QLabel#key {{ background: {YELLOW}; border: 2px solid {INK}; border-bottom: 4px solid {INK};
             border-radius: 8px; font-weight: 800; color: {INK}; }}
QFrame#card {{ background: {CREAM}; border: 2px solid {INK}; border-radius: 18px; }}
QPushButton {{ background: {PURPLE}; color: {INK}; border: 2px solid {INK}; border-bottom: 4px solid {INK};
              border-radius: 14px; padding: 12px; font-family: 'Malgun Gothic'; font-size: 16px; font-weight: 800; }}
QPushButton:hover {{ background: #A877F0; }}
"""

SHORTCUTS = [
    ("F6", "번역 켜기 / 끄기"),
    ("F9", "지금 화면 바로 번역 · 한 번 더 누르면 지우기"),
    ("F7", "번역할 영역 고르기 · 한 번 더 누르면 전체 화면으로"),
    ("F8", "누르고 있는 동안 원래 영어 보기"),
    ("Esc", "번역 멈추고 지우기"),
    ("F10", "번역이 이상할 때 화면 저장 (문서\\뭐라노_문제저장)"),
]


def _card(title, *widgets):
    card = QFrame(objectName="card")
    box = QVBoxLayout(card)
    box.setContentsMargins(18, 14, 18, 16)
    box.setSpacing(8)
    box.addWidget(QLabel(title, objectName="cardTitle"))
    for w in widgets:
        box.addWidget(w) if not isinstance(w, QGridLayout) else box.addLayout(w)
    return card


def _text(html, name=None):
    label = QLabel(html, objectName=name) if name else QLabel(html)
    label.setWordWrap(True)
    label.setTextFormat(Qt.RichText)
    return label


class Welcome(QDialog):
    def __init__(self):
        super().__init__(None, Qt.WindowStaysOnTopHint)
        self.setWindowTitle("뭐라노? 사용법")
        self.setWindowIcon(icons.icon())
        self.setStyleSheet(STYLE)
        self.setMinimumWidth(640)

        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(icons.pixmap(84))
        titles = QVBoxLayout()
        titles.addWidget(QLabel("뭐라노?", objectName="title"))
        titles.addWidget(_text("영어 몰라도 괜찮아요! 게임 화면의 영어를 읽어서, 그 자리에 한국어로 덮어 보여 줘요.<br>"
                               "번역은 내 컴퓨터 안에서 무료로 해요. 화면을 인터넷으로 보내지 않아요.", "subtitle"))
        header.addWidget(logo)
        header.addSpacing(10)
        header.addLayout(titles, 1)

        keys = QGridLayout()
        keys.setHorizontalSpacing(12)
        keys.setVerticalSpacing(10)
        for row, (key, desc) in enumerate(SHORTCUTS):
            cap = QLabel(key, objectName="key")
            cap.setAlignment(Qt.AlignCenter)
            cap.setFixedSize(58, 34)
            keys.addWidget(cap, row, 0, Qt.AlignLeft | Qt.AlignVCenter)
            keys.addWidget(_text(desc), row, 1, Qt.AlignVCenter)
            keys.setRowMinimumHeight(row, 40)  # 키 모양(테두리 포함)이 위아래로 겹치지 않게
        keys.setColumnStretch(1, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        layout.addLayout(header)
        layout.addWidget(_card("① 시작하기", _text(
            "게임을 <b>창 모드</b>나 <b>테두리 없는 창 모드</b>로 하세요. 전체화면에서는 번역이 안 보일 수 있어요.<br>"
            "화면이 바뀌고 잠깐 멈추면 <b>알아서 번역</b>해요.")))
        layout.addWidget(_card("② 단축키", keys))
        layout.addWidget(_card("③ 작업 표시줄의 비둘기", _text(
            "오른쪽 아래 작업 표시줄에 비둘기 아이콘이 있어요. (안 보이면 <b>^</b>를 눌러 보세요) 꺼지면 회색이 돼요.<br>"
            "<b>왼쪽 클릭</b> 번역 켜기/끄기 &nbsp;·&nbsp; <b>오른쪽 클릭</b> 게임 고르기, 자동 번역, 모델 크기, "
            "시작 방식, 사용법 보기, 완전히 지우기, 끄기")))
        layout.addWidget(_card("④ 모드 게임 미리 번역", _text(
            "아이콘 메뉴의 <b>모드팩 미리 번역하기</b>로 모드 게임 폴더를 고르면(지금은 마인크래프트 모드팩), "
            "퀘스트·아이템 글을 미리 번역해 둬서 게임 중에 바로 떠요.")))
        start = QPushButton("알겠어요, 시작!")
        start.setCursor(Qt.PointingHandCursor)
        start.clicked.connect(self.accept)
        layout.addWidget(start)
