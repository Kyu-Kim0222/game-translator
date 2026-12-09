"""FR-17: 처음 실행할 때 이 프로그램을 어떻게 쓰는지 알려 주는 안내 창. 메뉴 "사용법 보기"로 다시 볼 수 있다.

"뭐라노?" 비둘기 아이콘과 같은 테마: 보라→연보라 그라데이션 배경, 진한 갈색 굵은 테두리의 흰 말풍선 카드,
노란 키보드 키 모양 단축키, 노란 시작 버튼.
"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                               QVBoxLayout, QWidget)

from src import icons

# 아이콘 그림에서 뽑은 색
INK, BUBBLE, BG_TOP, BG_BOTTOM, YELLOW, PIGEON = "#3D1D1E", "#FFFEFB", "#DBA0FE", "#C2B5FB", "#FFD54F", "#A39DBF"
STYLE = f"""
QDialog {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {BG_TOP}, stop:1 {BG_BOTTOM}); }}
QLabel {{ color: {INK}; font-family: 'Malgun Gothic'; font-size: 16px; background: transparent; }}
QLabel#title {{ font-size: 40px; font-weight: 900; color: {INK}; }}
QLabel#subtitle {{ font-size: 15px; color: {INK}; background: {BUBBLE}; border: 2.5px solid {INK};
                  border-radius: 16px; padding: 8px 12px; }}
QLabel#cardTitle {{ font-size: 19px; font-weight: 900; color: {INK}; }}
QLabel#key {{ background: {YELLOW}; border: 2.5px solid {INK}; border-bottom: 5px solid {INK};
             border-radius: 9px; font-size: 16px; font-weight: 900; color: {INK}; }}
QFrame#card {{ background: {BUBBLE}; border: 2.5px solid {INK}; border-radius: 20px; }}
QPushButton {{ background: {YELLOW}; color: {INK}; border: 2.5px solid {INK}; border-bottom: 5px solid {INK};
              border-radius: 16px; padding: 14px; font-family: 'Malgun Gothic'; font-size: 19px; font-weight: 900; }}
QPushButton:hover {{ background: #FFC928; }}
QScrollArea, QWidget#content {{ background: transparent; border: none; }}
"""
WIDTH = 720  # 안내 창 폭 (처음 그림 화면도 같은 폭)

def max_height():
    """창 높이는 화면(작업 표시줄 뺀 영역)의 90%까지만."""
    return int(QGuiApplication.primaryScreen().availableGeometry().height() * 0.9)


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

        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(icons.pixmap(124))
        titles = QVBoxLayout()
        titles.addWidget(QLabel("뭐라노?", objectName="title"))
        titles.addWidget(_text("영어 몰라도 괜찮아요! 게임 화면의 영어를 읽어서, 그 자리에 한국어로 덮어 보여 줘요.<br>"
                               "번역은 내 컴퓨터 안에서 무료로 해요. 화면을 인터넷으로 보내지 않아요.", "subtitle"))
        header.addWidget(logo)
        header.addSpacing(10)
        header.addLayout(titles, 1)

        keys = QGridLayout()
        keys.setHorizontalSpacing(12)
        keys.setVerticalSpacing(4)
        for row, (key, desc) in enumerate(SHORTCUTS):
            cap = QLabel(key, objectName="key")
            cap.setAlignment(Qt.AlignCenter)
            cap.setFixedSize(68, 40)
            keys.addWidget(cap, row, 0, Qt.AlignLeft | Qt.AlignVCenter)
            keys.addWidget(_text(desc), row, 1, Qt.AlignVCenter)
            keys.setRowMinimumHeight(row, 48)  # 키 모양(테두리 포함)이 위아래로 겹치지 않게
        keys.setColumnStretch(1, 1)

        # 내용은 스크롤 영역 안에: 화면이 작은 PC(예: 1080p)에서도 창이 화면 밖으로 넘치지 않게
        content = QWidget(objectName="content")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 22, 24, 8)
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

        scroll = QScrollArea()
        scroll.setWidget(content)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        bottom = QVBoxLayout()
        bottom.setContentsMargins(24, 6, 24, 20)
        bottom.addWidget(start)
        outer.addLayout(bottom)

        layout.addStretch(1)  # 창이 내용보다 크면 남는 공간은 맨 아래로
        content.setFixedWidth(WIDTH)
        # 글이 줄바꿈된 뒤의 실제 높이 (sizeHint는 줄바꿈 전 기준이라 너무 크게 나온다)
        need = layout.totalHeightForWidth(WIDTH) + start.sizeHint().height() + 44
        self.resize(WIDTH + 2, min(need, max_height()))
