"""Check the packaged app's startup windows on a disposable Windows runner."""

import subprocess
import sys
import time
from ctypes import POINTER, WINFUNCTYPE, byref, c_int, create_unicode_buffer, windll
from ctypes.wintypes import BOOL, DWORD, HWND, LPARAM, LPWSTR
from pathlib import Path

user = windll.user32
CALLBACK = WINFUNCTYPE(BOOL, HWND, LPARAM)
user.EnumWindows.argtypes = (CALLBACK, LPARAM)
user.GetWindowThreadProcessId.argtypes = (HWND, POINTER(DWORD))
user.IsWindowVisible.argtypes = (HWND,)
user.GetWindowTextW.argtypes = (HWND, LPWSTR, c_int)


def visible_titles(pid):
    titles = []

    @CALLBACK
    def inspect(window, _arg):
        owner = DWORD()
        user.GetWindowThreadProcessId(window, byref(owner))
        if owner.value == pid and user.IsWindowVisible(window):
            title = create_unicode_buffer(256)
            user.GetWindowTextW(window, title, len(title))
            if title.value:
                titles.append(title.value)
        return True

    user.EnumWindows(inspect, 0)
    return titles


def main(path):
    with subprocess.Popen([str(Path(path).resolve())]) as proc:
        try:
            until = time.monotonic() + 15
            while time.monotonic() < until:
                if proc.poll() is not None:
                    raise SystemExit(
                        f"Packaged Blip exited unexpectedly: {proc.returncode}"
                    )
                titles = visible_titles(proc.pid)
                if "Blip mascot" in titles:
                    break
                time.sleep(0.1)
            else:
                raise SystemExit("No visible packaged mascot window.")
            time.sleep(0.8)
            titles = visible_titles(proc.pid)
            assert titles == ["Blip mascot"], (
                f"Expected only the mascot, got {titles!r}"
            )
            print(
                "PASS: packaged EXE shows only Blip mascot; no cloud or tools on launch."
            )
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)


if __name__ == "__main__":
    main(sys.argv[1])
