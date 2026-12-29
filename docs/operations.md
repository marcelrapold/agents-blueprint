# Operator runbook · candidate 4

Keep remote ingress closed. [Review evidence and P0 gates](acceptance.md)
apply to this candidate. The following procedure requires separate lab
approval. The examples do not authorize provisioning.

## 1. Prepare the isolation boundary

Use a dedicated lab node with [qm](https://pve.proxmox.com/pve-docs/qm.1.html),
pvesh, Python 3.11+ and local administrator access. Use a trusted root-owned
copy of pilot.py and its pinned route_guard.py sibling on host and guest. Keep the manifest and all approvals
in a separate root-only directory. Never run as root from a writable checkout.
Do not put tokens, keys, passwords or cookie material into any input.

Prepare an offline reviewed, stopped Linux amd64 cloud-init template with
a local disk, cloud-init drive, unique machine identity on first boot, no
network device, no autostart, no live credentials, no host passthrough and no
custom hooks. Include systemd, Python 3.11+, GNU timeout and xargs, Docker Engine >=28 and a preapproved
local console provisioning path. Reserve UID/GID 10001 exclusively. Use at
least 32 GiB of disk. Check free space and 4 cores / 8 GiB capacity first.
Use a separate private DHCP bridge with upstream firewall enforcement.
Default deny. Separate host management and local DNS/time services from
the application. Allow only the exact HTTPS issuer and one reviewed inference
broker, initially a synthetic sink. Deny direct providers, other services,
metadata, lateral traffic, IPv6 bypass and unapproved forwarding. Enforce
outside the workload and at the upstream firewall. Test DNS and redirect
bypass. No backup notifications may leave the lab.

Copy pilot.example.json outside the tree. Set template and an unused VM ID,
bridge, VM and backup stores, private HTTPS issuer and origin without a trailing
slash, client ID and exact operator username. Use simple lower-case names.
Set template_sha256 to the hex SHA-256 of the exact local output of
`LC_ALL=C qm config TEMPLATE_ID | sha256sum`. This pins metadata only.
Separately verify the immutable template disk against its trusted build record.
Never reuse an occupied ID for a new installation.

### Deployment identity

For a new v3 deployment generate `instance_id` **once** with
`python3 -IB -c "import secrets; print(secrets.token_hex(12))"`.
Use 24 lowercase hex digits. The all-zero example is plan-only. Reserve
the ID and VMID together in the private inventory and keep them through
configuration changes. A different installation needs both a fresh ID and
a fresh VMID. Host checks compare the VM name and description to
`pilot-v3-<instance_id>`. Clone checks for a conflicting name in the
visible inventory. Serialize allocation across nodes and verify complete
inventory visibility. A name alone cannot authenticate a workload.

`config_sha256` hashes the complete manifest serialized by `pilot.dump`.
A route or tool change keeps the VM tag and invalidates plan confirmations,
`owner-boundary/v3` evidence and owner approvals. The guest checks separate
`owner` and `config.sha256` markers. The install digest also covers rendered
files, the plugin and service. Record the exact approved revision with
each backup. Repeating clone checks infrastructure only. A changed plan
does not update a running guest. Install and activate refuse drift. An
in-place upgrade needs a separate reviewed migration and rollback procedure.

### Image provenance

Pin a reviewed Linux amd64 image with a full registry path and @sha256 digest.
Use the [official Dockerfile](https://github.com/NousResearch/hermes-agent/blob/d8778557d325ba4ad5c7da02ec9717c7e7b72e66/Dockerfile)
and [installation guide](https://github.com/NousResearch/hermes-agent/blob/d8778557d325ba4ad5c7da02ec9717c7e7b72e66/apps/docs/content/en/getting-started/installation.md).
Obtain a signed artifact through the local release process and verify signature,
source revision, build inputs, SBOM and digest **before** running it. Stage in
the guest's local Docker store with RepoDigests intact. No pull occurs in apply.
For this candidate use an approved private registry copy with a fully qualified
name and verify provenance for the exact staged digest. The short Docker Hub
name observed during review cannot pass the current manifest comparison.
The probe checks /etc/hermes/image-provenance.json and Python SQLite >=3.51.3
(conservative [WAL fix](https://sqlite.org/wal.html#the_wal_reset_bug) floor).
An upstream build with a fallback null revision is rejected. No concrete image
digest or verified build is distributed here.

### Single-owner configuration

Use v3 for fresh installations. Legacy v1 (host only) and v2 retain their
manifest-derived identities. Keep their original manifests unchanged.
There is no automatic retagging, migration or overwrite of existing homes.

- The default home and `profiles/reviewer` have distinct read-only SOUL and
  config files, writable state and one owner. Only the default profile
  configures the Webapp. Check the live gateway reports exactly these two
  served profiles. Verify the selected identity once per fresh and resumed
  prompt using a fake provider. Both profiles share a trust domain.
- Pin `route.base_url` to an approved HTTPS broker ending in `/v1` and
  `route.model` to a versioned alias such as `synthetic-v1`. Verify its
  immutable backend mapping independently. Set `route.context_length` to
  the verified model window within this candidate's 64,000–131,072 range.
  The default 65,536 is a lab assumption. Hermes has a [64,000 minimum](https://github.com/NousResearch/hermes-agent/blob/d8778557d325ba4ad5c7da02ec9717c7e7b72e66/agent/model_metadata.py#L286).
  This setting describes context capacity and imposes no spend limit.
  An optional private overlay
  `route.credential_ref` is a broker handle of the form `broker:<label>`.
  The plan carries its digest. Resolve credentials only at the broker.
  A missing binding permits only a synthetic sink. A stale or unknown
  binding denies dispatch. Never put a provider credential in the image,
  manifest, session or guest. Deny direct login and shared OAuth pools.
- Default `route.auxiliary` to `[]`. The sole opt-in is
  `["title_generation"]`, pinned to the same endpoint and model with an
  empty fallback chain. All other tasks use a forbidden path and model.
  Disable known automatic callers. This pin has no universal off switch.
  The native plugin vetoes fallback after classification and blocks tools.
  It cannot prevent initial selection, survive safe mode or prove a request
  came from an allowed task.

### Internal bridge and single-route guard

Reserve a non-overlapping internal Docker bridge named `pilot-isolated`,
IPv4 `172.30.254.0/29`, gateway `172.30.254.1`, no IPv6, peers, extra
subnets, direct routing or published ports. Stop on a conflicting route.
Only the guest TLS proxy may reach `http://172.30.254.2:9120`. Block direct
client, other container and host-service access. Check local routing and
independent firewall denial before and after startup. Restrict name
resolution and all application egress to the reviewed issuer and model
relays. No unrestricted DNS, forwarding or redirects. Test unapproved
destinations at a local sink.

An independently managed `hermes-boundary.service` must already be active
on the guest and monitor an external default-deny boundary. Systemd binds
the gateway lifetime to it. The boundary must deny traffic even if its
monitor fails. Supply a root-controlled export matching the activation
plan's `required_guard`. Never copy the proposal as evidence. Neither a
matching file nor an active process proves enforcement. This project
supplies the policy contract and reference checks. The actual firewall,
proxy, broker and monitor are installation prerequisites.

- The broker permits only the configured origin, exact `POST /v1/chat/completions`,
  one pinned model, the authenticated installation and account, and known
  available quota. Deny `GET /v1/models`, `POST /api/show`, `/disabled/*`,
  redirects, override fields, queries, ambiguous paths and every other route.
  Use a fixed backend mapping and reconstruct the approved request. Enforce
  the rules on every attempt, including retries and background requests.
- `check_dispatch` models the decision. The broker must bind the workload
  to a verified transport identity. For v3 authenticate the exact tuple
  `{instance, vmid, config_sha256}` from the current deployment. Retire old
  bindings before switching policy. Preserve usage counters across revisions
  to prevent quota resets. Never trust a client header,
  caller-supplied billing flags or IP alone. Obtain account, charge exclusion
  and current quota from independent trusted state. Compare and reserve the
  counter atomically across profiles and retries. Persist consumption for
  the approved period. Missing or stale policy and uncertain cost deny access.
- A broker cannot tell which local task sent identical bytes or whether a
  plugin ran. Keep the veto for defence in depth. Missing veto cannot open a
  different route. Adding a second model, provider, endpoint or billing route
  requires separate approval and proven task and veto enforcement at dispatch.

### Optional owner operating profile

Omit `operating_profile` for empty tool lists and zero requests. For an
isolated fixture, an owner might approve this top-level member in a
private manifest. It permits at most one synthetic request.

```json
{
  "operating_profile": {
    "version": 1,
    "mode": "synthetic",
    "tools": {"default": ["fixture_read"], "reviewer": []},
    "budget": {"request_limit": 1, "max_paid_requests": 0}
  }
}
```

Use exact tool identifiers. `check_tool_ceiling` checks a previously
authenticated profile against this list. An independent resource grant
and approval are still required. The native plugin continues to deny all
tools. No tools or rights are installed by this declaration. Require
`--owner-evidence` for install and activation with this member. A trusted
local administrator must record the owner's approval in a root-owned
file matching `required_owner_record` after verifying the reviewed bundle,
route and policy. Verify the provenance of this attestation separately.
Every change requires fresh review.

### Offline tool probe

Run `python3 -B -m unittest -v test_grants` from the repository root.
[grant_probe.py](../grant_probe.py) is excluded from the install bundle.
Its isolated registry has one constant tool, zero model requests and no
resource credentials. The synthetic approval binds the owner record, one
explicit profile, `fixture_read` and exactly `{"sample":"public-demo"}`.
A ceiling alone never authorizes a call. The test supplies the approval
as trusted fixture input. It does not establish a real owner's consent.

The [native hook](https://github.com/NousResearch/hermes-agent/blob/d8778557d325ba4ad5c7da02ec9717c7e7b72e66/hermes_cli/plugins.py#L1417-L1445)
provides no authenticated profile and another hook can modify arguments.
Require a local owner [TurnScope](https://github.com/NousResearch/hermes-agent/blob/d8778557d325ba4ad5c7da02ec9717c7e7b72e66/hermes_scope.py#L142-L175)
with the exact expected home. Recheck the current scope, guard, approval and
final arguments in the [registered handler](https://github.com/NousResearch/hermes-agent/blob/d8778557d325ba4ad5c7da02ec9717c7e7b72e66/hermes_cli/plugins_context.py#L560-L605).
Missing context denies the call. The pre-hook can veto and never overrides
another veto. The fallback veto remains unchanged. Hermes applies the
[strictest matching rule](https://github.com/NousResearch/hermes-agent/blob/d8778557d325ba4ad5c7da02ec9717c7e7b72e66/approval/tool_policy.py#L206-L213).
Both installed profiles retain `"*": "deny"` and the blocking plugin.

Before any real grant, prove the selected Webapp turn reaches the handler
with this binding. Use a separately restricted tool inventory. Require an
independent resource endpoint to authenticate the profile and verify a
current owner grant for the installation, revision, tool, target and exact
final arguments before each effect. An owner-wide workload identity cannot
distinguish two profiles. Deny if the binding is absent, stale or revoked.
Demonstrate zero unauthorized effects with missing or throwing hooks and
in safe mode. Keep resource credentials outside Hermes and deny direct
access. Until those checks pass, keep all live tools blocked.

### Monitored ChatGPT subscription

`mode: chatgpt_siwc` records intent only. It requires a separate private
broker binding. `request_limit` may be an integer or `"monitored"` for a
confirmed subscription with observed usage and no hard token cap. No mode
allows a paid API request. Require proof of eligible plan access, disabled
paid overage, separate usable quota and a qualified adapter before use.
Shared plan limits can couple independent grants. If evidence is missing,
quota is exhausted, usage becomes uncertain or authorization fails, stop.
Never switch accounts, providers or billing modes automatically.

The broker-facing Chat Completions request cannot be forwarded unchanged.
A separately approved owner-local adapter must follow the
[Sign in with ChatGPT open-source flow](https://developers.openai.com/siwc/token-sharing-open-source)
and [self-hosted VM guidance](https://developers.openai.com/siwc/token-sharing-open-source/self-hosted-vms).
Verify registration, per-installation host identity, browser OAuth with
PKCE, the direct-use scope and explicit consent for that account. Never
reuse an operator login, transfer an existing session or pool tokens.
Use the supported [Responses API](https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference)
with `POST https://api.openai.com/v1/responses`, an eligible model,
`store:false`, streaming and array input. Omit unsupported fields including
`max_output_tokens`. Verify completion and usage, including late failures.
Check [preview limitations](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations)
and [session and quota rules](https://developers.openai.com/siwc/token-sharing-open-source/profiles-and-sessions)
again before activation. No live adapter or subscription approval ships here.

## 2. Provision on the host

For each action review the JSON and pass its own confirm value. The value
binds a plan to its inputs. It confers no authority. Require independent
local approval for the actual target. Examples below show placeholders.

```sh
python3 -IB pilot.py plan /root/pilot.json clone
python3 -IB pilot.py apply /root/pilot.json clone --confirm CLONE_HASH
python3 -IB pilot.py plan /root/pilot.json start
python3 -IB pilot.py apply /root/pilot.json start --confirm START_HASH
```

The full clone stays stopped until start. Verify its node, disk, DHCP network,
effective ACLs, cloud-init and name before starting. Serialize all admin work.
The lock is node-local. Repeating clone on the matching VM checks selected
identity, resource and NIC fields only. Repeating start on a running match
does nothing. No automatic repair or deletion. On timeout, partial clone,
conflicting ID or partial install inspect actual state before doing anything
else. Never retry a write based solely on a missing reply.

## 3. Set up Authelia and install inside the VM

```sh
python3 -IB pilot.py idp /root/pilot.json
python3 -IB pilot.py verify-idp /root/pilot.json --evidence /root/approved-subset.json
python3 -IB pilot.py plan /root/pilot.json install
python3 -IB pilot.py apply /root/pilot.json install --confirm INSTALL_HASH --evidence /root/approved-subset.json
python3 -IB pilot.py plan /root/pilot.json activate
python3 -IB pilot.py apply /root/pilot.json activate --confirm ACTIVATE_HASH --evidence /root/approved-subset.json --guard-evidence /root/approved-guard.json
```

The idp command emits JSON compatible with YAML. Have the IdP administrator
review and merge only the named policy and client into the existing OIDC
section, never replace the provider. Validate against the installed Authelia
version and confirm the policy name and client ID are unique. Require a
dedicated operator identity with MFA. Independently transcribe the effective
non-secret subset in exactly the emitted structure into approved-subset.json.
Do not use a copy of the proposal as evidence. Do not supply the whole IdP
configuration. Any extra field or widened rule in this subset fails comparison.

Confirm discovery issuer and HTTPS keys, callback and exact host, TLS trust,
clock and absence of alternate authentication before activation. Installation
writes the bundle under /etc/hermes-pilot, two fresh homes under
/var/lib/hermes-pilot and hermes-pilot.service. Repeating install checks
for drift. Inspect mounts, unit, environment and network before activation.
Activation starts a stopped unit once. No boot enable or automatic restart.
A running container occupies the bridge and blocks another activation.
The installer checks the attached network ID, fixed IP, absent gateway and
absence of published ports. It rejects additional IPv4 routes inside
the container. From the guest it requests `/login` with the
declared Host, checks `/api/auth/providers` for the sole self-hosted
method and requires 401 from `/api/sessions`. A failed startup probe
requests unit stop. Keep the proxy disabled. Inspect systemctl status,
local journal and actual listeners after launch. A successful process start
alone proves no readiness or authentication property.

## 4. Acceptance before opening private ingress

Use a same-VM TLS proxy reachable only on the private operator network.
Terminate TLS on the guest and proxy approved HTTP and WebSocket traffic
to `http://172.30.254.2:9120`. Restrict Host and Origin
to the declared origin, strip client forwarding and identity headers and set
trusted Host and X-Forwarded-Proto=https yourself. Disable callback query-string
logging and caching. No direct port or public tunnel. Test with isolated lab
identities before allowing any real use. Block `/api/status`, `/auth/native`,
all `/auth/native/*` routes and all unapproved paths at the proxy. Deny
normalized and encoded variants before forwarding. A native PKCE option
may still be advertised. Test actual denial, including old bearer tokens
and WebSocket sessions. Check that anonymous
requests disclose no version, readiness or internal state.

Set and verify an explicit short ID token lifetime and clock leeway. Cap
absolute connection lifetime at ingress even during continuous traffic.
Idle timeouts alone cannot enforce this. Test the [revocation bound](staff-security.md)
across active connections with the emergency procedure below. Verify that long-lived sessions cannot renew
with stale identity data. The installer supplies none of these controls.

- Anonymous HTTP and WebSocket clients cannot access protected state. No
  password, bearer shortcut, alternate provider or unprotected dashboard.
- One approved subject succeeds only after MFA. An unrelated valid account
  and a single-factor session fail. Validate callback mismatch, wrong issuer
  and audience, expired token, invalid state, PKCE mismatch and IdP outage.
  Confirm failed logins create no owner session.
- Confirm native assets and WebSocket reconnect, logout, cookie security,
  revocation and restart behaviour. A removed user must lose existing access.
  If this cannot be demonstrated, close ingress and stop the unit.
- Verify no traffic reaches a provider. Check read-only config, mounts, file
  ownership, actual effective image and clean shutdown. Record measured
  recovery times. These are pending lab gates, not results of the offline tests.

### Emergency revocation

For the single owner, rehearse this entire sequence within **15 seconds
from authoritative disable**. A manual sequence is acceptable only if
measured within that bound. The staff path requires automatic enforcement.
`python3 -IB pilot.py revoke-plan pilot.example.json` displays the steps
without running them. The following commands are for a separately approved
exercise on the affected guest only.

1. Disable the owner at the issuer and immediately fence ingress, pending
   effects and outgoing traffic. Close active connections. Start timing at
   disable. Never wait for token expiry.
2. While the gateway is running, use native `hermes webapp --sign-out`
   with the same UID and explicit default home. Bound the CLI wait because
   startup can otherwise take 30 seconds. The timeout stops the client and
   cannot prove what happened inside the container.

   ```sh
   /usr/bin/timeout --kill-after=1s 3s /usr/bin/docker exec --user=10001:10001 hermes-pilot /opt/hermes/.venv/bin/hermes -p default webapp --sign-out
   ```

3. **Always run** `systemctl stop hermes-pilot.service`, including on
   timeout, missing gateway or CLI error. Initiate stop independently if
   the deadline is at risk. Disconnect alone cannot cancel a running turn.
   Verify unit inactive, container and children gone, no writes or queued
   deliveries, old HTTP session and new ticket denied, old socket closed
   and denial persists across a controlled restart. A zero exit alone is
   insufficient. If any check fails, keep the VM isolated and ingress
   closed. Reconcile committed effects before separate restart approval.
4. Disable independently signed-in native apps and prove their paths
   unreachable. Browser sign-out does not cover them. A future exception
   needs its own revocation test. Verify child reaping and shutdown with
   Docker `--init`. Use systemd for all stops. The unit targets the captured
   container ID with a four-second Docker grace period. Missing ID, stuck
   daemon or surviving process requires independent isolation.

### Parallel operation

Use a fresh installation with no copied sessions, tokens, refresh stores,
job definitions, memory, queues or writable volumes. The gateway runs
`--sessions-only`. Verify live `sessions_only=true` at startup and after
restart. Keep manual Run now and scheduling routes blocked. Never launch
Desktop or plain `hermes webapp` alongside it. A full gateway can replace
this restricted owner. Check no other ticker, service or timer is active.

Every scheduled job has exactly one designated writer across installations.
Keep the candidate's schedule empty and all tool and external effects denied.
Before any future per-job handover, record the job ID, owner, trigger, last
completed occurrence and next eligible occurrence. Fence the prior writer,
drain and reconcile it, then issue a fresh scoped grant to the new one.
If ownership is uncertain, both stay stopped. Rollback also requires fencing.
This candidate cannot perform a handover. No system-wide cutover is required.

## 5. Backup, recovery and rollback

A verified offline restore is mandatory before first use. No real restore
has been demonstrated by the CLI tests.

Close ingress, drain work, stop the guest service and shut down the VM
cleanly. Verify the stopped state. Use an encrypted, access-controlled,
file-backed backup store separate from the VM disk. Review and apply backup
as above. [vzdump](https://pve.proxmox.com/pve-docs/vzdump.1.html) produces
a full zstd archive. Record an independently authenticated SHA-256 and the
manifest, image and policy versions separately. Repeated backup makes another
recovery point. Keep archives private even in a synthetic lab.

Stage a trusted local copy under /var/lib/vz/dump with its original name.
Perform recovery on a quarantined node with no autostart orchestration.
Use a fresh ID and a separately verified archive checksum.

```sh
python3 -IB pilot.py plan /root/pilot.json restore --restore-id 9600 --archive /var/lib/vz/dump/vzdump-qemu-9501-2026_01_02-10_00_00.vma.zst --sha256 ARCHIVE_HASH
```

Repeat with apply and --confirm RESTORE_HASH after inspection.
[qmrestore](https://pve.proxmox.com/pve-docs/qmrestore.1.html) uses a fresh
identity. The following step removes net0 and disables autostart. A failure
between these steps can leave the original network definition. Keep the
node externally isolated. Repeating restore on the occupied target will
fail. Require an independently reviewed, repeatable quarantine step that
checks the restore identity before changing that target. This recovery step
is pending implementation. Never reuse an unrelated occupied target. Do not
boot until independently verifying no NIC or passthrough, no autostart and full
isolation. Boot only offline. Check state, SQLite integrity including WAL,
session invalidation and outstanding effects before any promotion. For
rollback, approve a compatible previous release and restore point, fence the
old VM and reconcile side effects first. Never reconnect a restored owner
session automatically. No in-place downgrade or automatic promotion.
