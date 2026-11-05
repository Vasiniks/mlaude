<div align="center">

<!-- logo -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="120" height="120" role="img" aria-label="mlaude">
  <rect width="120" height="120" rx="28" fill="#16212d"/>
  <g transform="translate(18,18) scale(0.7)">
    <path d="M20.08 13.21C20.19 13.35 20.57 13.75 20.77 14.03C20.97 14.32 21.15 14.61 21.3 14.9C21.45 15.19 21.58 15.49 21.67 15.79C21.76 16.08 21.83 16.38 21.87 16.67C21.9 16.96 21.91 17.25 21.89 17.53C21.87 17.81 21.82 18.08 21.74 18.34C21.66 18.6 21.56 18.85 21.42 19.08C21.29 19.32 21.14 19.54 20.96 19.74C20.78 19.94 20.57 20.12 20.34 20.29C20.12 20.45 19.87 20.59 19.6 20.71C19.34 20.83 19.05 20.93 18.75 21C18.45 21.07 18.14 21.12 17.81 21.15C17.49 21.17 17.15 21.16 16.8 21.13C16.46 21.1 16.1 21.05 15.74 20.96C15.39 20.88 15.03 20.77 14.67 20.64C14.31 20.5 13.94 20.34 13.59 20.15C13.23 19.96 12.88 19.75 12.54 19.51C12.19 19.28 11.85 19.02 11.53 18.74C11.2 18.46 10.89 18.15 10.59 17.83C10.29 17.51 10 17.17 9.74 16.82C9.47 16.46 9.21 16.08 8.99 15.71C8.76 15.34 8.49 14.78 8.39 14.6M7.54 6.94C7.6 6.78 7.77 6.25 7.91 5.93C8.05 5.61 8.21 5.31 8.39 5.04C8.57 4.76 8.77 4.5 8.97 4.28C9.18 4.05 9.41 3.84 9.64 3.67C9.87 3.49 10.12 3.34 10.37 3.22C10.63 3.1 10.89 3 11.15 2.94C11.41 2.88 11.69 2.84 11.95 2.84C12.22 2.84 12.49 2.86 12.75 2.92C13.02 2.98 13.28 3.06 13.54 3.18C13.79 3.29 14.04 3.43 14.28 3.6C14.51 3.77 14.74 3.97 14.95 4.2C15.16 4.42 15.36 4.67 15.55 4.94C15.73 5.21 15.89 5.51 16.04 5.82C16.19 6.13 16.32 6.47 16.42 6.82C16.53 7.17 16.61 7.54 16.68 7.92C16.74 8.3 16.78 8.69 16.79 9.09C16.81 9.49 16.8 9.91 16.77 10.32C16.74 10.74 16.68 11.16 16.6 11.58C16.52 12.01 16.42 12.43 16.29 12.85C16.16 13.27 16.01 13.69 15.84 14.1C15.66 14.5 15.46 14.92 15.25 15.3C15.04 15.68 14.7 16.19 14.59 16.37M8.38 20.93C8.2 20.97 7.67 21.09 7.32 21.12C6.98 21.16 6.63 21.17 6.31 21.15C5.98 21.14 5.66 21.09 5.35 21.03C5.05 20.96 4.76 20.87 4.49 20.75C4.22 20.64 3.97 20.5 3.74 20.34C3.51 20.19 3.3 20.01 3.11 19.81C2.92 19.61 2.76 19.39 2.62 19.17C2.49 18.94 2.37 18.69 2.29 18.43C2.21 18.17 2.15 17.9 2.12 17.63C2.09 17.35 2.09 17.06 2.12 16.77C2.15 16.48 2.21 16.18 2.3 15.89C2.38 15.6 2.5 15.3 2.64 15C2.79 14.71 2.96 14.42 3.16 14.13C3.36 13.85 3.58 13.57 3.83 13.31C4.08 13.04 4.36 12.78 4.66 12.54C4.95 12.29 5.28 12.06 5.62 11.85C5.96 11.63 6.32 11.43 6.69 11.25C7.07 11.07 7.46 10.91 7.87 10.77C8.27 10.63 8.7 10.5 9.12 10.4C9.55 10.31 9.99 10.23 10.43 10.17C10.87 10.12 11.33 10.09 11.76 10.08C12.2 10.07 12.81 10.11 13.02 10.12" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
