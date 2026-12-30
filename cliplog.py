# Copyright (c) 2026 James Stewart (LogicalCapybara). All rights reserved. See LICENSE.
"""ClipLog: clipboard history in the Windows system tray."""
import json
import os
import sys
import threading
import time
import winreg
from collections import deque
from datetime import datetime

import pyperclip
import pystray
from PIL import Image, ImageDraw

import banner

MENU_ITEMS = 25
LABEL_CHARS = 60
POLL_SECONDS = 0.5

# Not in the code folder, so a clipboard history never gets shared or synced by accident.
DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "ClipLog")
LOG_FILE = os.path.join(DATA_DIR, "clipboard_log.jsonl")
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "ClipLog"

entries = deque(maxlen=500)
lock = threading.Lock()


def load_log():
    if not os.path.exists(LOG_FILE):
        return
    with open(LOG_FILE, encoding="utf-8") as f:
        for line in f:
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue  # a half-written line, from a crash or power cut


def save(entry):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_clipboard():
    try:
        return pyperclip.paste() or ""
    except pyperclip.PyperclipException:
        return ""  # another program has the clipboard open, so try again next time


def watch_clipboard(icon):
    last = read_clipboard()
    while True:
        time.sleep(POLL_SECONDS)
        text = read_clipboard()
        if not text or text == last:
            continue
        last = text
        entry = {"timestamp": datetime.now().isoformat(), "text": text}
        with lock:
            entries.append(entry)
        try:
            save(entry)
        except OSError as e:
            print(f"Couldn't save to the log: {e}")
        icon.update_menu()  # Windows keeps showing the old menu without this


def label(entry):
    text = " ".join(entry["text"].split())
    if len(text) > LABEL_CHARS:
        text = text[:LABEL_CHARS - 3] + "..."
    return f"{entry['timestamp'][11:19]} | {text}"


def copy_again(text):
    return lambda icon, item: pyperclip.copy(text)


def open_log(icon, item):
    if os.path.exists(LOG_FILE):
        os.startfile(LOG_FILE)


def clear_log(icon, item):
    with lock:
        entries.clear()
    open(LOG_FILE, "w").close()


def starts_with_windows(item=None):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, APP_NAME)
        return True
    except FileNotFoundError:
        return False


def toggle_startup(icon, item):
    enabled = starts_with_windows()
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.DeleteValue(key, APP_NAME)
            return
        # pythonw has no console window, so nothing flashes up at sign-in
        python = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if not os.path.exists(python):
            python = sys.executable
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{python}" "{os.path.abspath(__file__)}"')


def menu():
    with lock:
        newest = list(entries)[::-1]
    if newest:
        for entry in newest[:MENU_ITEMS]:
            yield pystray.MenuItem(label(entry), copy_again(entry["text"]))
    else:
        yield pystray.MenuItem("(nothing copied yet)", None, enabled=False)
    yield pystray.Menu.SEPARATOR
    yield pystray.MenuItem(f"Entries: {len(newest)}", None, enabled=False)
    yield pystray.MenuItem("Open Log File", open_log)
    yield pystray.MenuItem("Clear Log", clear_log)
    yield pystray.Menu.SEPARATOR
    yield pystray.MenuItem("Run on Startup", toggle_startup, checked=starts_with_windows)
    yield pystray.MenuItem("Quit", lambda icon, item: icon.stop())


def tray_icon():
    img = Image.new("RGB", (64, 64), "#1a1a2e")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([12, 8, 52, 56], radius=4, fill="#16213e", outline="#0f3460", width=2)
    draw.rounded_rectangle([22, 4, 42, 16], radius=3, fill="#e94560")
    for y in (22, 30, 38, 46):
        draw.line([(18, y), (46, y)], fill="#0f3460", width=2)
    return img


def main():
    banner.show("ClipLog: clipboard history for Windows")
    os.makedirs(DATA_DIR, exist_ok=True)
    load_log()
    icon = pystray.Icon(APP_NAME, tray_icon(), "ClipLog: clipboard history", menu=pystray.Menu(menu))
    threading.Thread(target=watch_clipboard, args=(icon,), daemon=True).start()
    print(f"ClipLog is running in the system tray. History: {LOG_FILE}")
    icon.run()


if __name__ == "__main__":
    main()
