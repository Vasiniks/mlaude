#!/usr/bin/env python3
"""Tests for router/sync.py — OpenCode model-list sync into the picker.
Stdlib only. HTTP is exercised via data: URLs (real urlopen, no network).
"""
import http.server
import json
import os
import socket
import sys
import tempfile
import threading
import unittest
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sync


def _bind_ok():
    try:
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        s.close()
    except OSError:
        return False
    return True


def settings_file(initial=None):
    tmp = tempfile.mkdtemp(prefix="mlaude-sync-")
    path = os.path.join(tmp, "settings.json")
    if initial is not None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(initial, f)
    return path


def models_url(payload):
    return "data:application/json," + quote(json.dumps(payload))


class FilterTests(unittest.TestCase):
    def test_keeps_free_drops_rest_and_jev(self):
        ids = ["beam-free", "beam-pro", "jev-1.13-free", "pulse-free"]
        self.assertEqual(sync.filter_free(ids), ["beam-free", "pulse-free"])


class ApplyTests(unittest.TestCase):
    def test_adds_to_empty_settings(self):
        path = settings_file({})
        diff = sync.apply_sync(["beam-free"], path)
        self.assertEqual(diff["added"], ["oc-beam-free"])
        self.assertEqual(diff["pruned"], [])
        cur = json.load(open(path, encoding="utf-8"))
        models = [o["model"] for o in cur["modelPicker"]["options"]]
        self.assertIn("oc-beam-free", models)

    def test_second_run_is_noop_and_writes_nothing(self):
        path = settings_file({})
        sync.apply_sync(["beam-free"], path)
        before = open(path, encoding="utf-8").read()
        diff = sync.apply_sync(["beam-free"], path)
        self.assertEqual(diff, {"added": [], "updated": [], "pruned": []})
        self.assertEqual(open(path, encoding="utf-8").read(), before)

    def test_backup_holds_original(self):
        initial = {"model": "old"}
        path = settings_file(initial)
        sync.apply_sync(["beam-free"], path)
        bak = json.load(open(path + ".bak-mlaude-sync", encoding="utf-8"))
        self.assertEqual(bak, initial)

    def test_prune_removes_only_stale_oc_entries(self):
        initial = {"modelPicker": {"options": [
            {"model": "oc-gone-free", "label": "x"},
            {"model": "oc-beam-free", "label": "beam-free"},
            {"model": "muse-spark-1.3", "label": "Muse"},
            {"model": "claude-opus-4-6", "label": "Opus"}]}}
        path = settings_file(initial)
        diff = sync.apply_sync(["beam-free"], path, prune=True)
        self.assertEqual(diff["pruned"], ["oc-gone-free"])
        models = [o["model"] for o in
                  json.load(open(path, encoding="utf-8"))["modelPicker"]["options"]]
        self.assertNotIn("oc-gone-free", models)
        self.assertIn("muse-spark-1.3", models)
        self.assertIn("claude-opus-4-6", models)

    def test_no_prune_by_default(self):
        initial = {"modelPicker": {"options": [
            {"model": "oc-gone-free", "label": "x"}]}}
        path = settings_file(initial)
        diff = sync.apply_sync(["beam-free"], path, prune=False)
        self.assertEqual(diff["pruned"], [])
        models = [o["model"] for o in
                  json.load(open(path, encoding="utf-8"))["modelPicker"]["options"]]
        self.assertIn("oc-gone-free", models)


META_IDS = ["muse-ember-1.1", "muse-ember-1.0", "muse-wonder-1.0", "sam-3.1",
            "muse-spark-1.3-contributor", "muse-voice-transcribe-1.0",
            "muse-spark-1.3", "muse-image-1.0", "muse-spark-1.2-contributor",
            "muse-spark-1.2", "muse-spark-1.1"]


