# Local Backend Installer — Design Spec
Date: 2026-05-04

## Overview

Allow users to install and run the full ChatBot-Agent backend locally via a downloadable installer, accessed through a guided entry point in the cloud-hosted Web UI. Local mode unlocks all skills (file_ops, shell, etc.) that are disabled on the cloud backend.

## Target Users & Platforms

- Non-technical general users
- Mac (`.pkg`/`.dmg`), Windows (`.exe`), Linux (shell script `install.sh`)

## Architecture

Two deployments, one codebase, differentiated by environment variable:

```
Cloud Deployment
  FastAPI backend (local skills disabled) + React frontend
  User visits https://yourapp.com
  Entry point: /install page guides user to download local version

Local Deployment (installed on user machine)
  FastAPI backend (all skills enabled) + React frontend (same dist)
  User visits http://localhost:8000/ui
  First launch: setup wizard for API keys
```

An env var `BACKEND_MODE=cloud|local` (default: `local`) controls which skills are loaded. Cloud deployment sets `BACKEND_MODE=cloud` to disable `shell`, `file_ops`, and other local-only skills.

## Components

### 1. Frontend — Install Guide Page

**New files:**
```
frontend/src/components/install/
├── InstallPage.tsx           # OS detection + download button + step guide
├── LocalBackendDetector.tsx  # Polls localhost:8000/health every 3s
└── InstallSteps.tsx          # Step-by-step instructions (download → install → configure → launch)
```

**New route:** `/install` → `InstallPage`
**Sidebar:** Add "本地安装" entry linking to `/install`

`InstallPage` logic:
1. Read `navigator.userAgent` / `navigator.platform` to detect OS
2. Show the correct download button (Mac / Windows / Linux)
3. Show numbered install steps with status indicators
4. `LocalBackendDetector` polls `http://localhost:8000/health` every 3 seconds
5. When local backend is detected: show "打开本地版 →" button linking to `http://localhost:8000/ui`

### 2. Backend — Health Endpoint + Static File Serving + Setup Wizard

**`GET /health`** (already exists or trivial to add):
```json
{ "status": "ok", "mode": "local" | "cloud" }
```
Returns CORS header `Access-Control-Allow-Origin: *` so the cloud-hosted frontend can poll it from a different origin.

**Static file serving** — backend serves `frontend/dist/` under `/ui`:
```python
app.mount("/ui", StaticFiles(directory="frontend/dist", html=True), name="ui")
```

**`GET /ui/setup`** — first-launch wizard (React route `/setup`):
- Form fields for `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`, `TAVILY_API_KEY`
- On submit: `POST /setup/save-keys` writes values to local `.env` file
- Redirects to `/ui/` on success

**`POST /setup/save-keys`** — writes API keys to `.env`:
- Only available when `BACKEND_MODE=local`
- Validates keys are non-empty before writing

**Skill gating** — in `skill_registry.py`, skip loading local-only skills when `BACKEND_MODE=cloud`:
```python
LOCAL_ONLY_SKILLS = {"file_ops", "shell"}
if settings.backend_mode == "cloud" and skill_name in LOCAL_ONLY_SKILLS:
    continue
```

### 3. Packaging

```
packaging/
├── build.sh          # 1) npm run build  2) PyInstaller bundle
├── mac/
│   └── package.sh    # Wrap PyInstaller output into .pkg using pkgbuild
├── windows/
│   └── installer.iss # Inno Setup script → .exe
└── linux/
    └── install.sh    # curl-able install script: downloads tar.gz, extracts, creates systemd service
```

**Bundle contents (Mac & Windows):**
- Embedded Python (via PyInstaller `--onedir`)
- Backend source + dependencies
- `frontend/dist/` static files
- Default `.env.example`

**On first launch (Mac/Windows):**
- Check if `.env` exists and has API keys
- If not: open `http://localhost:8000/ui/setup` in default browser

**Linux install.sh flow:**
1. Download `chatbot-agent-linux-x64.tar.gz` from release URL
2. Extract to `~/.local/share/chatbot-agent/`
3. Create `~/.local/bin/chatbot-agent` launcher script
4. Print: "Run `chatbot-agent start` then open http://localhost:8000/ui"

## Data Flow

### Cloud user discovers local install
```
User visits https://yourapp.com
  → Sees sidebar "本地安装" link
  → /install page loads, JS detects OS
  → Shows download button for correct platform
  → User downloads installer, runs it
  → Installer starts backend on localhost:8000
  → /install page polls localhost:8000/health (CORS allowed)
  → Detects local backend → shows "打开本地版" button
  → User clicks → browses to http://localhost:8000/ui
```

### First-time local backend launch
```
Installer runs backend
  → Backend checks .env for API keys
  → Keys missing → backend opens browser to http://localhost:8000/ui/setup
  → User fills in keys → POST /setup/save-keys → .env written
  → Redirect to http://localhost:8000/ui
  → Full local experience with all skills enabled
```

## Error Handling

| Scenario | Handling |
|----------|----------|
| localhost:8000 not reachable | Detector shows "未检测到本地后端，请确认已安装并启动" |
| API key save fails (permission) | Setup wizard shows error, suggests running with sudo or checking file permissions |
| Skill load error in local mode | Log warning, skip that skill, continue startup (existing behavior) |
| Cloud frontend can't reach localhost (browser blocks mixed content) | Warn user to access cloud site via HTTP not HTTPS, or switch to local URL directly |
| User visits /setup on cloud mode | Return 403 Forbidden |

## Security

- `/setup/save-keys` only accepts requests from `localhost` (check `request.client.host`)
- Local backend binds to `127.0.0.1` only (not `0.0.0.0`) so it is not accessible from the network; the installer's launch script passes `--host 127.0.0.1` to uvicorn, overriding the default in `main.py`
- `/health` is the only endpoint with `Access-Control-Allow-Origin: *`; all other endpoints restrict CORS to same-origin

## Testing

- Unit test: skill gating — verify `BACKEND_MODE=cloud` excludes `file_ops` and `shell`
- Unit test: `/setup/save-keys` returns 403 when `BACKEND_MODE=cloud`
- Unit test: `/health` returns correct `mode` field
- Integration test: full setup wizard flow (missing .env → fill keys → redirect)
- Manual: download installer on each platform, verify end-to-end flow

## Git Branch

All work on branch: `feature/local-backend-installer`

## Out of Scope

- Auto-update of the local backend
- Multi-user local deployments
- Code signing / notarization of installers (can be added later)
- Cloud backend AI inference proxying to local (Approach C)
