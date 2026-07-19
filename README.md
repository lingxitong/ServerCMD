# ServerCMD

Windows desktop SSH / SFTP client with a CMD-inspired UI for managing multiple servers.

**Author:** [lingxitong](https://github.com/lingxitong)  
**Repo:** [lingxitong/ServerCMD](https://github.com/lingxitong/ServerCMD)

## Features

- Multi-server list with groups, search, and connection status
- Multiple SSH sessions (tabs, split views, tile layout)
- Dual-pane file transfer (local ↔ remote, remote ↔ remote)
- Resume / skip-existing transfer options
- Background transfer tasks (close the panel without killing the job)
- Unified title bar (drag to move) with rounded frameless window
- **18 UI themes** (glass, pixel, CMD, Nord, ocean, matcha, and more)
- Credentials encrypted locally (not stored in plain text)

## Requirements

- Windows 10 / 11
- Python 3.10+ (for running from source)
- Dependencies: see `requirements.txt`

## Run from source

```bat
pip install -r requirements.txt
python main.py
```

Or double-click `run.bat`.

## Build Windows installer

```bat
build_release.bat
```

Outputs (under `release/`):

| File | Description |
|------|-------------|
| `ServerCMD-Setup-0.1.0.exe` | Installer (recommended) |
| `ServerCMD-Portable-0.1.0.zip` | Portable zip |

The package does **not** include any server IPs, usernames, or passwords. User data is stored in `%APPDATA%\ServerCMD\`.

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

## License

Apache-2.0
