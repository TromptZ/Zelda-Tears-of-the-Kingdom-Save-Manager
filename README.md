# TotK Save Manager

**A friendly, portable save manager for The Legend of Zelda: Tears of the Kingdom on the TotK Recomp port.** Switch between save profiles, keep a separate playtime for each one, import saves from Yuzu, Ryujinx or a Switch, and bring back backups whenever you need — without ever editing a single byte inside your save files.

![TotK Save Manager](_build/screenshot.png)

## Why you'll like it

- **Multiple profiles, one game folder.** Keep a normal adventure, a Master Mode run and a friend's save side by side, then switch whenever you want.
- **Playtime that makes sense.** The port stores one playtime counter for the whole install. This tool remembers where each profile started, so the list shows the time you actually played on each one.
- **Safe by design.** Every switch, import and restore makes a timestamped backup first and checks the copy with SHA-256. If anything does not match, the original save is left untouched.
- **Import from almost anywhere.** Point it at a Yuzu, Ryujinx or Switch save folder. It finds the real save inside and sets it up for you.
- **Nothing is thrown away.** Deleting a profile moves it into the backup list, so you can restore it later. Backups are never cleaned up automatically.
- **No surprises while playing.** As soon as `totk.exe` is running, every button that writes is disabled. The tool also checks again before each operation.
- **Speaks your language.** English, Português (Brasil) and Español, with automatic detection on the first run.
- **Truly portable.** No installation, no Python needed, no console window. Unzip it and double-click `run.bat`.

## Download and run

1. Open the [Releases](https://github.com/TromptZ/TotK-Save-Manager/releases) page.
2. Download **`TotK_SaveManager_1.0.0.zip`**.
3. Extract it into a normal folder you can write to (for example `Documents\TotK Save Manager`). Avoid `Program Files`.
4. Double-click **`run.bat`**.

That is it. The zip includes a portable Python runtime, so there is nothing else to install.

**SHA-256 of `TotK_SaveManager_1.0.0.zip`:**

```
aaaa43edd4f01057a6d1344dbda392f36b8fc2d14f0f61510f2e23de01a0c5a5
```

> Tip: you can check the file in PowerShell with
> `Get-FileHash .\TotK_SaveManager_1.0.0.zip -Algorithm SHA256`.

## Quick start

1. Click **Browse...** and pick the folder where you installed the TotK Recomp port — the folder that contains `totk.exe`. The path is remembered next time.
2. On the first run, the save already in `profile\save\<account>` is registered as **Main Profile**. Nothing is copied or changed at this point.
3. Use the buttons below the list:

| Button | What it does |
| --- | --- |
| **Switch to Selected Profile** | Backs up the current save, stores it under the active profile, then puts the selected profile in the game folder. The copy is checked byte for byte. |
| **Launch Game** | Starts `totk.exe` from the chosen folder. It turns green when everything is ready. |
| **Create New Profile** | Creates an empty profile, or a copy of the current save if you tick the checkbox. |
| **Import Save (Yuzu / Ryujinx / Switch)** | Finds a save inside the folder you pick, checks its layout, backs up the current save and adds it as a new profile. |
| **Restore Backup** | Lists this tool's backups and the port's own `profile\save-backup` folders. Profiles you deleted show up here too. |

Right-click a profile in the list to **Rename Profile** or **Delete Profile**. Renaming only changes the label. Deleting moves the profile into the backup list and never touches the save that is currently in the game folder. The profile that is in use cannot be deleted, and both options are disabled while the game runs.

## Settings

Click the **⚙ Settings** button in the top-right corner.

- **Language** — English, Português (Brasil) or Español. The first run follows your Windows display language, and changing it updates the whole window immediately.
- **On game launch** — choose what happens after **Launch Game**:
  - *Keep window open (locked)* (default) — stays visible and keeps watching the game.
  - *Minimize to taskbar* — gets out of your way but keeps blocking changes.
  - *Close Save Manager* — closes itself after the game starts. Your saves are untouched.

Both options are saved in `config.json` next to the tool.

## How your saves are protected

- Writes are refused while the game is running, with a clear red status pill.
- Every switch, import and restore creates a timestamped backup before doing anything.
- Every copy is verified with SHA-256. A failed check leaves the original save untouched.
- `profile\save-tx` (the port's half-finished transaction folder) is backed up and cleared before a switch or import.
- Save files are treated as opaque bytes. The tool never parses, converts or edits them.
- Backups and deleted profiles are never removed automatically.
- If Windows crashes or the power goes out in the middle of a switch, the next start restores the live folder and tells you what it recovered.

## Screenshots

| Settings | While the game is running |
| --- | --- |
| ![Settings](_build/screenshot-settings.png) | ![Game running](_build/screenshot-lock.png) |

## Where everything lives

Everything is stored next to `totk_saves.py`, so the tool is easy to move or delete:

```
config.json          game folder, language and launch behaviour
data\profiles.json   profile list and which one is active
data\profiles\       stored copies of inactive profiles
data\backups\        timestamped backups (save\ plus manifest.json)
crash.log            only written if something unexpected fails
```

The game folder is the only place the tool writes saves. Deleting the tool's folder does not touch the game or its saves.

## Requirements

- Windows 10 or 11.
- The TotK Recomp install (the folder that contains `totk.exe`).
- A normal writable folder for the tool. The portable zip does not need Python installed.

## Disclaimer and Windows SmartScreen

- This tool is provided **as is**, without warranty of any kind. It is an unofficial fan-made utility; use it at your own risk and keep a manual backup of your saves.
- The release zip embeds a portable Python runtime that is not signed with a paid Authenticode certificate, so Windows may show a SmartScreen warning. If it does, click **More info** and then **Run anyway**. You can verify the archive checksum with its SHA-256:

```
aaaa43edd4f01057a6d1344dbda392f36b8fc2d14f0f61510f2e23de01a0c5a5
```

## Troubleshooting

**The window does not open**
Check `crash.log` next to `totk_saves.py`. Running `python totk_saves.py` in a terminal shows the same error with more detail.

**Buttons are greyed out**
Either no game folder is selected, the game is running, an operation is still finishing, or the selected row is already the active profile.

**"The game has not created its save folder yet"**
Start the game once, close it, then press **Refresh**.

**"This profile is in use"**
Switch to another profile first, then delete this one.

**Python without Tk (only when running from source)**
The official "embeddable" Python zip does not include tkinter. Use the portable runtime included in the release zip, or a normal Python installation from python.org.

## Running from source

If you prefer to run the tool with your own Python:

```powershell
python totk_saves.py
```

Python 3.9 or newer with Tcl/Tk is required. You can also run the built-in sandbox tests — they never touch a real install:

```powershell
python totk_saves.py --selftest
python totk_saves.py --smoke
```

## Good to know

- This is an unofficial fan tool. It is not affiliated with Nintendo, the TotK Recomp team, Yuzu, Ryujinx or Switch emulator projects.
- The tool only copies folders and hashes bytes. It does not understand the `.sav` format and does not modify save data.
- Bundled Python and Tcl/Tk components are covered by their own licenses; see [`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt).
- `README.txt` inside the zip contains the same help in a plain text file for offline use.
