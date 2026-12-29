"""Offline checks of the owner candidate. No running gateway, model or issuer."""
import json
import unittest
from unittest.mock import Mock, patch

import pilot as p
import route_guard
from test_pilot import cli, EX


class OwnerTests(unittest.TestCase):
    def setUp(self):
        self.c = p.read(EX)
        self.r = self.c["route"]

    def test_two_native_homes_and_one_listener(self):
        plan = cli("plan", EX, "install")["steps"]
        f = plan["files"]
        self.assertEqual(set(k for k in f if k.endswith("SOUL.md")),
                         {"default/SOUL.md", "reviewer/SOUL.md"})
        self.assertNotEqual(f["default/SOUL.md"], f["reviewer/SOUL.md"])
        for home in p.PROFILES:
            config = json.loads(f[home + "/config.yaml"])
            self.assertEqual("webapp" in config, home == "default")
            self.assertEqual("dashboard" in config, home == "default")
            self.assertEqual(config["model"]["base_url"], self.r["base_url"])
            self.assertEqual(config["model"]["default"], self.r["model"])
            self.assertEqual(config["plugins"]["enabled"], ["route_guard"])
        self.assertTrue(json.loads(f["default/config.yaml"])["gateway"]["multiplex_profiles"])
        unit = plan["hermes-pilot.service"]
        self.assertIn("--init ", unit)
        self.assertIn("--network=pilot-isolated", unit)
        self.assertIn("-p default gateway run --no-supervise --external-supervisor --sessions-only", unit)
        self.assertIn("Restart=no", unit)
        self.assertIn("--cidfile=/run/hermes-pilot/container.id", unit)
        self.assertIn("--arg-file=/run/hermes-pilot/container.id /usr/bin/docker stop --timeout=4", unit)
        self.assertEqual(unit.count("--publish="), 1)
        for home in ("/opt/data", "/opt/data/profiles/reviewer"):
            for name in ("config.yaml", "SOUL.md", "plugins", "hooks", "cron/jobs.json"):
                self.assertIn(f"dst={home}/{name},readonly", unit)

    def test_no_writer_even_without_inbound_event(self):
        self.assertEqual(json.loads(p.bundle(self.c)["jobs.json"])["jobs"], [])
        policy = p.boundary(self.c)
        self.assertEqual(policy["scheduled_writers"], [])
        self.assertEqual(policy["effects"], [])
        for home in p.PROFILES:
            cfg = p.config(self.c, home)
            self.assertFalse(any(cfg["cron"].values()))
            self.assertFalse(any(cfg["kanban"].values()))
            self.assertEqual(cfg["approvals"]["tools"], {"*": "deny"})
            self.assertEqual(cfg["approvals"]["mode"], "manual")
            self.assertTrue({"cronjob", "kanban", "terminal", "browser", "file", "desktop_ui"}
                            <= set(cfg["agent"]["disabled_toolsets"]))
        self.assertNotIn("enable", str(p.plan(self.c, "activate")))
        for key in ("jobs", "cron", "writers", "effects", "token"):
            with self.assertRaises(ValueError):
                p.plan(dict(self.c, **{key: ["job-1"]}), "install")

    def test_offline_emergency_plan_only(self):
        plan = cli("revoke-plan", EX)
        self.assertEqual(plan["sign_out"][-4:], ["-p", "default", "webapp", "--sign-out"])
        self.assertIn("3s", plan["sign_out"])
        self.assertEqual(plan["deadline_seconds_from_disable"], 15)
        self.assertEqual(plan["always_stop"], ["systemctl", "stop", p.UNIT.name])
        cli("apply", EX, "revoke", ok=False)
        cli("revoke-plan", EX, "activate", ok=False)

    def test_lane_pins_and_inactive_callers(self):
        self.assertEqual(len(set(p.AUX)), 19)
        for enabled in ([], ["title_generation"]):
            self.r["auxiliary"] = enabled
            for home in p.PROFILES:
                c = p.config(self.c, home)
                aux = c["auxiliary"]
                self.assertFalse(c["fallback_providers"])
                self.assertFalse(c["compression"]["enabled"] or c["curator"]["enabled"])
                self.assertFalse(aux["background_review"]["enabled"])
                self.assertEqual(aux["title_generation"]["model_upgrade_enabled"], bool(enabled))
                for lane in p.AUX:
                    a = aux[lane]
                    self.assertEqual(a["provider"], "custom")
                    self.assertEqual(a["fallback_chain"], [])
                    if lane in enabled:
                        self.assertEqual((a["model"], a["base_url"]), (self.r["model"], self.r["base_url"]))
                    else:
                        self.assertEqual(a["model"], "disabled")
                        self.assertTrue(a["base_url"].endswith("/disabled/v1"))

    def test_native_hook_callbacks_with_fake_registry(self):
        f = p.bundle(self.c)
        manifest = json.loads(f["plugins/route_guard/plugin.yaml"])
        registry = {}
        route_guard.register(Mock(register_hook=registry.__setitem__))
        self.assertEqual(sorted(registry), sorted(manifest["provides_hooks"]))
        for status in (None, 401, 402, 429, 503):
            result = registry["transform_api_error_classification"](status_code=status)
            self.assertEqual(result, dict(reason="unknown", retryable=False, should_fallback=False,
                                         should_compress=False, should_rotate_credential=False))
        self.assertEqual(registry["pre_tool_call"](tool_name="cronjob")["action"], "block")
        with patch.object(p, "GUARD_SHA", "0"*64), self.assertRaises(ValueError):
            p.plan(self.c, "install")

    def test_only_broker_binding_no_credential_material(self):
        self.assertTrue(p.boundary(self.c)["synthetic_only"])
        before = p.identity(self.c)
        self.r["credential_ref"] = "broker:fixture-only"
        plan = p.plan(self.c, "install")
        self.assertNotEqual(before, p.identity(self.c))
        self.assertNotIn("fixture-only", p.dump(plan))
        self.assertEqual(plan["required_guard"]["credential_binding"], p.digest(b"broker:fixture-only"))
        self.assertEqual(plan["required_guard"]["max_paid_requests"], 0)
        self.assertNotIn("api_key", p.dump(plan))

    def test_reject_route_drift(self):
        for key, value in [("base_url", "http://models.test/v1"), ("base_url", self.c["issuer"]+"/v1"),
                           ("base_url", "https://models.test/v1?q=x"), ("model", "auto"),
                           ("model", "latest"), ("auxiliary", ["review"]), ("auxiliary", None),
                           ("credential_ref", "/tmp/key"), ("api_key", "unexpected"), ("fallback", True)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                p.plan(dict(self.c, route=dict(self.r, **{key: value})), "install")

    def test_guard_or_bridge_failure_never_starts(self):
        guard = p.boundary(self.c)
        for field, bad in (("default", "allow"), ("require_veto", False), ("issuer", "foreign"),
                           ("scheduled_writers", ["job-1"]), ("credential_binding", "stale"),
                           ("max_paid_requests", 1), ("native_app_access", True),
                           ("model", "other"), ("auxiliary", ["title_generation"])):
            call = Mock()
            with self.assertRaises(ValueError):
                p.guest(self.c, "activate", p.auth(self.c), call, dict(guard, **{field: bad}))
            call.assert_not_called()
        with self.assertRaises(ValueError):
            p.guest(self.c, "activate", p.auth(self.c), Mock())
        net = dict(Name=p.NETWORK, Internal=True, Driver="bridge", EnableIPv6=False, Containers={})
        for change in (dict(Internal=False), dict(EnableIPv6=True), dict(Containers={"peer": {}})):
            call = Mock(return_value=json.dumps([{**net, **change}]))
            with self.assertRaises(ValueError):
                p.guest(self.c, "activate", p.auth(self.c), call, guard)
            call.assert_called_once_with("/usr/bin/docker", "network", "inspect", p.NETWORK)

    def test_image_cannot_seed_shared_login_or_disable_plugin(self):
        for key in ("OPENAI_API_KEY", "MODEL_TOKEN", "CUSTOM_BASE_URL", "HERMES_SAFE_MODE",
                    "HERMES_ENABLE_PROJECT_PLUGINS", "HTTPS_PROXY", "HERMES_ACCEPT_HOOKS"):
            meta = dict(RepoDigests=[self.c["image"]], Os="linux", Architecture="amd64",
                        Config=dict(Env=[key + "=synthetic"]))
            call = Mock(side_effect=["28.0", json.dumps([meta])])
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "override"):
                p.image_check(self.c, call)
            self.assertEqual(call.call_count, 2)

    def test_legacy_manifest_keeps_host_recovery_only(self):
        self.c.pop("route")
        self.c["version"] = 1
        self.assertEqual(p.plan(self.c, "backup")[0][0], "vzdump")
        for op in ("install", "activate"):
            with self.assertRaises(ValueError):
                p.plan(self.c, op)


if __name__ == "__main__":
    unittest.main()