class MuseTests(unittest.TestCase):
    def test_latest_per_family_and_mode_chat_only(self):
        self.assertEqual(sync.latest_muse(META_IDS), [
            "muse-ember-1.1", "muse-spark-1.3", "muse-spark-1.3-contributor",
            "muse-wonder-1.0"])

    def test_versions_compare_numerically(self):
        self.assertEqual(sync.latest_muse(["muse-spark-1.9", "muse-spark-1.10"]),
                         ["muse-spark-1.10"])

    def test_new_family_is_picked_up(self):
        self.assertIn("muse-wonder-full-1.0",
                      sync.latest_muse(META_IDS + ["muse-wonder-full-1.0"]))

    def test_entry_label_and_context(self):
        e = sync.muse_entry("muse-spark-1.3-contributor")
        self.assertEqual(e["label"], "Muse Spark 1.3 (contributor)")
        self.assertIn("1,048,576", e["description"])
        self.assertEqual(sync.muse_entry("muse-wonder-full-1.0")["label"],
                         "Muse Wonder Full 1.0")

    def test_apply_adds_latest_and_raises_context(self):
        path = settings_file({"env": {"CLAUDE_CODE_MAX_CONTEXT_TOKENS": "1000000"},
                              "modelPicker": {"options": [
                                  {"model": "oc-beam-free", "label": "beam-free"}]}})
        diff = sync.apply_muse(META_IDS, path)
        self.assertEqual(sorted(diff["added"]), sync.latest_muse(META_IDS))
        cur = json.load(open(path, encoding="utf-8"))
        self.assertEqual(cur["env"]["CLAUDE_CODE_MAX_CONTEXT_TOKENS"], "1048576")
        self.assertIn("oc-beam-free",
                      [o["model"] for o in cur["modelPicker"]["options"]])

    def test_apply_never_lowers_context(self):
        path = settings_file({"env": {"CLAUDE_CODE_MAX_CONTEXT_TOKENS": "2000000"}})
        sync.apply_muse(META_IDS, path)
        cur = json.load(open(path, encoding="utf-8"))
        self.assertEqual(cur["env"]["CLAUDE_CODE_MAX_CONTEXT_TOKENS"], "2000000")

    def test_second_run_is_noop(self):
        path = settings_file({})
        sync.apply_muse(META_IDS, path)
        before = open(path, encoding="utf-8").read()
        diff = sync.apply_muse(META_IDS, path)
        self.assertEqual(diff, {"added": [], "updated": [], "pruned": []})
        self.assertEqual(open(path, encoding="utf-8").read(), before)

    def test_prune_keeps_older_listed_drops_delisted(self):
        path = settings_file({"modelPicker": {"options": [
            {"model": "muse-spark-1.2", "label": "old but listed"},
            {"model": "muse-spark-0.9", "label": "gone"},
            {"model": "oc-gone-free", "label": "x"}]}})
        diff = sync.apply_muse(META_IDS, path, prune=True)
        self.assertEqual(diff["pruned"], ["muse-spark-0.9"])
        models = [o["model"] for o in json.load(
            open(path, encoding="utf-8"))["modelPicker"]["options"]]
        self.assertIn("muse-spark-1.2", models)
        self.assertIn("oc-gone-free", models)

    def test_main_syncs_muse_from_meta_url(self):
        path = settings_file({})
        rc = sync.main(["--skip-oc", "--meta-url",
                        models_url({"data": [{"id": i} for i in META_IDS]}),
                        "--meta-key", "test", "--settings", path])
        self.assertEqual(rc, 0)
        models = [o["model"] for o in json.load(
            open(path, encoding="utf-8"))["modelPicker"]["options"]]
        self.assertEqual(sorted(models), sync.latest_muse(META_IDS))


class LabelTests(unittest.TestCase):
    def test_label_uses_name_without_free_and_context(self):
        e = sync.entry_for("deepseek-v4.1-flash-free", {
            "name": "DeepSeek V4.1 Flash Free", "limit": {"context": 200000}})
        self.assertEqual(e["label"], "DeepSeek V4.1 Flash")
        self.assertEqual(e["description"],
                         "OpenCode free · 200K context (200,000)")

    def test_label_fallback_prettifies_id(self):
        e = sync.entry_for("deepseek-v4.1-flash-free")
        self.assertEqual(e["label"], "Deepseek V4.1 Flash")
        self.assertEqual(e["description"], "OpenCode free")

    def test_clashing_label_gets_source(self):
        path = settings_file({"modelPicker": {"options": [
            {"model": "muse-ember-1.1", "label": "Muse Ember 1.1"}]}})
        sync.apply_sync(["muse-ember-1.1-free"], path,
                        info={"muse-ember-1.1-free": {"name": "Muse Ember 1.1 Free"}})
        labels = [o["label"] for o in json.load(
            open(path, encoding="utf-8"))["modelPicker"]["options"]]
        self.assertEqual(labels, ["Muse Ember 1.1", "Muse Ember 1.1 (OpenCode)"])

    def test_short_ctx(self):
        self.assertEqual(sync.short_ctx(1048576), "1M")
        self.assertEqual(sync.short_ctx(262144), "256K")
        self.assertEqual(sync.short_ctx(200000), "200K")
        self.assertEqual(sync.short_ctx(1000000), "1M")

    def test_main_labels_from_listing(self):
        path = settings_file({})
        url = models_url({"data": [{"id": "iceman-free", "name": "Iceman Free",
                                    "limit": {"context": 262144}}]})
        rc = sync.main(["--models-url", url, "--settings", path,
                        "--key", "test", "--skip-muse"])
        self.assertEqual(rc, 0)
        opt = json.load(open(path, encoding="utf-8"))["modelPicker"]["options"][0]
        self.assertEqual(opt["label"], "Iceman")
        self.assertEqual(opt["description"],
                         "OpenCode free · 256K context (262,144)")


