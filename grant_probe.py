"""Offline single-tool fixture. Never installed by pilot.py or loaded as a live plugin."""
import pilot
import route_guard


TOOL = "fixture_read"
HOMES = {"default": "/opt/data", "reviewer": "/opt/data/profiles/reviewer"}


def proposal(c, profile):
    """An administrator supplies the matching, independently approved test record."""
    pilot.validate(c)
    spec = pilot.operating(c)
    pilot.require(c["version"] == 3 and type(profile) is str and profile in HOMES and TOOL in spec["tools"][profile]
                  and spec["mode"] == "synthetic" and spec["budget"]["request_limit"] == 0,
                  "synthetic fixture outside ceiling")
    return dict(owner=pilot.owner_record(c), profile=profile, tool=TOOL, args={"sample": "public-demo"})


def register_fixture(ctx, c, profile, policy, approval):
    """Use only in an isolated fixture registry. Never relax the gateway's wildcard deny."""
    ctx.register_hook("transform_api_error_classification", route_guard.veto)
    pilot.require(type(approval) is dict, "missing fixture approval")
    revision = pilot.deployment_binding(c)
    expected = pilot.dump(proposal(c, profile))
    pilot.require(pilot.dump(approval) == expected, "unexpected fixture approval")
    pilot.check_tool_ceiling(c, policy, profile, TOOL)

    def check(tool, args):
        # No fallback to a process home, plugin default, caller field or model claim.
        import hermes_scope as native
        scope = native.current_scope()
        pilot.require(isinstance(scope, native.TurnScope) and scope.is_local
                      and scope.actor == scope.owner == native.LOCAL_OWNER
                      and scope.home() == HOMES[profile], "unbound owner or profile")
        pilot.check_tool_ceiling(c, policy, profile, tool)
        pilot.require(type(args) is dict and type(args.get("sample")) is str
                      and args == {"sample": "public-demo"} and tool == TOOL
                      and pilot.dump(approval) == expected and pilot.deployment_binding(c) == revision,
                      "unapproved final call")

    def before(tool_name=None, args=None, **_):
        try:
            check(tool_name, args)
        except Exception:
            return route_guard.block_tool()
        # No directive. Other vetoes and native policy still apply.

    def validate(args):
        check(TOOL, args)

    def handler(args, **_):
        validate(args)  # Another hook may have modified arguments after pre_tool_call.
        return '{"result":"synthetic-ok"}'

    schema = dict(name=TOOL, description="Return a constant synthetic result.",
                  parameters=dict(type="object", additionalProperties=False, required=["sample"],
                                  properties=dict(sample=dict(type="string", enum=["public-demo"]))))
    ctx.register_hook("pre_tool_call", before)
    handle = ctx.register_tool(name=TOOL, toolset="fixture", schema=schema, handler=handler,
                               strict_args=True, validate_args=validate)
    pilot.require(handle is not None, "fixture registration refused")
