# ServerCMD

Windows desktop SSH / SFTP client with a CMD-inspired UI for managing multiple servers.

**Author:** [lingxitong](https://github.com/lingxitong)  
**Repo:** [lingxitong/ServerCMD](https://github.com/lingxitong/ServerCMD)

![ServerCMD UI](assets/UI.png)

---

## Download (end users)

No Python required. Download and install on Windows 10 / 11:

| File | Description |
|------|-------------|
| [**ServerCMD-Setup-0.1.0.exe**](https://github.com/lingxitong/ServerCMD/raw/main/release/ServerCMD-Setup-0.1.0.exe) | **Recommended** installer. Run it, then launch from the Start menu. |
| [ServerCMD-Portable-0.1.0.zip](https://github.com/lingxitong/ServerCMD/raw/main/release/ServerCMD-Portable-0.1.0.zip) | Portable build. Extract and run `ServerCMD.exe`. |

### Quick start

1. Download the **Setup** installer above.
2. Double-click `ServerCMD-Setup-0.1.0.exe` and finish the wizard.
3. Open **ServerCMD** from the Start menu, add a server, then use SSH / file transfer.

> If Windows SmartScreen shows “Unknown publisher”: choose **More info** → **Run anyway** (common for unsigned apps).

The package does **not** include any server credentials. User data is stored in `%APPDATA%\ServerCMD\`.

---

## Features

- Multi-server list with groups, search, and connection status
- Multiple SSH sessions (tabs, split views, tile layout)
- Dual-pane file transfer (local ↔ remote, remote ↔ remote)
- Resume / skip-existing transfer options
- Background transfer tasks (close the panel without killing the job)
- Unified title bar (drag to move) with rounded frameless window
- **18 UI themes** (glass, pixel, CMD, Nord, ocean, matcha, and more)
- Credentials encrypted locally (not stored in plain text)

## Data location

| Path | Content |
|------|---------|
| `%APPDATA%\ServerCMD\servers.json` | Server list |
| `%APPDATA%\ServerCMD\settings.json` | App settings |
| `%APPDATA%\ServerCMD\known_hosts` | SSH host keys |

## Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+N` | New server |
| `Ctrl+Shift+S` | New file transfer |
| `Ctrl+Shift+T` | Cycle theme |
| `Ctrl+Shift+1..5` | Layout modes |
| `Tab` | Shell completion (in terminal) |

---

## For developers

### Requirements

- Windows 10 / 11
- Python 3.10+
- Dependencies: see `requirements.txt`

### Run from source

```bat
pip install -r requirements.txt
python main.py
```

Or double-click `run.bat`.

### Build Windows installer

```bat
build_release.bat
```

Outputs under `release/`:

| File | Description |
|------|-------------|
| `ServerCMD-Setup-0.1.0.exe` | Installer |
| `ServerCMD-Portable-0.1.0.zip` | Portable zip |

## License

Apache-2.0