OC_LISTING = [
    {"id": "deepseek-v4.1-flash-free", "name": "DeepSeek V4.1 Flash Free",
     "type": "chat", "limit": {"context": 200000}},
    {"id": "big-pro", "name": "Big Pro", "type": "chat",
     "limit": {"context": 400000}},
    {"id": "jev-1.13-free", "name": "Jev", "type": "chat"},
    {"id": "embedder-free", "name": "Embedder", "type": "embedding"},
]


class ChoiceTests(unittest.TestCase):
    def prefs(self):
        return os.path.join(tempfile.mkdtemp(prefix="mlaude-prefs-"), "picker.json")

    def test_oc_available_free_without_key_all_with_key(self):
        self.assertEqual(sync.oc_available(OC_LISTING, has_key=False),
                         ["deepseek-v4.1-flash-free"])
        self.assertEqual(sync.oc_available(OC_LISTING, has_key=True),
                         ["deepseek-v4.1-flash-free", "big-pro"])

    def test_sync_skips_excluded(self):
        path = settings_file({})
        diff = sync.apply_sync(["deepseek-v4.1-flash-free", "big-pro"], path,
                               exclude={"oc-big-pro"})
        self.assertEqual(diff["added"], ["oc-deepseek-v4.1-flash-free"])

    def test_excluded_newest_muse_is_not_replaced_by_older(self):
        path = settings_file({})
        diff = sync.apply_muse(META_IDS, path, exclude={"muse-wonder-1.0", "muse-ember-1.1"})
        self.assertEqual(sorted(diff["added"]),
                         ["muse-spark-1.3", "muse-spark-1.3-contributor"])

    def test_set_picker_include_and_exclude(self):
        path, prefs = settings_file({"modelPicker": {"options": [
            {"model": "oc-big-pro", "label": "Big Pro"}]}}), self.prefs()
        out = sync.set_picker(path, prefs,
                              include=[{"model": "muse-spark-1.2", "label": "ignored"},
                                       {"model": "oc-deepseek-v4.1-flash-free",
                                        "label": "DeepSeek V4.1 Flash Free", "context": 200000}],
                              exclude=["oc-big-pro"])
        self.assertEqual(out, {"added": ["muse-spark-1.2", "oc-deepseek-v4.1-flash-free"],
                               "removed": ["oc-big-pro"]})
        opts = {o["model"]: o for o in json.load(
            open(path, encoding="utf-8"))["modelPicker"]["options"]}
        self.assertEqual(opts["muse-spark-1.2"]["label"], "Muse Spark 1.2")
        self.assertEqual(opts["oc-deepseek-v4.1-flash-free"]["label"], "DeepSeek V4.1 Flash")
        self.assertNotIn("oc-big-pro", opts)
        self.assertEqual(sync.load_excluded(prefs), {"oc-big-pro"})
        sync.set_picker(path, prefs, include=[{"model": "oc-big-pro", "label": "Big Pro"}])
        self.assertEqual(sync.load_excluded(prefs), set())

    def test_set_picker_rejects_unknown_prefix(self):
        with self.assertRaises(sync.SyncError):
            sync.set_picker(settings_file({}), self.prefs(),
                            include=[{"model": "claude-opus-5-5"}])

    def test_catalog_lists_everything_with_flags(self):
        path = settings_file({"modelPicker": {"options": [
            {"model": "muse-spark-1.3", "label": "Muse Spark 1.3"},
            {"model": "claude-opus-5-5", "label": "Opus"}]}})
        cat = sync.catalog(OC_LISTING, META_IDS, path, has_oc_key=False,
                           excluded={"muse-wonder-1.0"})
        meta = {m["model"]: m for m in cat["meta"]}
        self.assertEqual(sorted(meta), sorted(sync.muse_chat_ids(META_IDS)))
        self.assertTrue(meta["muse-spark-1.3"]["in_picker"])
        self.assertTrue(meta["muse-spark-1.3"]["newest"])
        self.assertFalse(meta["muse-spark-1.2"]["newest"])
        self.assertTrue(meta["muse-wonder-1.0"]["excluded"])
        self.assertEqual(meta["muse-spark-1.2"]["context"], sync.MUSE_CONTEXT)
        oc = {m["model"]: m for m in cat["opencode"]}
        self.assertEqual(sorted(oc), ["oc-big-pro", "oc-deepseek-v4.1-flash-free"])
        self.assertFalse(oc["oc-big-pro"]["usable"])
        self.assertTrue(oc["oc-deepseek-v4.1-flash-free"]["free"])
        self.assertEqual(oc["oc-deepseek-v4.1-flash-free"]["context"], 200000)
        self.assertEqual([m["model"] for m in cat["anthropic"]], ["claude-opus-5-5"])

    def test_main_respects_prefs_file(self):
        path, prefs = settings_file({}), self.prefs()
        sync.save_excluded({"muse-wonder-1.0"}, prefs)
        rc = sync.main(["--skip-oc", "--meta-url",
                        models_url({"data": [{"id": i} for i in META_IDS]}),
                        "--meta-key", "test", "--settings", path, "--prefs", prefs])
        self.assertEqual(rc, 0)
        models = [o["model"] for o in json.load(
            open(path, encoding="utf-8"))["modelPicker"]["options"]]
        self.assertNotIn("muse-wonder-1.0", models)


