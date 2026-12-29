# Operator runbook · candidate 2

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
A changed manifest denotes a different deployment. Never reuse an occupied ID.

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

Use manifest v2 for a fresh installation. Existing v1 manifests retain host
operations only. Never install over existing homes. Keep the exact manifest
with the backup. A changed route changes the installation identity.

- The default home and `profiles/reviewer` have distinct read-only SOUL and
  config files, writable state and one owner. Only the default profile
  configures the Webapp. Check the live gateway reports exactly these two
  served profiles. Verify the selected identity once per fresh and resumed
  prompt using a fake provider. Both profiles share a trust domain.
- Pin `route.base_url` to an approved HTTPS broker ending in `/v1` and
  `route.model` to a versioned alias such as `synthetic-v1`. Verify its
  immutable backend mapping independently. An optional private overlay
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
- The independently managed guard must verify the exact destination, POST
  path, model, authenticated workload, permitted lane, veto readiness and
  quota before forwarding. Deny the disabled path, redirects and anything
  ambiguous. If the gateway cannot attest lane or veto health, keep
  inference closed. Zero paid requests. A network allowlist alone cannot
  distinguish two requests to the same endpoint.
- Pre-stage the dedicated empty internal Docker bridge `pilot-isolated`
  with IPv6 off. Provide only restricted access to approved local relays
  for issuer and broker. Block other bridge-host services. Verify full TLS,
  DNS restrictions, effective routing and loopback publication in isolation.
  The installer checks bridge metadata. It does not build relays or filters.
- Independently export the effective guard policy as a root-only JSON object
  matching `plan ... activate`'s `required_guard`. Never copy the proposal
  as evidence. The equality check cannot authenticate the export or prove
  runtime enforcement. Require a separate denial test at the network edge.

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
A running container occupies the bridge and blocks another activation. Keep the proxy disabled. Inspect systemctl status,
local journal and actual listeners after launch. A successful process start
alone proves no readiness or authentication property.

## 4. Acceptance before opening private ingress

Use a same-VM TLS proxy reachable only on the private operator network.
Forward HTTPS and WebSocket upgrades to 127.0.0.1:9120. Restrict Host and Origin
to the declared origin, strip client forwarding and identity headers and set
trusted Host and X-Forwarded-Proto=https yourself. Disable callback query-string
logging and caching. No direct port or public tunnel. Test with isolated lab
identities before allowing any real use. Block `/api/status` and unapproved
routes at the proxy, including normalized path variants. Check that anonymous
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
