# ClipLog

A small Windows tray app that remembers what you copy, so copied text isn't lost.

```text
                           _________
                    .__################L_.
                __#########################_
             _J##############################.
            J#################################
            """""""7##########################[
          __J###L______  '"""""###############'
          """"7#############___     J#F7#####F
           ______. """""""""' __J#_#F'  ]#"""
       ._J############L__J##########L   J#_.
     .J##################"  ]########L_#####L
    .#########################################.
    ###"""""7##################################L
    ###.  ._J###################################L
    ###L ]#######################################L
    7### ]########################################[
    '###.'#########################################
     7#"'  """####################################F
     .___.  .__.J################################F'
 .__'7####_#####################################"
 7##['""  """#################################"
  "'                 ]#####################F"
                     J##################""
                     ##############"""
                     '""""""""'
```

## Use it

Needs Windows and Python 3.12 or newer.

```
pip install -r requirements.txt
python cliplog.py
```

Look for the clipboard icon in the system tray. Click an entry in its menu to copy it again.

## What it does

- Checks the clipboard twice a second on a background thread and skips repeats
- Shows the last 25 entries in the tray menu
- Saves the history as one JSON line per entry in `%LOCALAPPDATA%\ClipLog`
- Can start with Windows, from its own menu

## Before you use it

The history is plain text on your computer, and **it includes any password you copy**. Use Clear Log in the menu to empty it. Nothing is sent anywhere.

The tool opens with a short intro. On Windows, press any key to skip it. Set `NO_BANNER=1` to turn it off.

## License

Copyright (c) 2026 James Stewart (DevSlade). All rights reserved. You're welcome to read it and try it, but not to reuse or sell it. See [LICENSE](LICENSE).

More of my work: [jamesstewartdev.github.io](https://jamesstewartdev.github.io/)
