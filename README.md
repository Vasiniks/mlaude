<div align="center">

<img src="assets/logo.svg" width="240" alt="mlaude logo">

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

Different tasks want different models. Every Muse model (`muse-wonder-1.0`, `muse-spark-1.3`, `muse-ember-1.1`) gives you **1M context** (1,048,576 tokens). OpenCode gives you **free-tier models**. Anthropic gives you your regular login. mlaude lets you switch between them mid-session by just picking a different model — the router handles the translation so skills, tools, and context stay intact.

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
4. Merges `config/claude-settings.snippet.json` into `~/.claude/settings.json` (backup at `settings.json.bak-mlaude`): sets `ANTHROPIC_BASE_URL`, max context (1,048,576), the latest Muse picker entries, and skill overrides

Then **restart Claude Code** and pick `Muse Spark 1.3 (contributor)` from the model picker.

---

## CLI

The installer adds a persistent `mlaude` alias (new terminals — Mac: `~/.zshrc`/`~/.bashrc`, Windows: `$PROFILE`):

```bash
mlaude status          # router up? autostart? key? log tail
mlaude start           # start now
mlaude stop            # stop now (keeps login autostart)
mlaude restart         # stop + start (picks up key changes)
mlaude sync            # fetch OpenCode free + newest Muse models into the picker
mlaude keys            # masked key status; `keys set <svc>` stores one
mlaude open            # open the dashboard in your browser
mlaude update          # pull the latest mlaude from GitHub, restart, re-sync models
mlaude auto            # ensure start-at-login (idempotent)
mlaude auto off        # disable login autostart
mlaude auto sync off   # disable daily model sync job
mlaude uninstall [--keys]  # remove everything (+ keys with --keys)
mlaude help
```

> `ROUTER_PORT=8788 mlaude status` checks a different port.  
> Never re-run `curl|bash` / `irm|iex` to revive it — `mlaude start` / `mlaude auto` heals it from the installed copy.

### Updating

```bash
mlaude update
```

Downloads the latest router, dashboard, tray app and `mlaude` script from GitHub into a staging folder, checks that everything compiles, and only then swaps it in. If anything fails to download or compile, nothing changes. The previous copy is kept in `router.bak/` and `app.bak/` next to the install. It then restarts the router and runs `mlaude sync`, so new Muse and OpenCode models show up too. Keys, `~/.claude/settings.json` and autostart are left alone. `GH_REPO=owner/repo BRANCH=name mlaude update` pulls from a fork or branch (PowerShell: `$env:GH_REPO='owner/repo'; $env:BRANCH='name'; mlaude update`).

> Installs from before `update` existed don't have the command yet: run the installer once more (it keeps your stored keys) and use `mlaude update` from then on.

---

## Models

### Muse models (`muse-*`)

The installer puts the latest Muse model from each family in the picker, all at Meta's full **1,048,576-token** context:

| Model ID | Picker label | Notes |
|---|---|---|
| `muse-wonder-1.0` | Muse Wonder 1.0 | Meta's most capable, for long-horizon agentic coding |
| `muse-spark-1.3-contributor` | Muse Spark 1.3 (contributor) | default; contributor mode |
| `muse-spark-1.3` | Muse Spark 1.3 | standard mode |
| `muse-ember-1.1` | Muse Ember 1.1 | smallest and cheapest, 512K max output |

**Staying current:** `mlaude sync` (and the daily sync job) asks Meta's `/v1/models` for its list and registers the newest Muse chat model of every family and mode, so a new release (say `muse-spark-1.4` or a new family) lands in the picker automatically. It also raises `CLAUDE_CODE_MAX_CONTEXT_TOKENS` to 1,048,576 if it's lower (never lowers it). Image/voice models are skipped. Meta's list carries no context size, so the window is the `MUSE_CONTEXT` constant in `router/sync.py`; bump it there if Meta raises it. `--skip-muse` / `--skip-oc` limit a run to one source; `--prune` also drops `muse-` entries Meta no longer lists.

**Choosing models:** the dashboard's Models page lists every model each provider offers: all Muse versions (newest of each family marked) and every OpenCode chat model. Each one has a switch that adds or removes it from the picker immediately. Models you switch off are remembered in `~/.config/mlaude/picker.json` (override with `MLAUDE_PICKER_FILE`) and sync never adds them back; switching one on again undoes that. `sync.py --prefs PATH` reads a different file.

Older IDs (`muse-spark-1.2`, `muse-spark-1.1`, `muse-ember-1.0`, …) still route fine; add them with `add-model.py` if you want them.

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
mlaude sync                # register every usable model as oc-<id> (free ones need no key)
mlaude sync --prune        # …and drop stale oc- entries
mlaude keys set opencode   # only for paid models (prompts, never echoed)
```

Free `*-free` models go through your **local OpenCode app** (`opencode serve --service`), so OpenCode's gateway sees a genuine client — no billing, no key needed for free tier. Direct HTTPS to `opencode.ai` is only a fallback for billed keys. Sync adds every free chat model, plus the paid ones once an OpenCode key is stored; the dashboard lists the paid ones either way, switched off until there's a key.

Picker entries use OpenCode's display names and context, e.g. **DeepSeek V4.1 Flash** — *OpenCode free · 200K context (200,000)*. A name that clashes with another source's model gets `(OpenCode)` appended.

Each `oc-` turn creates a short-lived OpenCode session, prompts it, and deletes it — replies come back as plain text, so **tool use is not supported** on the `oc-` path and turns take ~15–30s.

- `mlaude keys` shows masked presence for `meta`, `opencode`, `anthropic`. Anthropic is an optional override — when empty, Anthropic traffic uses your Claude Code login untouched.
- `jev-1.13-free` is deliberately never registered — Jev is a decision endpoint, not a chat model.
- Hosts/paths can be overridden with `OC_HOST` / `OC_PATH` env vars.

---

## Dashboard

`mlaude open` or open `http://127.0.0.1:8787/ui` in your browser.

- **Home is the ASCII trefoil**, slowly rocking, with `mlaude` travelling along the knot
- **The knot's arms are the navigation:** click an arm or press ↑ Models · → Keys & Connections · ← Log · ↓/Esc home — the view pans toward that arm and the page slides in (remap via the `TABS` array in `ui.html`)
- **Models:** an expandable section per provider (Meta, OpenCode, Anthropic) listing every available model with its context and an on/off switch; OpenCode has a filter and a free-only switch. **Sync models** adds every usable OpenCode model and the newest of each Muse family, skipping ones you switched off
- Masked keys + custom key slots, OpenCode endpoint editing
- Log tail with auto-refresh, router state + restart
- Coding font only, mlaude blue on black or white (follows system theme); no external requests, works offline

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

**Context = 1M.** The settings snippet sets `CLAUDE_CODE_MAX_CONTEXT_TOKENS=1048576`, the full window Meta lists for every Muse model. Meta turns use `prompt_cache_key=claude-code` + 24h retention so repeated prefixes bill as cached input.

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
