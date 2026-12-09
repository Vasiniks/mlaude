#!/usr/bin/env python3
"""mlaude sync: keep the Claude Code model picker current.

Two sources, both on by default:
  * OpenCode: free chat models become oc-<id> entries.
  * Meta: the newest Muse chat model of each family and mode
    (muse-wonder-1.0, muse-spark-1.3, muse-spark-1.3-contributor,
    muse-ember-1.1, ...) become muse-<id> entries, and the context limit
    (CLAUDE_CODE_MAX_CONTEXT_TOKENS) is raised to Muse's full window if it
    is lower. New Muse releases show up on the next sync with no code change.

Stdlib only. Usage:
    python3 router/sync.py [--settings PATH] [--prune] [--dry-run]
                           [--models-url URL] [--key KEY] [--skip-oc]
                           [--meta-url URL] [--meta-key KEY] [--skip-muse]

Defaults: settings ~/.claude/settings.json, OpenCode list from
https://<OC_HOST><OC_MODELS_PATH> with the stored OpenCode key, Meta list
from https://api.meta.ai/v1/models with the stored Meta key (skipped with a
note when no Meta key is stored).
Writes atomically (temp + rename) with a .bak-mlaude-sync backup.
`jev-1.13-free` is skipped: Jev is a decision endpoint, not a chat model.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import urllib.request
import urllib.error

try:
    import keys
    import connections
except ImportError:  # also runnable from inside router/
    from router import keys  # noqa: F401
    from router import connections  # noqa: F401

OC_HOST = os.environ.get("OC_HOST", "opencode.ai")
OC_MODELS_PATH = os.environ.get("OC_MODELS_PATH", "/inference/v1/models")
BACKUP_SUFFIX = ".bak-mlaude-sync"
# Decision endpoint, not a chat model: never routed, never registered.
JEV_EXCLUDE = {"jev-1.13-free"}

META_MODELS_URL = os.environ.get("META_MODELS_URL",
                                 "https://api.meta.ai/v1/models")
# Meta lists no context size per model; its docs give every Muse chat model
# (Wonder, Spark, Ember) a 1,048,576-token window. Bump this if Meta does.
MUSE_CONTEXT = 1048576
CONTEXT_ENV = "CLAUDE_CODE_MAX_CONTEXT_TOKENS"
# Meta also lists non-chat models under muse-*; families containing any of
# these words are never registered.
MUSE_NON_CHAT = ("image", "voice", "transcribe", "embed", "tts")
# Models switched off in the dashboard; sync never re-adds them.
PREFS_FILE = os.path.join(os.path.expanduser("~"), ".config", "mlaude",
                          "picker.json")
_MUSE_ID = re.compile(r"^muse-([a-z][a-z-]*?)-(\d+(?:\.\d+)*)(?:-([a-z][a-z0-9-]*))?$")


class SyncError(Exception):
    pass


def fetch_models(models_url, auth=None):
    """GET the model list, return [id, ...]. Raises SyncError."""
    return [m["id"] for m in fetch_model_list(models_url, auth)]


def fetch_model_list(models_url, auth=None):
    """GET the model list, return its raw entries ({"id", "name", "limit",
    ...}). Raises SyncError."""
    headers = {"accept": "application/json",
               # The list endpoint refuses urllib's default UA.
               "User-Agent": "mlaude/2 (free-model sync)"}
    if auth:
        headers["authorization"] = auth
    req = urllib.request.Request(models_url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.load(resp)
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise SyncError("model list fetch failed: %s" % e)
    try:
        data = payload["data"]
        for m in data:
            m["id"]
        return data
    except (KeyError, TypeError, AttributeError) as e:
        raise SyncError("unexpected model list shape: %s" % e)


def filter_free(ids):
    """Free chat models, minus the Jev decision endpoint."""
    return [i for i in ids
            if isinstance(i, str) and i.endswith("-free")
            and i not in JEV_EXCLUDE]


def oc_available(listing, has_key=False):
    """OpenCode chat models this install can use: every free one, plus the
    paid ones when an OpenCode key is stored. Jev and non-chat models
    (embeddings, ...) are never included."""
    out = []
    for m in listing:
        i = m.get("id") if isinstance(m, dict) else None
        if not isinstance(i, str) or i in JEV_EXCLUDE:
            continue
        if m.get("type") not in (None, "chat"):
            continue
        if i.endswith("-free") or has_key:
            out.append(i)
    return out


def prefs_path(path=None):
    return path or os.environ.get("MLAUDE_PICKER_FILE") or PREFS_FILE


def load_excluded(path=None):
    """Model ids switched off in the dashboard."""
    try:
        with open(prefs_path(path), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return set()
    ex = data.get("exclude") if isinstance(data, dict) else None
    return set(i for i in ex if isinstance(i, str)) if isinstance(ex, list) else set()


def save_excluded(excluded, path=None):
    p = prefs_path(path)
    parent = os.path.dirname(p)
    if parent:
        os.makedirs(parent, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=parent or None, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"exclude": sorted(excluded)}, f, indent=2)
        os.replace(tmp, p)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def short_ctx(n):
    """1048576 -> 1M, 262144 -> 256K, 200000 -> 200K."""
    for unit, size in (("M", 1048576), ("K", 1024), ("M", 1000000), ("K", 1000)):
        if n >= size and n % size == 0:
            return "%d%s" % (n // size, unit)
    return "%dK" % round(n / 1000.0)


def describe(source, context):
    """Brief picker description: source plus context window."""
    if isinstance(context, int) and context > 0:
        return "%s · %s context (%s)" % (source, short_ctx(context),
                                          format(context, ","))
    return source


def pretty_id(model_id):
    """Fallback display name: deepseek-v4.1-flash-free -> Deepseek V4.1 Flash."""
    base = model_id[:-5] if model_id.endswith("-free") else model_id
    return " ".join(w[:1].upper() + w[1:] for w in base.split("-") if w)


def entry_for(model_id, info=None):
    """Picker entry for an OpenCode model. `info` is its model-list entry:
    its display name becomes the label and its context the description."""
    info = info if isinstance(info, dict) else {}
    name = (info.get("name") or "").strip()
    if name.lower().endswith(" free"):
        name = name[:-5].rstrip()
    context = (info.get("limit") or {}).get("context")
    free = model_id.endswith("-free")
    return {"model": "oc-" + model_id, "label": name or pretty_id(model_id),
            "description": describe("OpenCode free" if free else "OpenCode",
                                    context)}


def _parse_muse(model_id):
    """(family, version tuple, mode) for a Muse chat id, else None."""
    m = _MUSE_ID.match(model_id) if isinstance(model_id, str) else None
    if not m:
        return None
    family, version, mode = m.group(1), m.group(2), m.group(3) or ""
    if any(w in family for w in MUSE_NON_CHAT):
        return None
    return family, tuple(int(p) for p in version.split(".")), mode


def muse_chat_ids(ids):
    """Every Muse chat model id in a Meta model list."""
    return [i for i in ids if _parse_muse(i)]


def latest_muse(ids):
    """Newest Muse chat id per (family, mode), sorted."""
    best = {}
    for i in ids:
        p = _parse_muse(i)
        if not p:
            continue
        family, version, mode = p
        cur = best.get((family, mode))
        if cur is None or version > cur[0]:
            best[(family, mode)] = (version, i)
    return sorted(i for _, i in best.values())


def muse_entry(model_id):
    family, version, mode = _parse_muse(model_id)
    label = "Muse %s %s" % (family.replace("-", " ").title(),
                             ".".join(str(v) for v in version))
    if mode:
        label += " (%s)" % mode.replace("-", " ")
    return {"model": model_id, "label": label,
            "description": describe("Meta", MUSE_CONTEXT)}


def apply_sync(model_ids, settings_path, prune=False, info=None, exclude=None):
    """Merge oc- entries into the picker. `info` maps id -> model-list entry
    (name, context); picker ids in `exclude` are skipped. Returns diff
    {"added": [...], "updated": [...], "pruned": [...]} (model ids)."""
    info, exclude = info or {}, exclude or set()
    entries = [entry_for(i, info.get(i)) for i in model_ids
               if "oc-" + i not in exclude]
    return _merge(entries, settings_path, prefix="oc-", prune=prune,
                  keep=set(e["model"] for e in entries))


def apply_muse(meta_ids, settings_path, prune=False, exclude=None):
    """Merge the newest Muse chat models into the picker and raise the
    context limit to MUSE_CONTEXT if lower. With prune, drops muse- entries
    Meta no longer lists at all (older versions still listed are kept)."""
    exclude = exclude or set()
    entries = [muse_entry(i) for i in latest_muse(meta_ids) if i not in exclude]
    return _merge(entries, settings_path, prefix="muse-", prune=prune,
                  keep=set(muse_chat_ids(meta_ids)),
                  min_env={CONTEXT_ENV: MUSE_CONTEXT})


def _merge(entries, settings_path, prefix, prune, keep, min_env=None):
    wanted = {e["model"]: e for e in entries}
    cur, before = _read_settings(settings_path)
    picker = cur.setdefault("modelPicker", {})
    options = picker.setdefault("options", [])
    # A label already used by another source's model (e.g. OpenCode's free
    # muse-ember-1.1 vs Meta's) gets the source appended so the picker
    # never shows two identical names.
    if prefix == "oc-":
        taken = set(o.get("label") for o in options if isinstance(o, dict)
                    and not str(o.get("model", "")).startswith(prefix))
        for e in wanted.values():
            if e["label"] in taken:
                e["label"] += " (OpenCode)"
    diff = {"added": [], "updated": [], "pruned": []}
    for i, o in enumerate(options):
        if isinstance(o, dict) and o.get("model") in wanted:
            fresh = wanted.pop(o["model"])
            if o != fresh:
                options[i] = fresh
                diff["updated"].append(fresh["model"])
    for model in sorted(wanted):
        options.append(wanted[model])
        diff["added"].append(model)
    if prune:
        kept_options = []
        for o in options:
            m = o.get("model") if isinstance(o, dict) else None
            if (isinstance(m, str) and m.startswith(prefix)
                    and m not in keep):
                diff["pruned"].append(m)
            else:
                kept_options.append(o)
        picker["options"] = kept_options
    env_changed = False
    for name, floor in (min_env or {}).items():
        env = cur.setdefault("env", {})
        try:
            have = int(str(env.get(name, "")).strip())
        except ValueError:
            have = 0
        if have < floor:
            env[name] = str(floor)
            env_changed = True
    if any(diff.values()) or env_changed:
        _write_settings(cur, before, settings_path)
    return diff


def _read_settings(settings_path):
    """(parsed settings, raw text or None when the file doesn't exist)."""
    if not os.path.exists(settings_path):
        return {}, None
    with open(settings_path, encoding="utf-8") as f:
        before = f.read()
    try:
        return json.loads(before), before
    except ValueError as e:
        raise SyncError("%s is not valid JSON: %s" % (settings_path, e))


def _write_settings(cur, before, settings_path):
    """Back up the old text, then write atomically (temp + rename)."""
    if before is not None:
        with open(settings_path + BACKUP_SUFFIX, "w", encoding="utf-8") as f:
            f.write(before)
    parent = os.path.dirname(settings_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=parent or None, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(cur, f, indent=2)
        os.replace(tmp, settings_path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def set_picker(settings_path, prefs=None, include=(), exclude=()):
    """Switch models on or off in the picker by hand (the dashboard).

    include: [{"model", "label", "context"}] for muse-/oc- ids. Muse labels
    are rebuilt from the id; OpenCode ones come from the given display name
    and context. exclude: model ids to remove. Switched-off ids are
    remembered in the prefs file so sync won't bring them back; switching
    one on again forgets that. Returns {"added": [...], "removed": [...]}."""
    entries = []
    for item in include or ():
        m = item.get("model") if isinstance(item, dict) else None
        if isinstance(m, str) and _parse_muse(m):
            entries.append(muse_entry(m))
        elif isinstance(m, str) and m.startswith("oc-") and len(m) > 3:
            ctx = item.get("context")
            entries.append(entry_for(m[3:], {
                "name": item.get("label") or "",
                "limit": {"context": ctx if isinstance(ctx, int) else None}}))
        else:
            raise SyncError("can only switch muse- and oc- models: %r" % (m,))
    drop = set(i for i in exclude or () if isinstance(i, str))
    cur, before = _read_settings(settings_path)
    options = cur.setdefault("modelPicker", {}).setdefault("options", [])
    out = {"added": [], "removed": []}
    have = set(o.get("model") for o in options if isinstance(o, dict))
    kept = []
    for o in options:
        if isinstance(o, dict) and o.get("model") in drop:
            out["removed"].append(o["model"])
        else:
            kept.append(o)
    for e in entries:
        if e["model"] not in have and e["model"] not in drop:
            kept.append(e)
            out["added"].append(e["model"])
    cur["modelPicker"]["options"] = kept
    if out["added"] or out["removed"]:
        _write_settings(cur, before, settings_path)
    excluded = load_excluded(prefs)
    after = (excluded | drop) - set(e["model"] for e in entries)
    if after != excluded:
        save_excluded(after, prefs)
    return out


def catalog(oc_listing, meta_ids, settings_path, has_oc_key=False, excluded=()):
    """Everything each provider offers, for the dashboard's model chooser.

    {"meta": [...], "opencode": [...], "anthropic": [...]}; each item is a
    picker entry plus "context", "in_picker" and "excluded", with "newest"
    on Muse models and "free"/"usable" on OpenCode ones. Anthropic lists the
    picker's own non-muse/oc entries (Anthropic publishes no list here)."""
    cur, _ = _read_settings(settings_path)
    options = [o for o in (cur.get("modelPicker") or {}).get("options") or []
               if isinstance(o, dict) and isinstance(o.get("model"), str)]
    picked = set(o["model"] for o in options)
    excluded = set(excluded or ())
    newest = set(latest_muse(meta_ids or []))

    def muse_key(i):
        family, version, mode = _parse_muse(i)
        return (family, mode, tuple(-v for v in version))
    meta = []
    for i in sorted(muse_chat_ids(meta_ids or []), key=muse_key):
        e = muse_entry(i)
        e.update(context=MUSE_CONTEXT, newest=i in newest,
                 in_picker=i in picked, excluded=i in excluded)
        meta.append(e)
    opencode = []
    for m in oc_listing or []:
        i = m.get("id") if isinstance(m, dict) else None
        if not isinstance(i, str) or i in JEV_EXCLUDE or m.get("type") not in (None, "chat"):
            continue
        e = entry_for(i, m)
        free = i.endswith("-free")
        ctx = (m.get("limit") or {}).get("context")
        e.update(context=ctx if isinstance(ctx, int) else None, free=free,
                 usable=free or bool(has_oc_key), in_picker=e["model"] in picked,
                 excluded=e["model"] in excluded)
        opencode.append(e)
    opencode.sort(key=lambda e: (not e["free"], e["label"].lower()))
    anthropic = [dict(o, in_picker=True) for o in options
                 if not o["model"].startswith(("muse-", "oc-"))]
    return {"meta": meta, "opencode": opencode, "anthropic": anthropic}


def default_settings_path():
    return os.path.join(os.path.expanduser("~"), ".claude", "settings.json")


def _report(name, diff):
    print("%s: +%d ~%d -%d (%s)" % (
        name, len(diff["added"]), len(diff["updated"]), len(diff["pruned"]),
        ", ".join(diff["added"] + diff["updated"]) or "no changes"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sync OpenCode and Muse models.")
    ap.add_argument("--settings", default=default_settings_path())
    ap.add_argument("--prune", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--models-url", default=None, help="OpenCode model list")
    ap.add_argument("--key", default=None, help="OpenCode key")
    ap.add_argument("--skip-oc", action="store_true")
    ap.add_argument("--meta-url", default=None, help="Meta model list")
    ap.add_argument("--meta-key", default=None)
    ap.add_argument("--skip-muse", action="store_true")
    ap.add_argument("--prefs", default=None,
                    help="switched-off models file (default ~/.config/mlaude/picker.json)")
    args = ap.parse_args(argv)
    rc = 0
    excluded = load_excluded(args.prefs)

    if not args.skip_oc:
        key = (args.key or "").strip() or keys.get_key("opencode")
        # Free-tier list is public: the key is optional, sent when present.
        auth = ("Bearer " + key) if key else None
        url = args.models_url
        if not url:
            cfg = connections.effective()
            url = "https://" + cfg["oc_host"] + cfg["oc_models_path"]
        try:
            listing = fetch_model_list(url, auth)
            info = {m["id"]: m for m in listing}
            ids = oc_available(listing, has_key=bool(key))
            if args.dry_run:
                print("would register %d models: %s"
                      % (len(ids), ", ".join("oc-" + i for i in ids) or "(none)"))
            else:
                _report("sync", apply_sync(ids, args.settings, prune=args.prune,
                                           info=info, exclude=excluded))
        except SyncError as e:
            print("error: %s" % e, file=sys.stderr)
            rc = 1

    if not args.skip_muse:
        key = (args.meta_key or "").strip() or keys.get_key("meta")
        if not key:
            print("muse: skipped (no Meta key stored; `mlaude keys set meta`)")
            return rc
        try:
            ids = fetch_models(args.meta_url or META_MODELS_URL,
                               "Bearer " + key)
            if args.dry_run:
                print("would register %s" % (", ".join(latest_muse(ids)) or "(none)"))
            else:
                _report("muse", apply_muse(ids, args.settings, prune=args.prune,
                                           exclude=excluded))
        except SyncError as e:
            print("error: muse: %s" % e, file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
