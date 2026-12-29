"""Synthetic callback tests with no live plugin, authenticated user or resource access."""
import json
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import grant_probe as probe
import pilot as p
import route_guard
from test_pilot import EX


class Turn:
    is_local = True
    actor = owner = "owner"

    def __init__(self, path):
        self.path = path

    def home(self):
        return self.path


class GrantTests(unittest.TestCase):
    def setUp(self):
        self.c = p.read(EX)
        spec = p.operating(self.c)
        # Even when both ceilings include the tool, only one profile has a grant.
        for profile in p.PROFILES:
            spec["tools"][profile] = ["fixture_read", "other"]
        self.c["operating_profile"] = spec
        self.policy = p.boundary(self.c)
        self.approval = probe.proposal(self.c, "reviewer")
        self.args = {"sample": "public-demo"}
        self.scope = Turn("/opt/data/profiles/reviewer")
        self.native = SimpleNamespace(TurnScope=Turn, LOCAL_OWNER="owner", current_scope=lambda: self.scope)
        self.enterContext(patch.dict(sys.modules, hermes_scope=self.native))

    def register(self):
        hooks = {}
        ctx = Mock(register_hook=hooks.__setitem__)
        probe.register_fixture(ctx, self.c, "reviewer", self.policy, self.approval)
        ctx.register_tool.assert_called_once()
        self.tool = ctx.register_tool.call_args.kwargs
        self.before = hooks["pre_tool_call"]
        self.veto = hooks["transform_api_error_classification"]

    def denied(self, args):
        self.assertEqual(self.before(tool_name="fixture_read", args=args, profile="reviewer")["action"], "block")
        with self.assertRaises(ValueError):
            self.tool["validate_args"](args)
        with self.assertRaises(ValueError):
            self.tool["handler"](args, profile="reviewer")

    def test_only_explicit_turn_and_exact_call(self):
        self.register()
        self.assertIs(self.veto, route_guard.veto)
        self.assertFalse(self.veto(status_code=429)["should_fallback"])
        self.assertTrue(self.tool["strict_args"])
        self.assertFalse(self.tool["schema"]["parameters"]["additionalProperties"])
        self.assertEqual(self.tool["name"], "fixture_read")
        self.assertIsNone(self.before(tool_name="fixture_read", args=self.args))
        self.tool["validate_args"](self.args)
        self.assertEqual(json.loads(self.tool["handler"](self.args)), {"result": "synthetic-ok"})
        for name in ("other", "Fixture_read", "shell", None):
            self.assertEqual(self.before(tool_name=name, args=self.args)["action"], "block")

    def test_no_ambient_profile_or_owner(self):
        self.register()
        for scope in (None, object(), Turn("/opt/data"), Turn("/opt/data/profiles/other"),
                      Turn("/opt/data/profiles/reviewer/..")):
            self.scope = scope
            self.denied(self.args)
        for field, bad in (("actor", "system"), ("owner", "other"), ("is_local", False)):
            self.scope = Turn("/opt/data/profiles/reviewer")
            setattr(self.scope, field, bad)
            self.denied(self.args)
        self.native.current_scope = Mock(side_effect=RuntimeError("scope unavailable"))
        self.assertEqual(self.before(tool_name="fixture_read", args=self.args)["action"], "block")
        with self.assertRaises(RuntimeError):
            self.tool["handler"](self.args)

    def test_final_arguments_rechecked(self):
        self.register()
        self.assertIsNone(self.before(tool_name="fixture_read", args=self.args))
        for bad in (None, [], {}, {"sample": True}, {"sample": "PUBLIC-DEMO"},
                    {"sample": "other"}, dict(self.args, extra=False), dict(self.args, profile="reviewer")):
            self.denied(bad)
        self.args["sample"] = "changed-after-hook"
        with self.assertRaises(ValueError):
            self.tool["handler"](self.args)

    def test_ceiling_is_never_a_grant(self):
        with self.assertRaises(ValueError):
            probe.proposal(p.read(EX), "default")
        for bad in (None, p.owner_record(self.c), dict(self.approval, tool="other"),
                    probe.proposal(self.c, "default"),
                    dict(self.approval, args={}), dict(self.approval, profile="other")):
            with self.assertRaises(ValueError):
                probe.register_fixture(Mock(), self.c, "reviewer", self.policy, bad)
        with self.assertRaises(ValueError):
            probe.register_fixture(Mock(), self.c, "reviewer", None, self.approval)
        self.c["route"]["model"] = "changed-v1"
        with self.assertRaises(ValueError):
            probe.register_fixture(Mock(), self.c, "reviewer", p.boundary(self.c), self.approval)
        self.c["operating_profile"]["budget"]["request_limit"] = 1
        with self.assertRaises(ValueError):
            probe.proposal(self.c, "reviewer")

    def test_guard_and_owner_rechecked_after_hook(self):
        self.register()
        self.assertIsNone(self.before(tool_name="fixture_read", args=self.args))
        with patch.dict(self.policy, default="allow"):
            self.denied(self.args)
        with patch.dict(self.approval, profile="default"):
            self.denied(self.args)
        self.c["route"]["model"] = "changed-v1"
        self.policy.update(p.boundary(self.c))
        self.denied(self.args)

    def test_gateway_never_installs_the_fixture(self):
        bundle = p.bundle(self.c)
        self.assertNotIn("fixture_read", p.dump(bundle))
        for profile in p.PROFILES:
            self.assertEqual(p.config(self.c, profile)["approvals"]["tools"], {"*": "deny"})
        hooks = {}
        ctx = Mock(register_hook=hooks.__setitem__)
        route_guard.register(ctx)
        ctx.register_tool.assert_not_called()
        self.assertEqual(hooks["pre_tool_call"](tool_name="fixture_read", args=self.args)["action"], "block")
        self.assertIs(hooks["transform_api_error_classification"], route_guard.veto)


if __name__ == "__main__":
    unittest.main()
