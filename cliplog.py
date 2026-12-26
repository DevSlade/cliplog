# Copyright (c) 2026 James Stewart (DevSlade). All rights reserved. See LICENSE.
"""
ClipLog - Clipboard History Manager

A lightweight system tray utility that:
- Monitors clipboard for new text entries
- Logs all clipboard data with timestamps to disk (JSONL)
- Provides a tray menu to browse and re-copy past entries
- Runs on Windows startup via Registry (no .bat files)

Author: James Stewart (DevSlade)
"""

import threading
import time
import json
import os
import sys
import winreg
from datetime import datetime
from collections import deque

import pyperclip
import pystray
from PIL import Image, ImageDraw

import banner

# --- Configuration ---

TRAY_MENU_MAX_ITEMS = 25
TRAY_LABEL_MAX_CHARS = 60
POLL_INTERVAL = 0.5

# Kept out of the code folder so a clipboard history never gets shared or synced by accident.
DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "ClipLog")
os.makedirs(DATA_DIR, exist_ok=True)
LOG_FILE = os.path.join(DATA_DIR, "clipboard_log.jsonl")

REGISTRY_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
REGISTRY_APP_NAME = "ClipLog"

recent_entries: deque = deque(maxlen=500)
entries_lock = threading.Lock()


# --- Persistence ---

def load_existing_log():
    """Load existing log entries into memory on startup."""
    if not os.path.exists(LOG_FILE):
        return
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    recent_entries.append(entry)
                except json.JSONDecodeError:
                    continue
        print(f"Loaded {len(recent_entries)} existing entries from log.")
    except Exception as e:
        print(f"Error loading log file: {e}")


def append_to_log(entry: dict):
    """Append a single entry to the JSONL log file."""
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"Error writing to log: {e}")


# --- Clipboard Monitor ---

def clipboard_monitor():
    """
    Polls the clipboard for new text content.
    Deduplicates consecutive identical copies.
    Logs new entries to disk and memory.
    """
    last_text = ""

    try:
        last_text = pyperclip.paste() or ""
    except Exception:
        last_text = ""

    while True:
        try:
            current_text = pyperclip.paste()

            if current_text and current_text != last_text:
                last_text = current_text

                entry = {
                    "timestamp": datetime.now().isoformat(),
                    "text": current_text,
                }

                with entries_lock:
                    recent_entries.append(entry)

                append_to_log(entry)

                preview = current_text[:80].replace("\n", "\\n")
                print(f"[{entry['timestamp']}] Clipped: {preview}")

        except Exception as e:
            print(f"Clipboard monitor error: {e}")

        time.sleep(POLL_INTERVAL)


# --- Tray Menu Helpers ---

def copy_entry(entry_text):
    """Returns a callback that copies the given text to clipboard."""
    def callback(icon, item):
        try:
            pyperclip.copy(entry_text)
            print(f"Re-copied: {entry_text[:60].replace(chr(10), '\\n')}")
        except Exception as e:
            print(f"Error re-copying: {e}")
    return callback


def truncate_label(text: str, max_len: int = TRAY_LABEL_MAX_CHARS) -> str:
    """Create a clean single-line label for a tray menu entry."""
    label = text.replace("\n", " ").replace("\r", " ").strip()
    if len(label) > max_len:
        label = label[:max_len - 3] + "..."
    return label


def open_log_file(icon, item):
    """Open the log file in the default text editor."""
    try:
        if os.name == "nt":
            os.startfile(LOG_FILE)
        elif sys.platform == "darwin":
            os.system(f'open "{LOG_FILE}"')
        else:
            os.system(f'xdg-open "{LOG_FILE}"')
    except Exception as e:
        print(f"Error opening log file: {e}")


def clear_log(icon, item):
    """Clear the log file and in-memory entries."""
    with entries_lock:
        recent_entries.clear()
    try:
        open(LOG_FILE, "w").close()
        print("Log cleared.")
    except Exception as e:
        print(f"Error clearing log: {e}")


# --- Startup Management (Windows Registry) ---

def get_startup_command():
    """Build the command Windows will run on startup."""
    python_exe = os.path.abspath(sys.executable)
    script_path = os.path.abspath(__file__)

    # Use pythonw.exe so no console window flashes on boot
    pythonw_exe = os.path.join(os.path.dirname(python_exe), "pythonw.exe")
    if not os.path.exists(pythonw_exe):
        pythonw_exe = python_exe

    return f'"{pythonw_exe}" "{script_path}"'


