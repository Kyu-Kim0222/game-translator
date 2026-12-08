"""FR-17: 처음 실행할 때 이 프로그램을 어떻게 쓰는지 알려 주는 안내 창. 메뉴 "사용법 보기"로 다시 볼 수 있다."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout

GUIDE = """
<h2>게임 번역기에 오신 걸 환영해요!</h2>
<p>게임 화면의 <b>영어</b>를 읽어서, 그 자리에 <b>한국어 번역</b>을 덮어 보여 줘요.<br>
번역은 내 컴퓨터 안에서 무료로 해요. 화면을 인터넷으로 보내지 않아요.</p>

<h3>1. 준비</h3>
<p>게임을 <b>창 모드</b>나 <b>테두리 없는 창 모드</b>로 하세요. 전체화면에서는 번역이 안 보일 수 있어요.<br>
작업 표시줄 오른쪽 아래의 파란 <b>"번"</b> 아이콘이 번역기예요. (안 보이면 <b>^</b> 를 눌러 보세요)</p>

<h3>2. 번역은 알아서 돼요</h3>
<p>화면이 바뀌고 잠깐 멈추면 자동으로 번역해요. 바로 번역하고 싶으면 <b>F9</b>를 누르세요.</p>

<h3>3. 단축키</h3>
<table cellpadding="4">
<tr><td><b>F9</b></td><td>지금 화면 번역 / 한 번 더 누르면 번역 지우기</td></tr>
<tr><td><b>Esc</b></td><td>번역 멈추고 지우기</td></tr>
<tr><td><b>F7</b></td><td>번역할 영역을 마우스로 고르기 (그 안만 번역해서 더 빨라요)<br>
한 번 더 누르면 영역을 풀고 화면 전체를 번역해요</td></tr>
<tr><td><b>F8</b></td><td>누르고 있는 동안 원래 영어 보기</td></tr>
<tr><td><b>F10</b></td><td>번역이 이상할 때 누르세요. 화면이 <b>문서\\게임번역기_문제저장</b>에 저장돼요.<br>
그 폴더를 만든 사람에게 보내 주면 고쳐서 새 버전을 올려 줘요.</td></tr>
</table>

<h3>4. "번" 아이콘</h3>
<p><b>왼쪽 클릭</b>: 번역 켜기/끄기 (끄면 아이콘이 회색이 돼요)<br>
<b>오른쪽 클릭</b>: 게임 고르기, 자동 번역, 모델 크기, 모드팩 미리 번역, 사용법 보기, 프로그램 끄기</p>

<h3>5. 마인크래프트 모드팩을 한다면</h3>
<p>메뉴의 <b>"모드팩 미리 번역하기"</b>로 모드팩 폴더를 고르면, 퀘스트·아이템 글을 미리 번역해 둬서 게임 중에 바로 떠요.</p>
"""


class Welcome(QDialog):
    def __init__(self):
        super().__init__(None, Qt.WindowStaysOnTopHint)
        self.setWindowTitle("게임 번역기 사용법")
        text = QLabel(GUIDE)
        text.setTextFormat(Qt.RichText)
        text.setWordWrap(True)
        ok = QPushButton("알겠어요, 시작할게요!")
        ok.clicked.connect(self.accept)
        layout = QVBoxLayout(self)
        layout.addWidget(text)
        layout.addWidget(ok)
        self.setMinimumWidth(620)
