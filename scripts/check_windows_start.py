"""Check the packaged app's startup windows on a disposable Windows runner."""

import subprocess
import sys
import time
from ctypes import POINTER, WINFUNCTYPE, byref, c_int, create_unicode_buffer, windll
from ctypes.wintypes import BOOL, DWORD, HWND, LPARAM, LPWSTR, WPARAM
from pathlib import Path

user = windll.user32
CALLBACK = WINFUNCTYPE(BOOL, HWND, LPARAM)
user.EnumWindows.argtypes = (CALLBACK, LPARAM)
user.GetWindowThreadProcessId.argtypes = (HWND, POINTER(DWORD))
user.IsWindowVisible.argtypes = (HWND,)
user.GetWindowTextW.argtypes = (HWND, LPWSTR, c_int)
user.PostMessageW.argtypes = (HWND, DWORD, WPARAM, LPARAM)
user.PostMessageW.restype = BOOL
WM_CLOSE = 0x0010


def visible_windows(pid):
    windows = {}

    @CALLBACK
    def inspect(window, _arg):
        owner = DWORD()
        user.GetWindowThreadProcessId(window, byref(owner))
        if owner.value == pid and user.IsWindowVisible(window):
            title = create_unicode_buffer(256)
            user.GetWindowTextW(window, title, len(title))
            if title.value:
                windows[title.value] = window
        return True

    user.EnumWindows(inspect, 0)
    return windows


def check_launch(path, check_duplicate=False):
    with subprocess.Popen([path]) as proc:
        try:
            until = time.monotonic() + 15
            while time.monotonic() < until:
                if proc.poll() is not None:
                    raise SystemExit(
                        f"Packaged Blip exited unexpectedly: {proc.returncode}"
                    )
                titles = visible_windows(proc.pid)
                if "Blip mascot" in titles:
                    break
                time.sleep(0.1)
            else:
                raise SystemExit("No visible packaged mascot window.")
            time.sleep(0.8)
            titles = visible_windows(proc.pid)
            assert list(titles) == ["Blip mascot"], (
                f"Expected only the mascot, got {titles!r}"
            )
            if check_duplicate:
                # The second process should return while the first stays visible.
                with subprocess.Popen([path]) as duplicate:
                    try:
                        assert duplicate.wait(timeout=10) == 0
                    finally:
                        if duplicate.poll() is None:
                            duplicate.kill()
                            duplicate.wait(timeout=10)
                assert proc.poll() is None, "Duplicate launch stopped the first instance"
                assert visible_windows(proc.pid) == titles
            assert user.PostMessageW(titles["Blip mascot"], WM_CLOSE, 0, 0)
            assert proc.wait(timeout=10) == 0
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)


def main(path):
    path = str(Path(path).resolve())
    check_launch(path, check_duplicate=True)
    check_launch(path)
    print("PASS: extracted EXE starts one mascot, rejects a duplicate, closes, and relaunches.")


if __name__ == "__main__":
    main(sys.argv[1])
