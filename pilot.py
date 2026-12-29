"""Offline by default. Only explicit apply may change the local machine."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import re
import subprocess
import sys

REV = "d8778557d325ba4ad5c7da02ec9717c7e7b72e66"  # NousResearch v1.1.2
ROOT = Path("/etc/hermes-pilot")
DATA = Path("/var/lib/hermes-pilot")
UNIT = Path("/etc/systemd/system/hermes-pilot.service")
NAME = "hermes-pilot"
HEX = r"[0-9a-f]{64}"
LABEL = r"[a-z][a-z0-9-]{0,61}[a-z0-9]"
DNS = rf"(?:{LABEL}\.)+[a-z]{{2,24}}"
ACTIONS = ("clone", "start", "backup", "restore", "install", "activate")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "duplicate field")
    return dict(pairs)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=unique)


def dump(obj):
    return json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def vmid(v):
    return type(v) is int and 100 <= v <= 999999999


def validate(c, live=False):
    fields = dict(template_sha256=HEX, bridge=r"vmbr[1-9][0-9]{0,3}",
                  storage=LABEL, backup_storage=LABEL, client=LABEL, operator=LABEL,
                  origin="https://" + DNS, issuer="https://" + DNS,
                  image=DNS + r"/[a-z0-9]+(?:[/-][a-z0-9]+)*@sha256:" + HEX)
    require(type(c) is dict and set(c) == set(fields) | {"vmid", "template", "version"}
            | ({"route"} if c.get("version") == 2 else set()),
            "unknown or missing field")
    require(type(c["version"]) is int and c["version"] in (1, 2), "schema")
    require(vmid(c["vmid"]) and vmid(c["template"]) and c["vmid"] != c["template"], "VM IDs")
    for k, pattern in fields.items():
        require(type(c[k]) is str and re.fullmatch(pattern, c[k]), "invalid " + k)
    require(c["origin"] != c["issuer"] and c["storage"] != c["backup_storage"], "separation")
    if c["version"] == 2:
        validate_route(c, live)
    if live:
        for k in ("template_sha256", "image", "origin", "issuer"):
            require("example." not in c[k] and "0" * 64 not in c[k], "replace example " + k)


def auth(c):
    # Public authorization-code client. A single owner is entrusted with the VM.
    policy = "owner_" + c["client"].replace("-", "_")
    client = dict(client_id=c["client"], public=True, authorization_policy=policy,
                  require_pkce=True, pkce_challenge_method="S256",
                  redirect_uris=[c["origin"] + "/auth/callback"],
                  scopes=["openid", "profile", "email"], grant_types=["authorization_code"],
                  response_types=["code"], token_endpoint_auth_method="none")
    rule = dict(policy="two_factor", subject=[["user:" + c["operator"]]])
    policies = {policy: dict(default_policy="deny", rules=[rule])}
    return {"identity_providers": {"oidc": dict(authorization_policies=policies, clients=[client])}}


# Exact auxiliary task inventory at REV. No blanket auxiliary.enabled exists.
AUX = tuple(("vision compression approval review mcp title_generation memory_query_rewrite "
             "tts_audio_tags voice_chat triage_specifier kanban_decomposer profile_describer "
             "goal_judge group_router curator monitor background_review moa_reference "
             "moa_aggregator").split())
PROFILES = {"default": "Draft accurate answers. Separate observations from assumptions.",
            "reviewer": "Review proposed work. Identify missing evidence and the smallest failing case."}
GUARD = "route_guard"
GUARD_SHA = "773777148c8c06f93284ada5602de2554ca1925fe67fedb6d91b86934e221b8f"
NETWORK = "pilot-isolated"
CLI = "/opt/hermes/.venv/bin/hermes"


def validate_route(c, live):
    r = c["route"]
    required = {"base_url", "model", "auxiliary"}
    require(type(r) is dict and set(r) in (required, required | {"credential_ref"}), "route fields")
    url, model = r["base_url"], r["model"]
    require(type(url) is str and re.fullmatch("https://" + DNS + "/v1", url)
            and url[:-3] not in (c["origin"], c["issuer"]), "broker endpoint")
    require(type(model) is str and re.fullmatch(r"[a-z][a-z0-9.-]{1,62}-v[0-9]+", model),
            "versioned model alias")
    require(r["auxiliary"] in ([], ["title_generation"]), "unsupported auxiliary lane")
    if "credential_ref" in r:
        ref = r["credential_ref"]
        require(type(ref) is str and re.fullmatch("broker:" + LABEL, ref), "broker handle")
    if live:
        require("example." not in url and model != "synthetic-v1", "replace example route")


def boundary(c):
    """Required independently enforced policy. No provider credential enters the guest."""
    r = c["route"]
    return dict(schema="owner-boundary/v1", instance=identity(c), network=NETWORK,
                default="deny", issuer=c["issuer"], broker=r["base_url"] + "/chat/completions",
                method="POST", model=r["model"], auxiliary=r["auxiliary"],
                credential_binding=digest(r["credential_ref"].encode()) if "credential_ref" in r else None,
                require_veto=True, plugin_sha256=GUARD_SHA, reject_redirects=True, max_paid_requests=0,
                synthetic_only="credential_ref" not in r,
                effects=[], scheduled_writers=[], native_app_access=False)


def revoke_plan(c):
    """Display only. The deadline includes authority propagation and stopping active work."""
    require(c["version"] == 2, "owner profile required")
    return dict(instance=identity(c), deadline_seconds_from_disable=15,
                immediately="Disable at issuer, fence ingress and effects, close active streams",
                sign_out=["/usr/bin/timeout", "--kill-after=1s", "3s", "/usr/bin/docker",
                          "exec", "--user=10001:10001", NAME, CLI, "-p", "default",
                          "webapp", "--sign-out"],
                always_stop=["systemctl", "stop", UNIT.name],
                verify=["old HTTP and ticket denied", "existing socket closed", "native apps barred",
                        "no container, active turn, pending delivery or new effect"])


def config(c, profile="default"):
    require(profile in PROFILES, "profile")
    r = c["route"]
    route = dict(provider="custom", base_url=r["base_url"], api_mode="chat_completions")
    # Unused tasks have a distinct, forbidden path and model. Disable their
    # callers too. A missing provider or an "auto" value could select main.
    aux = {}
    for lane in AUX:
        target = dict(route, model=r["model"], fallback_chain=[])
        if lane not in r["auxiliary"]:
            target.update(base_url=r["base_url"][:-3] + "/disabled/v1", model="disabled")
        aux[lane] = target
    titles = "title_generation" in r["auxiliary"]
    aux["title_generation"].update(enabled=titles, model_upgrade_enabled=titles)
    aux["background_review"].update(enabled=False)
    aux["transient_retries"] = 0
    result = dict(
        model=dict(route, default=r["model"]), fallback_providers=[], auxiliary=aux,
        compression=dict(enabled=False), curator=dict(enabled=False, consolidate=False),
        memory=dict(memory_enabled=False, user_profile_enabled=False),
        approvals=dict(mode="manual", tools={"*": "deny"}, deny=["*"], cron_mode="deny", unattended_mode="deny"),
        agent=dict(disabled_toolsets=["cronjob", "terminal", "file", "code_execution",
                                      "memory", "session_search", "delegation", "web", "browser",
                                      "vision", "video", "tts", "skills", "computer_use", "connections",
                                      "project", "desktop_ui", "catalog", "image_gen", "video_gen",
                                      "kanban", "bot_room"]),
        plugins=dict(enabled=[GUARD], auto_update_check_hours=0, auto_apply=False),
        hooks={}, hooks_auto_accept=False,
        cron=dict(catch_up_missed=False, proactive=False, allow_agent_scheduling=False),
        kanban=dict(notify_in_gateway=False, dispatch_in_gateway=False, review_dispatch=False,
                    auto_subscribe_on_create=False, dispatch_profiles=[], auto_decompose=False))
    if profile == "default":
        result.update(gateway=dict(multiplex_profiles=True),
                      webapp=dict(enabled=True, host="0.0.0.0", port=9120, public_url=c["origin"]),
                      dashboard=dict(oauth=dict(provider="self-hosted", self_hosted=dict(
                          issuer=c["issuer"], client_id=c["client"], scopes="openid profile email"))))
    return result


def bundle(c):
    guard = Path(__file__).with_name("route_guard.py").read_text(encoding="utf8")
    require(digest(guard.encode()) == GUARD_SHA, "plugin drift")
    manifest = dict(name=GUARD, version="1.0.0", description="Deny fallbacks and tools",
                    provides_hooks=["transform_api_error_classification", "pre_tool_call"])
    files = {"plugins/route_guard/__init__.py": guard,
             "plugins/route_guard/plugin.yaml": dump(manifest), "jobs.json": dump({"jobs": []})}
    for profile, role in PROFILES.items():
        files[profile + "/config.yaml"] = dump(config(c, profile))
        files[profile + "/SOUL.md"] = (f"# {profile.capitalize()}\n\n{role}\n"
                                      "Use only authorized context. Report uncertainty. Stop on request.\n")
    return files


def bind(source, target, writable=False):
    return f"--mount=type=bind,src={source.as_posix()},dst={target}" + ("" if writable else ",readonly")


def mounts():
    for profile in PROFILES:
        home = "/opt/data" if profile == "default" else "/opt/data/profiles/reviewer"
        yield bind(DATA / profile, home, writable=True)
        if profile == "default":
            yield bind(ROOT / "layout", home + "/profiles")
        for name in ("config.yaml", "SOUL.md"):
            yield bind(ROOT / profile / name, home + "/" + name)
        yield bind(ROOT / "plugins", home + "/plugins")
        yield bind(ROOT / "empty", home + "/hooks")
        yield bind(ROOT / "jobs.json", home + "/cron/jobs.json")


def check_auth(c, evidence):
    require(dump(evidence) == dump(auth(c)), "missing or mismatched approved IdP subset")


def service(c):
    args = ["/usr/bin/docker", "run", "--rm", "--init", "--pull=never", "--name", NAME,
            "--cidfile=/run/hermes-pilot/container.id",
            "--network=" + NETWORK, "--env=HERMES_KANBAN_DISPATCH_IN_GATEWAY=0",
            "--user=10001:10001", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--pids-limit=512", "--memory=4g",
            "--tmpfs=/tmp:rw,nosuid,nodev,size=512m,mode=1777",
            "--env=HOME=/opt/data", "--env=HERMES_HOME=/opt/data",
            "--publish=127.0.0.1:9120:9120",
            *mounts(), "--entrypoint=" + CLI, c["image"], "-p", "default",
            "gateway", "run", "--no-supervise", "--external-supervisor", "--sessions-only"]
    return f"""[Unit]
