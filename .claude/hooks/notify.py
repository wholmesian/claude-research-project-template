"""Notification hook: Claude가 승인이나 입력을 기다릴 때 데스크톱 알림을 띄운다.

Windows는 PowerShell 풍선 알림(추가 모듈 없음), macOS는 osascript, Linux는 notify-send.
알림 프로세스는 분리해서 띄우고 곧바로 끝낸다. 실패해도 아무것도 막지 않는다(fail-open).
끄기: 환경변수 CLAUDE_NOTIFY=off
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hooklib import read_input  # noqa: E402


def _clean(s: str, limit: int) -> str:
    s = "".join(ch for ch in s if ch >= " ")
    return s[:limit]


def _windows(title: str, msg: str) -> None:
    t = title.replace("'", "''")
    m = msg.replace("'", "''")
    script = (
        "Add-Type -AssemblyName System.Windows.Forms;"
        "Add-Type -AssemblyName System.Drawing;"
        "$n=New-Object System.Windows.Forms.NotifyIcon;"
        "$n.Icon=[System.Drawing.SystemIcons]::Information;"
        f"$n.BalloonTipTitle='{t}';$n.BalloonTipText='{m}';"
        "$n.Visible=$true;$n.ShowBalloonTip(6000);Start-Sleep -Seconds 7;$n.Dispose()"
    )
    flags = 0x08000000 | 0x00000008  # CREATE_NO_WINDOW | DETACHED_PROCESS
    subprocess.Popen(
        ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=flags, close_fds=True,
    )


def main() -> None:
    if os.environ.get("CLAUDE_NOTIFY", "").lower() == "off":
        return
    data = read_input()
    msg = _clean(str(data.get("message") or "Claude needs attention"), 200)
    title = _clean(str(data.get("title") or "Claude Code"), 60)
    project = os.path.basename(os.environ.get("CLAUDE_PROJECT_DIR") or str(data.get("cwd") or ""))
    if project:
        title = _clean(f"{title} · {project}", 60)
    system = platform.system()
    if system == "Windows":
        _windows(title, msg)
    elif system == "Darwin":
        esc = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')  # noqa: E731
        subprocess.Popen(["osascript", "-e", f'display notification "{esc(msg)}" with title "{esc(title)}"'],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif shutil.which("notify-send"):
        subprocess.Popen(["notify-send", title, msg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
