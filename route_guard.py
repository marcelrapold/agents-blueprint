"""Native Hermes plugin. The independent network and resource guards remain mandatory."""


def veto(**_):
    # This hook acts after a failure. It cannot validate the initial selection.
    return dict(reason="unknown", retryable=False, should_compress=False,
                should_fallback=False, should_rotate_credential=False)


def block_tool(**_):
    return {"action": "block", "message": "Tools are disabled for this owner pilot."}


def register(ctx):
    ctx.register_hook("transform_api_error_classification", veto)
    ctx.register_hook("pre_tool_call", block_tool)
