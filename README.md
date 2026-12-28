# ClipLog

A small Windows tray app that remembers what you copy, so copied text isn't lost.

## Use it

Needs Windows and Python 3.12 or newer.

```
pip install -r requirements.txt
python cliplog.py
```

Look for the clipboard icon in the system tray. Click an entry in its menu to copy it again. Press any key to skip the intro, or set `NO_BANNER=1` to turn it off.

## What it does

- Checks the clipboard twice a second on a background thread and skips repeats
- Shows the last 25 entries in the tray menu
- Saves the history as one JSON line per entry in `%LOCALAPPDATA%\ClipLog`
- Can start with Windows, from its own menu

## Before you use it

The history is plain text on your computer, and **it includes any password you copy**. Use Clear Log in the menu to empty it. Nothing is sent anywhere.

## License

© 2026 James Stewart. All rights reserved. You can read it and try it, but please don't reuse or sell it. See [LICENSE](LICENSE).