Description=Hermes private operator pilot
Requires=docker.service
After=docker.service network-online.target
StartLimitBurst=3
StartLimitIntervalSec=120
[Service]
Type=simple
RuntimeDirectory=hermes-pilot
RuntimeDirectoryMode=0700
ExecStart={' '.join(args)}
ExecStop=/usr/bin/xargs --no-run-if-empty --arg-file=/run/hermes-pilot/container.id /usr/bin/docker stop --timeout=4
KillSignal=SIGTERM
TimeoutStopSec=8
Restart=no
UMask=0077
[Install]
WantedBy=multi-user.target
"""


def identity(c):
    return "pilot-" + digest(dump(c).encode())[:24]


def plan(c, op, restore_id=None, archive=None, checksum=None):
    validate(c)
    require(op in ACTIONS, "action")
    v, t, tag = str(c["vmid"]), str(c["template"]), identity(c)
    if op == "restore":
        require(vmid(restore_id) and restore_id not in (c["vmid"], c["template"]), "fresh restore ID")
        require(re.fullmatch(r"/var/lib/vz/dump/vzdump-qemu-" + v + r"-[0-9_-]+\.vma\.zst",
                             archive or "") and re.fullmatch(HEX, checksum or ""), "archive and sha256")
        return [["qmrestore", archive, str(restore_id), "--unique", "1", "--storage", c["storage"]],
                ["qm", "set", str(restore_id), "--onboot", "0", "--delete", "net0",
                 "--description", "quarantine-" + tag]]
    require(restore_id is None and archive is None and checksum is None, "restore options")
    if op == "clone":
        return [["qm", "clone", t, v, "--full", "1", "--storage", c["storage"], "--name", tag],
                ["qm", "set", v, "--onboot", "0", "--cores", "4", "--memory", "8192",
                 "--net0", "virtio,bridge=" + c["bridge"] + ",firewall=1",
                 "--ipconfig0", "ip=dhcp", "--description", tag]]
    if op == "start":
        return [["qm", "start", v]]
    if op == "backup":
        return [["vzdump", v, "--storage", c["backup_storage"], "--mode", "stop", "--compress", "zstd"]]
    require(c["version"] == 2, "version 1 is host-only")
    if op == "install":
        return {"files": bundle(c), "hermes-pilot.service": service(c), "required_guard": boundary(c)}
    return [["systemctl", "daemon-reload"], ["systemctl", "start", UNIT.name]]


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=7200,
                          env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"}).stdout


def settings(raw):
    return dict(line.split(": ", 1) for line in raw.splitlines() if ": " in line)


def check_vm(c, raw):
    s = settings(raw)
    net = s.get("net0", "").split(",")
    require(s.get("name") == s.get("description") == identity(c) and s.get("onboot", "0") == "0"
            and s.get("cores") == "4" and s.get("memory") == "8192"
            and "bridge=" + c["bridge"] in net and "firewall=1" in net
            and not any(re.fullmatch(r"net\d+", k) and k != "net0" for k in s)
            and not any(k.startswith(("args", "hookscript", "hostpci", "usb", "virtiofs")) for k in s),
            "foreign or changed VM")


def host(c, op, steps, checksum, call=run):
    v = str(c["vmid"])
    occupied = {str(x["vmid"]) for x in json.loads(call("pvesh", "get", "/cluster/resources",
                                                     "--type", "vm", "--output-format", "json"))}
    if op == "restore":
        require(steps[0][2] not in occupied, "restore target occupied")
        with open(steps[0][1], "rb") as src:
            require(hashlib.file_digest(src, "sha256").hexdigest() == checksum, "backup checksum")
    elif v in occupied:
        check_vm(c, call("qm", "config", v))
        if op == "clone":
            return "already provisioned"
        status = call("qm", "status", v).strip()
        if op == "start" and status == "status: running":
            return "already running"
        require(status == "status: stopped", "stop and drain first")
    else:
        require(op == "clone", "pilot missing")
        raw = call("qm", "config", str(c["template"]))
        s = settings(raw)
        require(digest(raw.encode()) == c["template_sha256"] and s.get("template") == "1"
                and s.get("onboot", "0") == "0" and "cloudinit" in raw
                and not any(k.startswith(("net", "args", "hookscript", "hostpci", "usb", "virtiofs",
                                          "cicustom", "cipassword")) for k in s), "template drift")
    for step in steps:
        call(*step)
    if op == "clone":
        check_vm(c, call("qm", "config", v))
    if op == "restore":
        target = steps[0][2]
        restored = settings(call("qm", "config", target))
        require(not any(k.startswith("net") for k in restored)
                and call("qm", "status", target).strip() == "status: stopped", "quarantine failed")
    return "completed"


def image_check(c, call=run):
    version = call("/usr/bin/docker", "version", "--format", "{{.Server.Version}}")
    require(int(version.split(".")[0]) >= 28, "Docker 28+ required for localhost publishing")
    image = c["image"]
    meta = json.loads(call("/usr/bin/docker", "image", "inspect", image))[0]
    require(image in meta["RepoDigests"] and meta["Os"] == "linux"
            and meta["Architecture"] == "amd64", "unexpected artifact")
    for item in meta["Config"]["Env"]:
        key = item.split("=")[0].upper()
        require(not key.startswith(("HERMES_DASHBOARD_", "HERMES_WEBAPP_", "NOUS_", "HERMES_GATEWAY_",
                                    "HERMES_SAFE_MODE", "HERMES_PROFILE", "HERMES_CONFIG",
                                    "HERMES_ENABLE_PROJECT_PLUGINS", "HERMES_ACCEPT_HOOKS",
                                    "CUSTOM_", "OPENAI_"))
                and not key.endswith(("_API_KEY", "_TOKEN", "_BASE_URL", "_PROXY", "_SECRET")),
                "auth or routing override")
    probe = ("import json,pathlib,sqlite3;"
             "p=json.loads(pathlib.Path('/etc/hermes/image-provenance.json').read_text());"
             "print(json.dumps([p['revision'],sqlite3.sqlite_version]))")
    report = call("/usr/bin/docker", "run", "--pull=never", "--rm", "--network=none",
                  "--read-only", "--user=10001:10001", "--cap-drop=ALL",
                  "--security-opt=no-new-privileges", "--entrypoint=/opt/hermes/.venv/bin/python",
                  image, "-IBc", probe)
    rev, sqlite = json.loads(report)
    require(rev == REV and tuple(map(int, sqlite.split("."))) >= (3, 51, 3), "revision or SQLite")


def safe(path, uid, directory):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    require(kind(info.st_mode) and info.st_uid == uid and not info.st_mode & 0o022, "unsafe " + path.name)


def installed(c):
    return {**{ROOT / k: v for k, v in bundle(c).items()},
            ROOT / "owner": identity(c), UNIT: service(c)}


def check_boundary(c, evidence, call):
    require(dump(evidence) == dump(boundary(c)), "guard evidence missing or mismatched")
    # This verifies a Docker prerequisite, not the off-guest filter or broker.
    rows = json.loads(call("/usr/bin/docker", "network", "inspect", NETWORK))
    require(len(rows) == 1 and rows[0]["Name"] == NETWORK and rows[0]["Internal"] is True
            and rows[0]["Driver"] == "bridge" and rows[0]["EnableIPv6"] is False
            and rows[0]["Containers"] == {}, "dedicated empty internal bridge required")


def guest(c, op, evidence, call=run, guard_evidence=None):
    validate(c)
    require(c["version"] == 2 and op in ("install", "activate"), "guest plan")
    check_auth(c, evidence)
    if op == "activate":
        check_boundary(c, guard_evidence, call)
    image_check(c, call)
    files = installed(c)
    dirs = [ROOT, ROOT / "layout", ROOT / "layout/reviewer", ROOT / "empty",
            ROOT / "plugins", ROOT / "plugins/route_guard", *(ROOT / p for p in PROFILES)]
    if op == "install" and not os.path.lexists(ROOT):
        require(not os.path.lexists(UNIT) and not os.path.lexists(DATA), "existing installation")
        for directory in dirs:
            directory.mkdir(mode=0o755)
            directory.chmod(0o755)
        DATA.mkdir(mode=0o700)
        for profile in PROFILES:
            home = DATA / profile
            home.mkdir(mode=0o700)
            (home / "cron").mkdir(mode=0o700)
            for d in (home / "cron", home):
                os.chown(d, 10001, 10001)
        for path, value in files.items():
            with path.open("xb") as out:
                out.write(value.encode())
            path.chmod(0o644)
    for directory in dirs:
        safe(directory, 0, True)
    safe(DATA, 0, True)
    require(set(ROOT.rglob("*")) == set(dirs[1:]) | (set(files) - {UNIT}), "bundle drift")
    require(set(DATA.iterdir()) == {DATA / p for p in PROFILES}, "unexpected home")
    for path, value in files.items():
        safe(path, 0, False)
        require(path.read_bytes() == value.encode(), "installed file drift")
    for profile in PROFILES:
        home = DATA / profile
        safe(home, 10001, True)
        safe(home / "cron", 10001, True)
        for item in (".env", "auth.json", "webapp/sign-in-registration.json",
                     "gateway.parked", "profiles_run_elsewhere", "active_profile"):
            require(not os.path.lexists(home / item), "unexpected credential or profile override")
        for item in ("cron/jobs.json", "config.yaml", "SOUL.md", "plugins", "hooks", "profiles"):
            require(not (home / item).is_symlink(), "mount target drift")
    if op == "activate":
        require(not os.path.lexists(str(UNIT) + ".d"), "service overrides")
        for step in plan(c, op):
            call(*step)
        call("systemctl", "is-active", "--quiet", UNIT.name)
        return "start requested; keep ingress closed until browser acceptance"
    return "installed; no service started"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "apply", "idp", "verify-idp", "revoke-plan"])
    parser.add_argument("manifest")
    parser.add_argument("action", nargs="?", choices=ACTIONS)
    parser.add_argument("--evidence")
    parser.add_argument("--guard-evidence")
    parser.add_argument("--confirm")
    parser.add_argument("--restore-id", type=int)
    parser.add_argument("--archive")
    parser.add_argument("--sha256")
    a = parser.parse_args(argv)
    c = read(a.manifest)
    validate(c, a.mode == "apply")
    if a.mode == "revoke-plan":
        require(not a.action and not a.confirm, "plan only")
        print(dump(revoke_plan(c)), end="")
        return
    if a.mode in ("idp", "verify-idp"):
        require(not a.action and not a.confirm, "unexpected action")
        if a.mode == "idp":
            print(dump(auth(c)), end="")
        else:
            require(a.evidence, "provide approved IdP subset")
            check_auth(c, read(a.evidence))
            print("policy subset matches; live assignment unverified")
        return
    steps = plan(c, a.action, a.restore_id, a.archive, a.sha256)
    review = dict(action=a.action, instance=identity(c), upstream=REV, steps=steps,
                  checksum=a.sha256, idp=auth(c))
    if a.action == "activate":
        review.update(required_guard=boundary(c), bundle_sha256=digest(dump(plan(c, "install")).encode()))
    token = digest(dump(review).encode())
    if a.mode == "plan":
        print(dump(dict(review, confirm=token)), end="")
        return
    require(a.confirm == token, "review the matching plan first")
    require(sys.platform == "linux" and os.geteuid() == 0, "Linux root required")
    require(sys.flags.isolated, "invoke Python with -I")
    import fcntl
    with open("/run/hermes-pilot.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if a.action in ("install", "activate"):
            require(a.evidence, "approved Authelia subset required")
            if a.action == "activate":
                require(a.guard_evidence, "approved external guard evidence required")
            print(guest(c, a.action, read(a.evidence),
                        guard_evidence=read(a.guard_evidence) if a.action == "activate" else None))
        else:
            require(Path("/etc/pve").is_dir(), "Proxmox host required")
            print(host(c, a.action, steps, a.sha256))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as exc:
        sys.exit("refused: " + (str(exc) if type(exc) is ValueError else type(exc).__name__))
