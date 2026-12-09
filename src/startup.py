"""FR-11: 켜는 방식 — 직접 켜기 / 컴퓨터 켤 때 자동 / Steam 켤 때 같이.

- 컴퓨터 켤 때·Steam 켤 때: Windows 시작 프로그램(현재 사용자 레지스트리 Run)에 등록한다. 관리자 권한이 필요 없다.
- Steam 켤 때: 컴퓨터를 켜면 번역이 꺼진 채로 기다리다가, steam.exe가 보이면 켜고 사라지면 다시 끈다.
게임 폴더·Steam 폴더에는 아무것도 쓰지 않는다 (CLAUDE.md 제약).
"""
import ctypes
import sys
import winreg
from ctypes import wintypes

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "GameTranslator"
MODES = {"manual": "직접 켜기", "boot": "컴퓨터 켤 때 자동으로", "steam": "Steam 켤 때 같이"}


def can_register():
    """설치 파일(exe)로 실행 중일 때만 시작 프로그램에 등록할 수 있다 (개발용 python 실행은 안 함)."""
    return getattr(sys, "frozen", False)


def apply(mode):
    """켜는 방식에 맞게 시작 프로그램 등록을 넣거나 뺀다."""
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if mode == "manual":
            try:
                winreg.DeleteValue(key, NAME)
            except FileNotFoundError:
                pass
        else:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, f'"{sys.executable}"')


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]


def is_running(exe_name):
    """해당 이름의 프로그램이 켜져 있는지 (예: steam.exe). 프로그램 목록만 훑어서 가볍다."""
    kernel32 = ctypes.windll.kernel32
    snap = kernel32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(entry)
    try:
        ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.lower() == exe_name:
                return True
            ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
        return False
    finally:
        kernel32.CloseHandle(snap)