def is_startup_enabled():
    """Check if ClipLog is registered in Windows startup registry."""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY, 0, winreg.KEY_READ)
        winreg.QueryValueEx(key, REGISTRY_APP_NAME)
        winreg.CloseKey(key)
        return True
    except FileNotFoundError:
        return False
    except Exception as e:
        print(f"Error checking startup registry: {e}")
        return False


def toggle_startup(icon, item):
    """Enable or disable running on Windows startup via Registry."""
    if is_startup_enabled():
        # --- Disable ---
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY, 0, winreg.KEY_SET_VALUE)
            winreg.DeleteValue(key, REGISTRY_APP_NAME)
            winreg.CloseKey(key)
            print("Disabled 'Run on Startup' (removed from registry).")
        except Exception as e:
            print(f"Error removing startup registry entry: {e}")
    else:
        # --- Enable ---
        try:
            command = get_startup_command()
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY, 0, winreg.KEY_SET_VALUE)
            winreg.SetValueEx(key, REGISTRY_APP_NAME, 0, winreg.REG_SZ, command)
            winreg.CloseKey(key)
            print(f"Enabled 'Run on Startup'.")
            print(f"  Registry: HKCU\\{REGISTRY_KEY}")
            print(f"  Value   : {REGISTRY_APP_NAME}")
            print(f"  Command : {command}")
        except Exception as e:
            print(f"Error setting startup registry entry: {e}")


# --- Tray Icon ---

def create_tray_image():
    """Create a simple clipboard-themed tray icon."""
    size = 64
    img = Image.new("RGB", (size, size), "#1a1a2e")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([12, 8, 52, 56], radius=4, fill="#16213e", outline="#0f3460", width=2)
    draw.rounded_rectangle([22, 4, 42, 16], radius=3, fill="#e94560", outline="#e94560")
    for y in [22, 30, 38, 46]:
        draw.line([(18, y), (46, y)], fill="#0f3460", width=2)

    return img


def run_tray():
    """Create and run the system tray icon."""

    def menu_factory():
        """Called by pystray each time the menu is opened — always fresh."""
        menu_items = []

        with entries_lock:
            entries_snapshot = list(recent_entries)

        entries_snapshot.reverse()
        shown = entries_snapshot[:TRAY_MENU_MAX_ITEMS]

        if shown:
            for entry in shown:
                ts = entry.get("timestamp", "")
                text = entry.get("text", "")
                try:
                    dt = datetime.fromisoformat(ts)
                    time_str = dt.strftime("%H:%M:%S")
                except Exception:
                    time_str = "??:??:??"
                label = f"{time_str} | {truncate_label(text)}"
                menu_items.append(pystray.MenuItem(label, copy_entry(text)))
        else:
            menu_items.append(
                pystray.MenuItem("(no entries yet)", lambda icon, item: None, enabled=False)
            )

        menu_items.append(pystray.Menu.SEPARATOR)
        menu_items.append(
            pystray.MenuItem(
                f"Entries: {len(entries_snapshot)}",
                lambda icon, item: None,
                enabled=False,
            )
        )
        menu_items.append(pystray.MenuItem("Open Log File", open_log_file))
        menu_items.append(pystray.MenuItem("Clear Log", clear_log))
        menu_items.append(pystray.Menu.SEPARATOR)
        menu_items.append(
            pystray.MenuItem(
                "Run on Startup",
                toggle_startup,
                checked=lambda item: is_startup_enabled(),
            )
        )
        menu_items.append(pystray.MenuItem("Quit", lambda icon, item: icon.stop()))

        return menu_items

    icon = pystray.Icon(
        "ClipLog",
        create_tray_image(),
        "ClipLog — Clipboard History",
        menu=pystray.Menu(menu_factory),
    )

    print("ClipLog running in system tray.")
    icon.run()


# --- Entry Point ---

if __name__ == "__main__":
    banner.show("ClipLog: clipboard history for Windows")
    print("=" * 50)
    print("  ClipLog - Clipboard History Manager")
    print(f"  Log file : {LOG_FILE}")
    print(f"  Python   : {sys.executable}")
    print(f"  Script   : {os.path.abspath(__file__)}")
    print("=" * 50)

    load_existing_log()

    monitor_thread = threading.Thread(target=clipboard_monitor, daemon=True)
    monitor_thread.start()

    run_tray()
