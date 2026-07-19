# ServerCMD

Windows desktop SSH / SFTP client with a CMD-inspired UI for managing multiple servers.

**Author:** [lingxitong](https://github.com/lingxitong)  
**Repo:** [lingxitong/ServerCMD](https://github.com/lingxitong/ServerCMD)

---

## Download / 下载安装（普通用户）

不需要安装 Python。Windows 10 / 11 直接下载安装即可：

| 文件 | 说明 |
|------|------|
| [**ServerCMD-Setup-0.1.0.exe**](https://github.com/lingxitong/ServerCMD/raw/main/release/ServerCMD-Setup-0.1.0.exe) | **推荐**：安装版，双击安装后开始菜单启动 |
| [ServerCMD-Portable-0.1.0.zip](https://github.com/lingxitong/ServerCMD/raw/main/release/ServerCMD-Portable-0.1.0.zip) | 绿色版：解压后运行 `ServerCMD.exe` |

### 使用步骤

1. 点击上表下载 **Setup** 安装包  
2. 双击 `ServerCMD-Setup-0.1.0.exe` 完成安装  
3. 从开始菜单打开 **ServerCMD**，添加服务器后即可 SSH / 传文件  

> 若 Windows 弹出「未知发布者 / SmartScreen」提示：选择「更多信息」→「仍要运行」（应用未做代码签名时常见）。

安装包**不包含**任何服务器账号密码。用户数据保存在：`%APPDATA%\ServerCMD\`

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
