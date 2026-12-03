TotK Save Manager 1.0.0
=======================

A portable desktop tool for The Legend of Zelda: Tears of the Kingdom on the
TotK Recomp port. It manages save profiles, imports saves from Yuzu, Ryujinx
or a Switch dump, and restores backups.

The tool never parses, converts or edits save data. It copies folders and
hashes the bytes (SHA-256) for integrity checks only. It does not understand
the .sav format and does not change a single byte inside a save file.


Requirements
------------
- Windows 10 or 11.
- The TotK Recomp install (the folder that contains totk.exe).
- Python 3.9 or newer with Tk support, or the portable python\ folder that
  can be shipped next to this file.
- A normal writable folder for this tool (not Program Files), because it
  saves config.json and data\ next to totk_saves.py.

Double-click run.bat. It opens the window directly with pythonw.exe; no
console is left open. If Python is not found, run.bat prints a short message.


Settings
--------
The ⚙ Settings button in the top-right corner opens two options. Both are
saved in config.json and remembered next time:

Language
    English, Português (Brasil) or Español. On the very first run the tool
    follows the Windows display language. Changing it updates the window right
    away, with no restart.

On game launch
    Keep window open (locked)  the tool stays visible and keeps watching the
                               game, blocking save changes while it runs.
    Minimize to taskbar       the window goes to the taskbar after the game
                               starts; it still blocks changes.
    Close Save Manager        the tool closes itself once the game is running.
                               Your saves are untouched; reopen it when you
                               want to switch again.


Quick start
-----------
1. Click "Browse..." and pick the folder that contains totk.exe.
   The path is saved in config.json and restored the next time you open the
   tool.
2. The first time, the existing save in profile\save\<account> is registered
   as "Main Profile". Nothing is copied or changed at that point.
3. Use the buttons below the list to switch, create, import or restore.

The green/red pill under the path shows whether the game is closed. While
totk.exe is running every button that writes is disabled, and the tool also
re-checks before each operation.

"Launch Game" turns green when the folder is valid and the game is closed, so
it is easy to see that it is ready. "Refresh" re-reads the profile list and
confirms in the footer ("Profiles refreshed.").

The Playtime column is per profile. The port keeps a single playtime.txt for
the whole install, so the tool records where each profile's count started and
shows only the time played on that profile.


What each button does
---------------------
Switch to Selected Profile
    Backs up the current save, stores it under the active profile, clears
    the game's temporary save folder, then copies the selected profile into
    profile\save\<account>. The copy is verified byte for byte.

Launch Game
    Starts totk.exe from the selected folder.

Create New Profile
    Creates a new profile. Tick the checkbox to start it from a copy of the
    current save, or leave it clear for a fresh start.

Import Save (Yuzu / Ryujinx / Switch)
    Pick any folder that contains a TotK save. The tool searches it (and its
    subfolders) for progress.sav, option.sav and slot_00, checks the layout,
    backs up the current save, imports the folder into profile\save\<account>
    and registers it as a new profile.

Restore Backup
    Lists both this tool's backups (data\backups) and the port's own
    profile\save-backup folders. The current save is backed up before the
    restore. Profiles you deleted also appear here, so nothing is lost.

Right-click a profile (Rename Profile / Delete Profile)
    Rename changes only the name shown in the list. Delete moves the profile
    into the backup list instead of erasing it, so it can be restored later.
    Deleting is not allowed for the profile that is currently in use, and
    both options are disabled while the game runs.


Safety rules
------------
- Writes are refused while totk.exe is running.
- Every switch, import and restore makes a timestamped backup first.
- Every copy is verified with SHA-256; a failed verification leaves the
  original save untouched.
- profile\save-tx is backed up and cleared before a switch or import, so the
  port cannot replay an older transaction over the new files.
- Backups are never deleted automatically.
- Save files are treated as opaque bytes. Nothing is parsed or edited.
- Closing the window is blocked while an operation runs. If the process is
  killed or the power goes out mid-switch, the next start puts the save folder
  back and reports what it recovered.


Where things are stored
-----------------------
config.json          the game folder, language and launch behaviour
data\profiles.json   the profile list and which one is active
data\profiles\       stored copies of inactive profiles
data\backups\        timestamped backups (save\ plus manifest.json)
crash.log            only written if something unexpected fails

The game folder is the only place the tool writes saves. Deleting this tool's
folder does not touch the game or its saves.


Importing a save
----------------
Supported layouts are found automatically:
- Yuzu:    ...\nand\user\save\0000000000000000\0100F2C0115B6000\
- Ryujinx: ...\bis\user\save\0000000000000000\0100F2C0115B6000\
- Switch:  a dump of the title's save data (the folder with progress.sav,
           option.sav and slot_00).

Pick the folder above the save if you are unsure; the tool searches down to
six levels. The imported save keeps the account folder name the port already
uses, so no account id has to be typed.


Disclaimer and Windows SmartScreen
---------------------------------
- This tool is provided as-is, without warranty of any kind. It is an
  unofficial fan-made utility; use it at your own risk and keep a manual
  backup of your saves.

- The release zip embeds a portable Python runtime that is not signed with a
  paid Authenticode certificate, so Windows may show a SmartScreen warning
  ("More info" -> "Run anyway"). You can verify the archive checksum with:

      Get-FileHash .\TotK_SaveManager_1.0.0.zip -Algorithm SHA256

Troubleshooting
---------------
"Launch the game once..."
    The port has not created profile\save\<account> yet. Start the game once,
    close it, then press Refresh.

Actions stay greyed out
    Either no folder is selected, totk.exe is running, or the selected row is
    already the active profile.

The window does not open
    Check crash.log next to totk_saves.py. Running "python totk_saves.py" in a
    terminal shows the same error with a traceback.

Python without Tk
    The official "embeddable" Python zip does not include tkinter. Use the
    portable runtime folder prepared by _build\package.ps1, or a normal
    Python installation from python.org.


Uninstalling
------------
Close the tool and delete its folder. The game keeps its saves in
profile\save, and the port's own backups in profile\save-backup are untouched.