class FetchTests(unittest.TestCase):
    def test_data_url(self):
        url = models_url({"data": [{"id": "beam-free"}, {"id": "beam-pro"}]})
        self.assertEqual(sync.fetch_models(url, "Bearer test"),
                         ["beam-free", "beam-pro"])

    def test_bad_payload_raises(self):
        url = models_url({"nope": []})
        with self.assertRaises(sync.SyncError):
            sync.fetch_models(url, "Bearer test")


class FetchHeaderTests(unittest.TestCase):
    @unittest.skipUnless(_bind_ok(), "local port binding blocked in sandbox")
    def test_keyless_fetch_sends_plain_ua_no_auth(self):
        """The list endpoint rejects urllib's default UA; keyless fetch must
        look like a normal client and send no Authorization header."""
        seen = {}

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen["ua"] = self.headers.get("User-Agent")
                seen["auth"] = self.headers.get("Authorization")
                body = b'{"data": [{"id": "beam-free"}]}'
                self.send_response(200)
                self.send_header("content-type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            ids = sync.fetch_models("http://127.0.0.1:%d/models"
                                    % server.server_address[1])
        finally:
            server.shutdown()
        self.assertEqual(ids, ["beam-free"])
        self.assertIsNone(seen.get("auth"))
        self.assertNotIn("Python-urllib", seen.get("ua") or "")


class MainTests(unittest.TestCase):
    def test_dry_run_writes_nothing(self):
        url = models_url({"data": [{"id": "beam-free"}]})
        path = settings_file({})
        before = open(path, encoding="utf-8").read()
        rc = sync.main(["--models-url", url, "--settings", path,
                        "--key", "test", "--dry-run", "--skip-muse"])
        self.assertEqual(rc, 0)
        self.assertEqual(open(path, encoding="utf-8").read(), before)

    def test_unreachable_host_exits_1(self):
        path = settings_file({})
        rc = sync.main(["--models-url", "http://127.0.0.1:9/models",
                        "--settings", path, "--key", "test", "--skip-muse"])
        self.assertEqual(rc, 1)

    def test_no_key_still_lists(self):
        """Free-tier list is public: dry-run with no key stored succeeds."""
        saved = dict(os.environ)
        os.environ.pop("OPENCODE_API_KEY", None)
        try:
            url = models_url({"data": [{"id": "beam-free"}]})
            path = settings_file({})
            rc = sync.main(["--models-url", url, "--settings", path,
                            "--dry-run", "--skip-muse"])
        finally:
            os.environ.clear()
            os.environ.update(saved)
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
