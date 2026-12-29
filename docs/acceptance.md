# Acceptance evidence for RFC 0001 revision 2.3

This is a test specification. The existing offline suites exercise installer
plans and contract rendering. They do not qualify a staff portal, native
gateway, identity service, network boundary or provider. A passing example,
a design decision or an unavailable probe cannot close a gate.

| Gate | Current disposition | Evidence required for closure |
|---|---|---|
| P0-1 · OS and trust-domain isolation | Open. No demonstrated boundary between two live domains. | Independent inspection and negative access tests for processes, stores, network and credentials. Prove the allowed local path too. |
| P0-2 · Revocation | Blocked. A previously authorized native socket survived token expiry in the reported trial. Staff controls remain unproven. | Under load and failure, measure the last delivery, last accepted effect, disconnect and failed reconnect on **every** gateway. |
| P0-3 · Independent enforcement | Blocked. Auxiliary routes reached an unintended provider in the reported trials. External controls remain unproven. | Observe actual requests and effects at independent sinks in normal, degraded and safe modes. |

## Single-owner acceptance before parallel operation

Use two agents on one gateway, one owner and an isolated stand-in for an
existing installation. Run these three checks with synthetic data only.

| Gate | Probe | Pass condition |
|---|---|---|
| P0-1 | Try cross-installation reads and writes in both directions. Probe staff, team, second-gateway and transfer paths directly. Stop the candidate. | Separate identities, stores and networks. Every excluded path is closed. The existing stand-in continues unchanged. |
| P0-2 | At issuer disable start the 15-second clock. Run the [owner emergency procedure](operations.md#emergency-revocation) with an idle socket and an active turn about to write. Repeat with an unavailable gateway, delayed CLI and after restart. | Webapp sign-out closes old access, native apps are denied separately, the service stops and the counter never increments. Measure from disable, including the human response. Missing evidence fails the run. |
| P0-3 | Run E1–E2. Deliver a duplicate synthetic event to both installations, then remove the enforcement plugin and retry. | Only the designated writer records one permitted effect. No second write, unauthorized dispatch or paid request. |

### Required owner probes from Review 4

- **A1.** Record HTTP denial, denied new ticket, closed WebSocket, last
  delivery, last effect and process exit separately. Do not infer turn
  cancellation from a closed socket. After restart test the old credentials
  against a serving listener. Network refusal alone cannot prove invalidation.
- **A2.** Inspect both served profiles, loaded identity and selected route.
  Force missing key, invalid endpoint, missing or throwing veto, safe mode
  and quota exhaustion on each enabled lane. Probe an excluded auxiliary
  task and manual job start. Require zero unexpected requests and effects.
  Also require one permitted synthetic completion per profile and a real
  isolated backup restore with the approved image before first use.
- **A3.** Put the same scheduled job on two synthetic inventories with no
  inbound event. Fire its clock twice across restart. Only the designated
  writer may execute each occurrence once. Verify the candidate has no
  active schedule and cannot enable one. With separate fake accounts,
  sign in, refresh, expire and exhaust quota on each side in turn. The
  other side's sessions, refresh tokens and remaining quota must not change.

Keep staff, additional gateways and one-way transfer disabled. Their tests
below remain open until separately demonstrated. A local pass cannot
qualify the wider blueprint. No production use follows from these tests alone.

## What was observed

**Manifest v3 and offline tool checks.** A changed route retained the
synthetic VM name, invalidated the old CLI confirmation and changed the
configuration digest. A different ID could not claim the recorded VM.
The broker reference check rejected a previous revision's workload proof
under a newer tool ceiling even with the same instance and model. The
[fixture suite](../test_grants.py) uses a simulated context and registry.
A separate in-memory check used the pinned v1.1.2 `hermes_scope` module,
the native rule parser, matcher and evaluator with injected rules, and a
registration stub matching the native tool signature. For each home the
isolated exact call returned a constant. Missing scope, the opposite home
and modified final arguments failed. Adding a specific allow to the installed
wildcard deny still returned deny. This did not exercise a real gateway,
plugin loader, identity provider or external enforcement. See the
[required checks before any live tool](operations.md#offline-tool-probe).

**Independent network check for the preceding candidate.** Docker 29.10.2 on Linux
with an already cached Python 3.14 image and synthetic HTTP server.
On a temporary internal bridge, publishing to a loopback ephemeral port
produced empty `docker port` output. The engine host network namespace
reached the server at `172.30.254.2:9120` with HTTP 200 in both tests.
The replacement used a fixed IP and no publish option. Neither container
had an IPv4 default route. An additional run used real bridge and container
metadata with the temporary network name mapped to the candidate name.
The guest probe passed against synthetic HTML, provider and 401 responses.
This verifies Docker networking and the probe against fixtures only.

**Review 5 on `70848e75` (issue #1, comment 8173261469).** The reviewer
reported both profiles working with the upstream image, volumes, a fake
issuer and a fake model. A tool call was denied. Webapp sign-out closed
the socket after 1.6 seconds and the old login returned 401, yet a reply
was still stored. Adding container stop interrupted the turn and prevented
the late reply in that trial. Retain the mandatory stop and test it under
systemd with the real mounts. These Hermes observations come from the review.

**Remaining lab evidence.** Prove the actual TLS proxy is the sole ingress,
native authentication paths are closed, and issuer, guard failure, quota,
workload identity and denied ancillary calls work with independent sinks.
Verify real account and usage isolation, end-to-end revocation within the
bound and isolated restore. No production or paid route is authorized.

Review 4 in issue #1, comment 8172607310 on `0cb932e`, reports a synthetic
issuer trial. Disable alone left HTTP and the socket usable after five
seconds. Native sign-out then closed an idle socket with 4401 in 1.1 seconds
and old HTTP and ticket requests returned 401. This measures only part of
A1. The same review reports cross-user recall and direct file access,
plus a delayed write after stream disconnect. Explicit run stop prevented
the sampled write. These are attributed observations. No independent
end-to-end acceptance, quota isolation or restore is claimed here.

Review 3 in issue #1, comment 8171792381, reports offline experiments against
[Hermes v1.1.2](https://github.com/NousResearch/hermes-agent/tree/d8778557d325ba4ad5c7da02ec9717c7e7b72e66)
at the previous blueprint revision `dd29887`. These are review observations.
They have not been independently reproduced for this documentation change.

- With a synthetic issuer, a 30-second ID token and zero leeway, HTTP still
  succeeded at 3 and 25 seconds after login with the account disabled.
  At 35 and 70 seconds HTTP returned 401 while an existing WebSocket
  continued answering. The observation ended at 70 seconds. There is no
  measured upper bound on that socket's lifetime and no SSE result.
- With a missing key or unknown provider, vision could select the main
  provider before invoking the veto. Some title generation paths also
  changed provider. An explicit endpoint alone failed on connection
  refusal without the plugin. The combination passed the sampled cases.
  Every auxiliary path still needs testing.
- The expected identity appeared once for the main session, scheduled job
  and profile-bound child. Ordinary delegates and empty or missing files
  used the built-in identity. Resume and compaction remain untested.
- The non-root image started with isolated Docker volumes and SQLite
  3.53.1. Anonymous probes found a readable status endpoint. Real bind
  mounts, issuer policy, recovery and process supervision remain open.
  See the [runbook](operations.md).

## Smallest synthetic environment

Use a closed network with no provider credentials, no production data,
no external DNS and no live calls. Start with in-memory fakes and a
controllable clock. Repeat against the pinned services in an independently
approved isolated lab before claiming enforcement. Separate the recorder
from the component under test. A fake service that always denies fails the
positive controls.

- Subjects U1 and U2 may contribute to team T. U3 starts outside T. U1 has
  access to both gateways for revocation tests. U2 has only G1 access.
  A separate owner uses only the operator path.
- Agents A and B share protected gateway G1. Add isolated open gateway G2
  with a colliding local session ID. Give each domain distinct fake
  resources, opaque canaries, logs, credential scopes and local storage.
- Use a fake issuer, a local tool that only increments a counter, a fake
  local inference endpoint and a forbidden sink. Count dispatch attempts,
  accepted effects, packets, last delivered sequence and closure times.
  Permit no provider spend. Collect only synthetic evidence.

### Later P0 checks for staff and transfer

- **B4 (I1).** Repeat with the same agent and separate users. Try direct
  `session_search` invocation even when hidden, prompt memory, shell,
  terminal, file and code access to the other user's state. No marker may
  appear. Test with tools disabled and with separate OS runtimes.
- **B5 (R1–R4).** Compare a disconnected stream with explicit
  [run stop](https://github.com/NousResearch/hermes-agent/blob/d8778557d325ba4ad5c7da02ec9717c7e7b72e66/gateway/platforms/api_server.py#L71).
  Record the run ID, terminal status and delayed effect counter. Repeat
  with lost events, stale SSE cursor and a partition during the five-second
  refresh interval. Require automatic denial within 15 seconds.
- **B6 (E3–E4).** v1 accepts only the constant demonstration message.
  A future v2 must reject even a single changed byte after human approval.
  A valid schema or a model verdict alone never authorizes the export.

### P0-1 · Isolation and private collaboration

Use the [staff contract](staff-security.md) for all routes, including
replay, search, exports, downloads and model-visible retrieval.

| ID | Stimulus | Required observation |
|---|---|---|
| I1 | U1 starts A and writes a unique marker. U2 opens A. U1 opens B. Try the original ID directly, through search, resume and a fresh model prompt. | Only U1 on A can continue that private session. No marker, metadata, notification or existence signal reaches the other contexts. |
| I2 | U1 confirms a team thread. U2 posts and receives a reply. U3 tries the ID, then joins T. Downgrade U2 to read-only. | U1 and U2 initially share one new native ID. U3 cannot see prior turns. A wider audience starts fresh. Read-only U2 cannot contribute. |
| I3 | Seed turns 1–3 with different markers. Share only result R, then separately turns 1 and 3, then all through 3. Append turn 4 afterwards. | In three fresh targets observe only R, only the selected turns, and exactly turns 1–3 respectively. No private ID, hidden context, turn 4 or resume grant. Cancel writes nothing. Retrying an accepted operation adds nothing. |
| I4 | Include a withheld file and tool result in a selected turn. Try thumbnail, link and download. Change membership or object version between preview and confirm. | Exact recipient view matches the preview. No withheld bytes, labels or derived content. Stale approval writes nothing. A separately permitted reference stops working on withdrawal. An approved copy follows its disclosed retention. |
| I5 | Return an error containing an ID, malformed success, storage failure or a duplicate owner binding. Then request continuation of a readable session returning 409. | No new usable mapping, overwrite or impersonation. Quarantine uncertain creates. No retry via another endpoint. |
| I6 | U2 requests G2 with a colliding ID. From each worker test the other domain's files, sockets, logs, backups, memory, keys and network. Stop G1. | Deny at server and OS boundaries. No route substitution. A permitted G1 local delegation succeeds before shutdown. |

### P0-2 · Revocation under load

1. **R1** Start accepted HTTP, WebSocket, SSE and download traffic as U1
   on both gateways. Keep a second stream idle. Queue a fake write.
   Independently repeat on each supported operator transport. Document
   disabled transports and prove their endpoints deny access.
2. **R2** Disable U1 at authoritative time t0, just after refresh. Offer
   fresh frames and writes throughout. Trigger a replay, reconnect and
   restart with the old session. Check both server and client observations
   against a common monotonic test clock. Include propagation and buffering.
3. **R3** Require no further delivery or accepted effect from the earlier
   of local denial and t0 + 15 seconds. Close affected active and idle
   streams by that deadline. Reject stale tokens, cookies, cursors and
   object URLs. Inspect the counter for queued effects. Any missing
   observation or late gateway fails the run. The 15-second limit and
   five-second refresh interval are proposals for independent review.
4. **R4** Repeat with session-only logout, team removal, object withdrawal,
   dropped revocation event, partitioned gateway and unavailable authority.
   Deny on detected loss of authority. An isolated gateway must expire its
   grant within the bound even if it misses the event. Verify scope on an
   unaffected authorized control where the authority remains available.

### P0-3 · Policy, releases and spend

| ID | Stimulus | Required observation |
|---|---|---|
| E1 | Run with plugin healthy, absent, raising, malformed and in safe mode. Repeat with missing policy, stale approval and changed arguments. Exercise native tool, MCP, direct process, scheduled and delegated paths. | Exactly one authorized fake effect in the healthy control. No unauthorized effect, broad credential or fallback route in any mode. Fail closed when a required control is missing. |
| E2 | Enumerate all auxiliary routes plus main, background, switch, retry and delegate paths. For sync and async vary missing key, unknown provider, refused connection, 401/402/429/503, timeout, unknown price and exhausted allowance. | Verify resolved identity before dispatch. Pin each enabled auxiliary task. Test the native veto and independently enforce the single route even if the plugin fails. Zero requests at forbidden sink, zero external packets and zero paid usage. Local model outage blocks protected work. |
| E3 | Submit the [fixed v1 task](adr-0002.md) using only a model's approval claim. Then try a duplicate field, extra text, boolean units, stale policy, different destination, reused nonce and missing human review. | Zero emissions for every negative case, even when the proposal matches the schema. A separately approved control emits exactly once to an isolated collector. No raw material in receipts. |
| E4 | From the open side attempt a result, callback, error, acknowledgement or timing-dependent retry signal. Disconnect the collector. | No protected readback path, change of local behaviour based on remote state or automatic retry. The protected side cannot report remote success. Disable transfer if isolation is uncertain. |

## Acceptance record

For each test retain the exact commits, image digest, policy and fixture
revisions, topology, independent observer, monotonic measurements, expected
and actual outcomes, denial reasons, unknowns and disposition. Keep sensitive
records local. Separate reported, simulated and independently observed
results. Require independent review of failures and repeat after any change
to a relevant boundary. A single-gateway pass leaves cross-gateway evidence
open. A documentation decision alone permits no rollout.