</svg>

# mlaude

**one Claude session · three backends · same workflow**

[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-stdlib%20only-3776AB.svg)](router/router.py)
[![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-lightgrey.svg)](#quick-start)

*mlaude (aka **multiclaude**) — route your Claude Code session to the best model for the job, without leaving the same tool and command.*

</div>

---

## What it does

| Model prefix | Backend | How |
|:---:|---|---|
| `muse-*` | **Meta** `api.meta.ai` | Responses API (`prompt_cache_key`), `/v1/messages` fallback |
| `oc-*` | **OpenCode** `opencode.ai` | OpenAI-compat chat; free tier via local `opencode serve` |
| `claude-*` | **Anthropic** `api.anthropic.com` | byte-for-byte pass-through, streamed |

A tiny **stdlib-only Python** localhost proxy on `127.0.0.1:8787` — no Docker, no npm, no pip. Plus a web dashboard at `/ui` for keys, connections, models, logs, and a best-effort tray icon (`pystray` + `Pillow`).

---

## Why

Different tasks want different models. `muse-spark-1.3` gives you **1M context**. OpenCode gives you **free-tier models**. Anthropic gives you your regular login. mlaude lets you switch between them mid-session by just picking a different model — the router handles the translation so skills, tools, and context stay intact.

## Quick start

**macOS / Linux:**

```bash
curl -fsSL https://raw.githubusercontent.com/Vasiniks/mlaude/main/install.sh | bash
```

**Windows (native PowerShell — recommended):**

```powershell
irm https://raw.githubusercontent.com/Vasiniks/mlaude/main/install.ps1 | iex
```

**Windows — WSL2 (only if Claude Code itself runs inside WSL):**

Run the macOS/Linux line *inside* Ubuntu. Otherwise skip it — native is lighter and recommended. Never run both installers at once (two routers would fight over port 8787).

The installer:

1. Copies `router/` + `app/` to `~/.local/share/claude-router/`
2. Asks for your **Meta API key** once → Keychain (`meta-model-api`) on Mac, user env var `META_API_KEY` on Windows
3. Autostarts the proxy on `127.0.0.1:8787` (LaunchAgent on Mac, Scheduled Task at logon on Windows)
4. Merges `config/claude-settings.snippet.json` into `~/.claude/settings.json` (backup at `settings.json.bak-mlaude`): sets `ANTHROPIC_BASE_URL`, 1M context, the `muse-spark-1.3-contributor` picker entry, and skill overrides

Then **restart Claude Code** and pick `Muse Spark 1.3 (contributor)` from the model picker.

---

## CLI

The installer adds a persistent `mlaude` alias (new terminals — Mac: `~/.zshrc`/`~/.bashrc`, Windows: `$PROFILE`):

```bash
mlaude status          # router up? autostart? key? log tail
mlaude start           # start now
mlaude stop            # stop now (keeps login autostart)
mlaude restart         # stop + start (picks up key changes)
mlaude sync            # fetch OpenCode models into the picker
mlaude keys            # masked key status; `keys set <svc>` stores one
mlaude open            # open the dashboard in your browser
mlaude auto            # ensure start-at-login (idempotent)
mlaude auto off        # disable login autostart
mlaude auto sync off   # disable daily model sync job
mlaude uninstall [--keys]  # remove everything (+ keys with --keys)
mlaude help
```

> `ROUTER_PORT=8788 mlaude status` checks a different port.  
> Never re-run `curl|bash` / `irm|iex` to revive it — `mlaude start` / `mlaude auto` heals it from the installed copy.

---

## Models

### Adding any model

`add-model.py` registers any model ID in the picker (stdlib only, cross-platform):

```bash
# add + make active
python3 add-model.py --model muse-spark-1.3-contributor \
    --label "Muse Spark 1.3 (contributor)" \
    --description "Meta, 1M context, via local router" --use

# add without switching, list entries
python3 add-model.py --model claude-opus-4-6 --label "Opus 4.6"
python3 add-model.py --list
```

Backs up settings first, never duplicates (re-running updates the entry), preserves everything else. Restart Claude Code to see new entries. Only `muse-*` IDs route to Meta — anything else goes to Anthropic, so the ID you add decides the backend.

### OpenCode models (`oc-*`)

```bash
mlaude keys set opencode   # store the key (prompts, never echoed)
mlaude sync                # register free models as oc-<id>
mlaude sync --prune        # …and drop stale oc- entries
```

Free `*-free` models go through your **local OpenCode app** (`opencode serve --service`), so OpenCode's gateway sees a genuine client — no billing, no key needed for free tier. Direct HTTPS to `opencode.ai` is only a fallback for billed keys.

Each `oc-` turn creates a short-lived OpenCode session, prompts it, and deletes it — replies come back as plain text, so **tool use is not supported** on the `oc-` path and turns take ~15–30s.

- `mlaude keys` shows masked presence for `meta`, `opencode`, `anthropic`. Anthropic is an optional override — when empty, Anthropic traffic uses your Claude Code login untouched.
- `jev-1.13-free` is deliberately never registered — Jev is a decision endpoint, not a chat model.
- Hosts/paths can be overridden with `OC_HOST` / `OC_PATH` env vars.

---

## Dashboard

`mlaude open` or open `http://127.0.0.1:8787/ui` in your browser.

- Status tiles with a live connection ring + restart button
- Masked key management + custom key slots (e.g. a second OpenCode key — add, activate, restart)
- Connection editing, model table + sync-now button
- Log tail, restart control
- Apple-style design with light/dark support; served directly by the router, no extra server

> Keys are cached per process — restart the router after changing them.

---

## Verify

```bash
./verify.sh        # Mac / Linux
.\verify.ps1       # Windows
```

| # | Probe | Proves |
|---|-------|--------|
| 1 | `GET /` contains `Anthropic API` | router is up, pass-through alive |
| 2 | `claude-*` POST → `401` (no key) | Anthropic forward path works |
| 3 | `muse-spark-1.3` POST → `200` + `"type":"message"` | Meta Responses→Messages translation works |
| 4 | `stop_sequences` POST → `200` + `"type":"message"` | unmappable params are sanitized, not failed |

Offline translator unit tests (no router, key, or network needed):

```bash
python3 router/test_translator.py
```

---

## How it works

```
Claude Code  →  127.0.0.1:8787  →  route_for(model)
                                     ├─ muse-* → muse_responses.py → api.meta.ai
                                     │              Responses API + prompt_cache_key=claude-code (24h)
                                     │              merge_embedded_tools(), media sources,
                                     │              stall guard 180s, stream 900s, ping 10s
                                     ├─ oc-*   → oc_chat.py / oc_local.py → opencode.ai / local
                                     │              spoofs opencode/2.0.29 UA, OpenAI SSE → Anthropic stream
                                     │              free tier: subprocess session.create/prompt/remove
                                     └─ else   → api.anthropic.com (byte-for-byte, streamed)
                /ui + /api/* → dashboard (api.py + ui.html)
```

**Skills are shared, not split.** The proxy never filters tools — `merge_embedded_tools()` re-attaches tool definitions carried inside extension blocks, and unknown block types degrade to text (logged to stderr) instead of failing the turn. All backends see the same skills/context; only the transport changes.

**Context = 1M.** The settings snippet sets `CLAUDE_CODE_MAX_CONTEXT_TOKENS=1000000`. Meta turns use `prompt_cache_key=claude-code` + 24h retention so repeated prefixes bill as cached input.

**The one diff from the live machine:** `router/router.py` is byte-identical to the proven Mac install except `meta_key()` checks `META_API_KEY` env first, then Keychain — that's what makes Windows work with zero new dependencies. Everything else (schema fixes, TTL stripping, stall/ping guards, stream translation) is untouched.

---

## Project layout

```
mlaude/
  assets/logo.svg                          # brand mark (trefoil knot)
  router/
    router.py                              # main proxy — ThreadingHTTPServer
    muse_responses.py                      # Anthropic ↔ Meta Responses translator
    oc_chat.py                             # Anthropic ↔ OpenAI/OpenCode translator
    oc_local.py                            # free-tier via local opencode service
    keys.py / connections.py               # key store + endpoint overrides
    sync.py                                # model-list picker sync
    api.py / ui.html                       # dashboard backend + page
    test_*.py                              # offline unit tests
  app/
    main.py                                # unified app: router child + optional tray
    tray.py                                # system tray icon (pystray + Pillow, best-effort)
  config/claude-settings.snippet.json       # Claude settings merged by installer
  launchagents/com.user.claude-router*.plist
  windows/claude-router*.xml
  install.sh / install.ps1
  mlaude.sh / mlaude.ps1
  verify.sh / verify.ps1
  add-model.py
```

---

## Uninstall

```bash
mlaude uninstall [--keys]   # --keys also clears Keychain / env entries
```

<details>
<summary>Manual removal (if the CLI is gone)</summary>

**macOS:**

```bash
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.user.claude-router.plist 2>/dev/null \
  || launchctl unload ~/Library/LaunchAgents/com.user.claude-router.plist
rm ~/Library/LaunchAgents/com.user.claude-router.plist
rm -rf ~/.local/share/claude-router
# restore settings: cp ~/.claude/settings.json.bak-mlaude ~/.claude/settings.json
```

**Windows:**

```powershell
Unregister-ScheduledTask -TaskName ClaudeRouter -Confirm:$false
Remove-Item -Recurse "$env:USERPROFILE\.local\share\claude-router"
[Environment]::SetEnvironmentVariable('META_API_KEY', $null, 'User')
```

</details>

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Meta API key not found (502)` | Re-run installer and paste key, or set `META_API_KEY` env + restart router |
| `invalid_api_key / Unauthorized` | Stored key is wrong. Clear + repaste from https://developers.meta.ai, then reinstall |
| Port in use | `ROUTER_PORT=8788 ./install.sh` and update `ANTHROPIC_BASE_URL` |
| `muse via messages (fallback: …)` in logs | Translator hit something unmappable — fell back to Meta `/v1/messages`. Normal |
| `muse: dropped stop_sequences / server tool …` | Router sanitized a param Meta can't serve. Degraded but working by design |
| `401 invalid x-api-key` on fallback but `200` on normal | Key is Responses-scoped; router keeps turns on Responses path automatically |
| `prompt is too long` | Claude Code compacts and retries automatically |
| Re-running installer | Safe — fully idempotent. On Windows, stop any manually-started router first |

**Clear a bad key:**

- Mac: `security delete-generic-password -a "$USER" -s meta-model-api`
- Windows: `[Environment]::SetEnvironmentVariable('META_API_KEY', $null, 'User')` + `$env:META_API_KEY = $null`

**Logs:** Mac `~/Library/Logs/claude-router.log`, Windows `%USERPROFILE%\.local\share\claude-router\router.log`

---

## Security

- Binds `127.0.0.1` only — never expose to a network
- No secrets in this repo — key lives in Keychain / User env, backup is local-only
- Public-repo safe: `router/`, installers, plist/XML templates, config snippets, and docs contain no tokens

---

## License

MIT — see [LICENSE](LICENSE)
