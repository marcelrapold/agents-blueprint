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
        self.assertNotIn("--publish", unit)
        self.assertIn("--ip=172.30.254.2", unit)
        self.assertIn("BindsTo=hermes-boundary.service", unit)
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
        before = p.deployment_binding(self.c)
        self.r["credential_ref"] = "broker:fixture-only"
        plan = p.plan(self.c, "install")
        self.assertEqual(before["instance"], p.identity(self.c))
        self.assertNotEqual(before["config_sha256"], p.deployment_binding(self.c)["config_sha256"])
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
        for field, bad in (("default", "allow"), ("method", "GET"), ("issuer", "foreign"),
                           ("scheduled_writers", ["job-1"]), ("credential_binding", "stale"),
                           ("max_paid_requests", 1), ("native_app_access", True),
                           ("model", "other"), ("request_limit", 1)):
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

    def test_bridge_address_and_route_integrity(self):
        nid = "a" * 64
        link = dict(NetworkID=nid, IPAddress=p.APP_IP, IPPrefixLen=29, Gateway="")
        info = dict(Networks={p.NETWORK: link}, Ports={"9120/tcp": None})
        p.check_attachment(info, nid)
        for key, bad in (("NetworkID", "b"*64), ("IPAddress", "172.30.254.3"),
                         ("IPPrefixLen", 24), ("Gateway", p.BRIDGE_IP), ("IPv6Gateway", "::1")):
            with self.assertRaises(ValueError):
                p.check_attachment(dict(info, Networks={p.NETWORK: dict(link, **{key: bad})}), nid)
        for bad in [dict(info, Ports={"9120/tcp": [{}]}), dict(info, Networks={p.NETWORK: link, "extra": {}})]:
            with self.assertRaises(ValueError):
                p.check_attachment(bad, nid)

    def test_no_ipv4_route_outside_internal_subnet(self):
        direct = "eth0 00FE1EAC 00000000 0001 0 0 0 F8FFFFFF\n"
        default = "eth0 00000000 01FE1EAC 0003 0 0 0 00000000\n"
        p.check_routes("Iface\n" + direct)
        for routes in ("", default, direct + default, direct.replace("F8FFFFFF", "00FFFFFF")):
            with self.assertRaises(ValueError):
                p.check_routes("Iface\n" + routes)

    def test_bridge_and_guard_preflight(self):
        ipam = dict(Driver="default", Options={}, Config=[dict(Subnet=p.SUBNET, Gateway=p.BRIDGE_IP)])
        net = dict(Name=p.NETWORK, Id="a"*64, Internal=True, Driver="bridge", Scope="local",
                   IPAM=ipam, Options={}, EnableIPv6=False, Containers={})
        policy = p.boundary(self.c)
        for change in (dict(IPAM=dict(ipam, Config=[])), dict(IPAM=dict(ipam, Config=ipam["Config"]*2)),
                       dict(IPAM=dict(ipam, Config=[dict(Subnet="172.30.254.0/24", Gateway=p.BRIDGE_IP)])),
                       dict(IPAM=dict(ipam, Config=[dict(Subnet=p.SUBNET, Gateway=p.APP_IP)])),
                       dict(Scope="swarm"), dict(Options={"com.docker.network.bridge.gateway_mode_ipv4": "routed"})):
            with self.assertRaises(ValueError):
                p.check_boundary(self.c, policy, Mock(return_value=p.dump([{**net, **change}])))
        call = Mock(side_effect=[p.dump([net]), OSError("guard absent")])
        with self.assertRaises(OSError):
            p.check_boundary(self.c, policy, call)
        call.assert_called_with("systemctl", "is-active", "--quiet", p.GUARD_UNIT)

    def test_guest_http_probe(self):
        providers = {"providers": [{"name": "self-hosted", "supports_password": False}]}
        good = [(200, "text/html", b"<html>"), (200, "application/json", p.dump(providers)), (401, "", b"")]
        get = Mock(side_effect=good)
        p.check_ui(self.c, get)
        self.assertEqual([c.args[1] for c in get.call_args_list], ["/login", "/api/auth/providers", "/api/sessions"])
        for index, replacement in [(0, (302, "", b"")), (1, (200, "", '{"providers":[]}')),
                                   (1, (200, "", p.dump(providers).replace("false", "true"))),
                                   (1, (200, "", p.dump(providers).replace("self-hosted", "other"))),
                                   (2, (200, "", b"unexpected"))]:
            bad = good.copy()
            bad[index] = replacement
            with self.assertRaises(ValueError):
                p.check_ui(self.c, Mock(side_effect=bad))

    def test_context_pin(self):
        for profile in p.PROFILES:
            self.assertEqual(p.config(self.c, profile)["model"]["context_length"], 65536)
        for bad in (False, 63999, 256000, "65536"):
            with self.assertRaises(ValueError):
                p.validate(dict(self.c, route=dict(self.r, context_length=bad)))

    def test_operating_ceiling_and_approval(self):
        self.assertEqual(p.boundary(self.c)["tool_ceiling"], {"default": [], "reviewer": []})
        spec = p.operating(self.c)
        spec["tools"]["default"] = ["fixture_read"]
        self.c["operating_profile"] = spec
        guard = p.boundary(self.c)
        p.check_tool_ceiling(self.c, guard, "default", "fixture_read")
        for profile, name in [("other", "fixture_read"), ("reviewer", "fixture_read"), ("default", "other")]:
            with self.assertRaises(ValueError):
                p.check_tool_ceiling(self.c, guard, profile, name)
        approval = p.owner_record(self.c)
        self.r["model"] = "other-v1"
        call = Mock()
        for stale in (None, approval):
            with self.assertRaisesRegex(ValueError, "owner approval"):
                p.guest(self.c, "install", p.auth(self.c), call, owner_evidence=stale)
        call.assert_not_called()
        for change in [dict(tools={"default": []}), dict(tools={"default": [], "reviewer": ["*"]}),
                       dict(budget=dict(max_paid_requests=1, request_limit=1)), dict(mode="api_key"),
                       dict(mode="chatgpt_siwc"), dict(extra=True)]:
            with self.assertRaises(ValueError):
                p.validate(dict(self.c, operating_profile=dict(spec, **change)))

    def test_wire_admission_requires_exact_route_and_quota(self):
        def attempt(policy, **change):
            req = dict(workload=p.deployment_binding(self.c), mode="synthetic", binding=None, method="POST",
                       url=self.r["base_url"]+"/chat/completions", body=p.dump(dict(model=self.r["model"])),
                       used=0, quota_ok=True, charges_excluded=True)
            return p.check_dispatch(self.c, policy, **{**req, **change})

        with self.assertRaises(ValueError):
            attempt(p.boundary(self.c))
        spec = p.operating(self.c)
        spec["budget"]["request_limit"] = 1
        self.c["operating_profile"] = spec
        policy = p.boundary(self.c)
        self.assertEqual(attempt(policy), 1)
        with self.assertRaises(ValueError):
            attempt(policy, workload=p.identity(self.c))
        old_workload = p.deployment_binding(self.c)
        spec["tools"]["reviewer"] = ["fixture_read"]
        with self.assertRaisesRegex(ValueError, "stale guard"):
            attempt(policy)
        policy = p.boundary(self.c)
        with self.assertRaisesRegex(ValueError, "workload"):
            attempt(policy, workload=old_workload)
        self.assertEqual(attempt(policy), 1)
        self.assertNotIn("require_veto", policy)
        self.assertNotIn("auxiliary", policy)
        with self.assertRaises(ValueError):
            attempt(None)
        for change in [dict(method="GET"), dict(workload="other"), dict(binding="other"), dict(used=1),
                       dict(used=-1), dict(quota_ok=None), dict(charges_excluded=False), dict(mode="paid"),
                       dict(body='{"model":"other"}'), dict(body='{"model":"other","model":"synthetic-v1"}'),
                       dict(body='{"model":"synthetic-v1","provider":"other"}'),
                       dict(url="https://other.test/v1/chat/completions")]:
            with self.assertRaises(ValueError):
                attempt(policy, **change)
        for suffix in ("/v1/models", "/api/show", "/disabled/v1/chat/completions",
                       "/v1/chat/completions?route=other", "/v1//chat/completions"):
            with self.assertRaises(ValueError):
                attempt(policy, url=self.r["base_url"][:-3]+suffix)
        spec["mode"] = "chatgpt_siwc"
        spec["budget"]["request_limit"] = "monitored"
        self.r["credential_ref"] = "broker:fixture-only"
        plan = p.boundary(self.c)
        opts = dict(mode="chatgpt_siwc", binding=plan["credential_binding"], used=17)
        self.assertEqual(attempt(plan, **opts), 18)
        for change in [dict(charges_excluded=None), dict(quota_ok=False), dict(binding=None), dict(mode="api")]:
            with self.assertRaises(ValueError):
                attempt(plan, **{**opts, **change})

    def test_legacy_manifest_keeps_host_recovery_only(self):
        self.c.pop("instance_id")
        self.c["version"] = 2
        self.assertEqual(p.identity(self.c), "pilot-" + p.digest(p.dump(self.c).encode())[:24])
        self.assertEqual(p.plan(self.c, "install")["required_guard"]["schema"], "owner-boundary/v2")
        self.assertNotIn(p.ROOT/"config.sha256", p.installed(self.c))
        self.c.pop("route")
        self.c["version"] = 1
        self.assertEqual(p.plan(self.c, "backup")[0][0], "vzdump")
        for op in ("install", "activate"):
            with self.assertRaises(ValueError):
                p.plan(self.c, op)


if __name__ == "__main__":
    unittest.main()
