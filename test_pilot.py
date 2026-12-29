"""No network, container engine, secrets, hypervisor or live IdP."""
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
import pilot as p

EX = "pilot.example.json"
ARC = "/var/lib/vz/dump/vzdump-qemu-9501-2026_01_02-10_00_00.vma.zst"
TEMPLATE = "template: 1\nide2: local:vm-9000-cloudinit,media=cdrom\n"


def cli(*args, ok=True):
    r = subprocess.run([sys.executable, "-IB", "pilot.py", *args], capture_output=True, text=True)
    if (r.returncode == 0) != ok:
        raise AssertionError((r.returncode, r.stderr))
    return json.loads(r.stdout) if ok else r.stderr


class Tests(unittest.TestCase):
    def setUp(self):
        self.c = p.read(EX)
        self.c.update(instance_id="a"*24, template_sha256=p.digest(TEMPLATE.encode()),
                      issuer="https://auth.pilot.test", origin="https://web.pilot.test",
                      image="registry.pilot.test/hermes@sha256:" + "a"*64)
        self.c["route"].update(base_url="https://inference.pilot.test/v1", model="offline-v1")
        self.e = p.auth(self.c)
        self.calls = []
        self.occupied = []
        self.status = "stopped"
        self.raw = ("name: {0}\ndescription: {0}\ncores: 4\nmemory: 8192\n"
                    "net0: virtio,bridge=vmbr42,firewall=1\n").format(p.identity(self.c))

    def fake(self, *args):
        self.calls.append(args)
        if args[0] == "pvesh":
            return json.dumps([dict(vmid=v) for v in self.occupied])
        if args[:2] == ("qm", "status"):
            return "status: " + self.status
        if args[:2] == ("qm", "config"):
            return {"9000": TEMPLATE, "9501": self.raw, "9502": "onboot: 0"}[args[2]]
        return ""

    def host(self, op):
        opts = (9502, ARC, p.digest(b"file")) if op == "restore" else ()
        return p.host(self.c, op, p.plan(self.c, op, *opts), opts[-1] if opts else None, self.fake)

    def test_entrypoints(self):
        for op in p.ACTIONS:
            extra = ["--restore-id", "9502", "--archive", ARC, "--sha256", "b"*64] if op == "restore" else []
            plan = cli("plan", EX, op, *extra)
            self.assertEqual(plan["action"], op)
            self.assertEqual(len(plan["confirm"]), 64)
            self.assertIn("replace example", cli("apply", EX, op, *extra, "--confirm", plan["confirm"], ok=False))
        self.assertEqual(cli("idp", EX), p.auth(p.read(EX)))
        cli("verify-idp", EX, "--evidence", EX, ok=False)
        cli("plan", EX, "erase", ok=False)

    def test_review_required(self):
        with patch.object(p, "read", return_value=self.c), patch.object(p, "host") as host:
            with self.assertRaisesRegex(ValueError, "review"):
                p.main(["apply", EX, "clone", "--confirm", "x"])
            host.assert_not_called()

    def test_verify_entry(self):
        with patch.object(p, "read", side_effect=[self.c, self.e]), patch("sys.stdout", new=io.StringIO()):
            p.main(["verify-idp", EX, "--evidence", "subset"])

    def test_invalid_manifest(self):
        p.validate(self.c, True)
        for field, bad in [("vmid", True), ("vmid", 9000), ("bridge", "vmbr0"),
                           ("image", "image:latest"), ("version", 4), ("issuer", "http://id.test"),
                           ("client", "-x"), ("operator", "*"), ("secret", "unexpected"),
                           ("origin", self.c["issuer"]), ("origin", "https://x.test/auth?abc"),
                           ("operator", "a\nb"), ("storage", "--force")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                p.validate(dict(self.c, **{field: bad}))
        with self.assertRaises(ValueError):
            p.unique([("a", 1), ("a", 2)])

    def test_policy(self):
        p.check_auth(self.c, self.e)
        for field, bad in [("require_pkce", False), ("public", 1), ("pkce_challenge_method", "plain"),
                           ("redirect_uris", ["https://other.test/auth/callback"]),
                           ("authorization_policy", "two_factor"), ("grant_types", ["implicit"])]:
            e = copy.deepcopy(self.e)
            e["identity_providers"]["oidc"]["clients"][0][field] = bad
            with self.assertRaises(ValueError):
                p.check_auth(self.c, e)
        for k, bad in [("default_policy", "one_factor"), ("rules", []),
                       ("rules", [dict(policy="two_factor", subject="group:staff")])]:
            e = copy.deepcopy(self.e)
            next(iter(e["identity_providers"]["oidc"]["authorization_policies"].values()))[k] = bad
            with self.assertRaises(ValueError):
                p.check_auth(self.c, e)
        with self.assertRaises(ValueError):
            p.guest(self.c, "activate", None, self.fake)
        self.assertFalse(self.calls)

    def test_service(self):
        unit = p.service(self.c)
        for flag in ("--read-only", "--cap-drop=ALL", "--ip=172.30.254.2",
                     "--pull=never", "10001:10001", self.c["image"]):
            self.assertIn(flag, unit)
        for bad in ("--privileged", "docker.sock", "--network=host", "CLIENT_SECRET"):
            self.assertNotIn(bad, unit)
        self.assertEqual(p.config(self.c)["dashboard"]["oauth"]["provider"], "self-hosted")
        self.assertEqual(p.config(self.c)["webapp"]["public_url"], self.c["origin"])

    def test_clone_and_repeat(self):
        self.host("clone")
        self.assertEqual([a[1] for a in self.calls[2:]], ["clone", "set", "config"])
        self.occupied = [9501]
        self.calls.clear()
        self.assertEqual(self.host("clone"), "already provisioned")
        self.assertEqual(len(self.calls), 2)
        self.host("start")
        self.assertEqual(self.calls[-1], ("qm", "start", "9501"))
        self.status = "running"
        self.assertEqual(self.host("start"), "already running")

    def test_stable_instance_and_fresh_config_approval(self):
        before = p.deployment_binding(self.c)
        files = p.installed(self.c)
        clone = p.plan(self.c, "clone")
        self.occupied = [9501]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"synthetic.json"
            path.write_text(p.dump(self.c))
            old = cli("plan", str(path), "start")
            self.c["route"]["model"] = "offline-v2"
            path.write_text(p.dump(self.c))
            new = cli("plan", str(path), "start")
            self.assertEqual(old["steps"], new["steps"])
            self.assertEqual(old["instance"], new["instance"])
            self.assertNotEqual(old["confirm"], new["confirm"])
            self.assertNotEqual(old["config_sha256"], new["config_sha256"])
            self.assertIn("review", cli("apply", str(path), "start", "--confirm", old["confirm"], ok=False))
        self.assertEqual(p.plan(self.c, "clone"), clone)
        self.assertEqual(self.host("clone"), "already provisioned")
        self.assertEqual(p.identity(self.c), before["instance"])
        self.assertEqual(files[p.ROOT/"owner"], p.installed(self.c)[p.ROOT/"owner"])
        self.assertNotEqual(files[p.ROOT/"config.sha256"], p.installed(self.c)[p.ROOT/"config.sha256"])
        self.assertEqual(p.boundary(self.c)["config_sha256"], new["config_sha256"])
        self.assertEqual(p.owner_record(self.c)["config_sha256"], new["config_sha256"])

    def test_instance_id_is_explicit_and_cannot_claim_another_vm(self):
        for bad in ("a"*23, "A"*24, "a"*25, None, True, "0"*24):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                p.validate(dict(self.c, instance_id=bad), True)
        with self.assertRaises(ValueError):
            p.validate({k: v for k, v in self.c.items() if k != "instance_id"})
        self.occupied = [9501]
        first = p.identity(self.c)
        self.c["instance_id"] = "b"*24
        self.assertNotEqual(first, p.identity(self.c))
        with self.assertRaisesRegex(ValueError, "foreign"):
            self.host("clone")
        inventory = Mock(return_value=p.dump([dict(name=p.identity(self.c), vmid=9502)]))
        with self.assertRaisesRegex(ValueError, "assigned"):
            p.host(self.c, "clone", p.plan(self.c, "clone"), None, inventory)
        self.assertEqual(inventory.call_count, 1)

    def test_foreign_and_drift(self):
        self.occupied = [9501]
        for raw in ("name: other", self.raw + "\nnet1: virtio", self.raw.replace("firewall=1", "firewall=0")):
            with patch.object(self, "raw", raw), self.assertRaises(ValueError):
                self.host("clone")
        self.occupied = []
        self.c["template_sha256"] = "b"*64
        with self.assertRaises(ValueError):
            self.host("clone")
        self.assertFalse(any(a[1] in ("clone", "set") for a in self.calls))

    def test_backup(self):
        self.occupied = [9501]
        self.status = "running"
        with self.assertRaises(ValueError):
            self.host("backup")
        self.status = "stopped"
        self.host("backup")
        self.assertEqual(self.calls[-1][0], "vzdump")

    def test_restore(self):
        for target, path in [(9501, ARC), (9000, ARC), (9502, "/tmp/bad")]:
            with self.assertRaises(ValueError):
                p.plan(self.c, "restore", target, path, "b"*64)
        self.occupied = [9502]
        with self.assertRaises(ValueError):
            self.host("restore")
        self.occupied = []
        with patch("builtins.open", return_value=io.BytesIO(b"bad")), self.assertRaises(ValueError):
            self.host("restore")
        with patch("builtins.open", return_value=io.BytesIO(b"file")):
            self.host("restore")
        self.assertIn(("qm", "set", "9502", "--onboot", "0", "--delete", "net0",
                       "--description", "quarantine-" + p.identity(self.c)), self.calls)
        self.assertFalse(any("start" in step for step in self.calls))

    def test_guest_repeat_and_drift(self):
        network = [dict(Name=p.NETWORK, Id="a"*64, Internal=True, Driver="bridge", Scope="local",
                        IPAM=dict(Driver="default", Options={}, Config=[dict(Subnet=p.SUBNET, Gateway=p.BRIDGE_IP)]),
                        Options={}, EnableIPv6=False, Containers={})]
        def fake(*args):
            self.calls.append(args)
            return json.dumps(network) if "network" in args else ""

        with tempfile.TemporaryDirectory() as tmp, patch.object(p, "image_check"), \
             patch.object(p, "safe"), patch.object(os, "chown", create=True), \
             patch.multiple(p, ROOT=Path(tmp)/"conf", DATA=Path(tmp)/"state", UNIT=Path(tmp)/"unit"):
            for _ in range(2):
                p.guest(self.c, "install", self.e, fake)
            self.assertEqual(self.calls, [])
            # Even changes invisible in the rendered service and profile files need review.
            for revision in [dict(self.c, instance_id="b"*24), dict(self.c, backup_storage="new-store")]:
                with self.assertRaisesRegex(ValueError, "installed file drift"):
                    p.guest(revision, "install", p.auth(revision), fake)
            with patch.object(p, "verify_start") as probe:
                p.guest(self.c, "activate", self.e, fake, p.boundary(self.c))
                probe.assert_called_once_with(self.c, "a"*64, fake)
            self.assertIn(("systemctl", "start", "unit"), self.calls)
            with patch.object(p, "verify_start", side_effect=ValueError), self.assertRaises(ValueError):
                p.guest(self.c, "activate", self.e, fake, p.boundary(self.c))
            self.assertEqual(self.calls[-1], ("systemctl", "stop", "unit"))
            self.calls.clear()
            for path in (p.DATA/"reviewer"/".env", p.ROOT/"plugins"/"extra", p.ROOT/"empty"/"x"):
                path.write_text("unexpected")
                with self.assertRaises(ValueError):
                    p.guest(self.c, "activate", self.e, fake, p.boundary(self.c))
                path.unlink()
            (p.ROOT/"reviewer"/"SOUL.md").write_text("drift")
            with self.assertRaises(ValueError):
                p.guest(self.c, "activate", self.e, fake, p.boundary(self.c))
            self.assertFalse(any(c[:2] == ("systemctl", "start") for c in self.calls))

    def test_artifact(self):
        meta = dict(RepoDigests=[self.c["image"]], Os="linux", Architecture="amd64", Config=dict(Env=[]))
        for rev, version in [(p.REV, "3.51.3"), (None, "3.51.3"), (p.REV, "3.51.2")]:
            fake = Mock(side_effect=["28.0", json.dumps([meta]), json.dumps([rev, version])])
            if rev and version == "3.51.3":
                p.image_check(self.c, fake)
            else:
                with self.assertRaises(ValueError):
                    p.image_check(self.c, fake)
        meta["Config"]["Env"] = ["HERMES_DASHBOARD_SESSION_TOKEN=synthetic"]
        with self.assertRaises(ValueError):
            p.image_check(self.c, Mock(side_effect=["28.0", json.dumps([meta])]))


if __name__ == "__main__":
    unittest.main()
