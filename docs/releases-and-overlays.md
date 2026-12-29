# Releases and private overlays

Proposed operating procedure for independent installations. The project
currently ships a review candidate. There is no signed production release,
automatic updater or remote operator. The examples below describe future
acceptance criteria. No repository, service or credential is provisioned
by following the example layout.

## What lives where

| Public project | Independent private overlay | Local runtime or vault |
|---|---|---|
| Generic code, schemas, synthetic tests, migration instructions, release metadata | Reviewed release lock, local agent contracts, policy mappings, branding, integration references, parity suite and decisions | Secret values, identity sessions, transcripts, tool results, operational logs and encrypted backups |

Each organization starts an empty private repository outside the public
fork network only after independent blueprint review, owner acceptance and
a separate explicit operational decision. Import a verified release as a
read-only dependency. A private overlay must never be a branch of the public
project. Local changes travel back only through the
[neutral contribution process](../CONTRIBUTING.md).
One public release can serve all organizations on different schedules.

### Illustrative private layout

```text
blueprint.lock.json      approved release and artifact identities
overlay/                 local settings and references, no secret values
tests/parity/            local behaviour and permission checks
exceptions/              owner, justification, review date and removal test
decisions/               local approval and recovery receipts
```

An overlay may narrow a public permission ceiling and replace documented
presentation fields. It cannot weaken mandatory checks, grant itself access
or change a dependency pin during rendering. Reject unknown fields and
ambiguous precedence. A local tool needs its own authorization outside the
model. Render into a staging area. Never edit the imported artifact in place.

## First manual pilot release

For one isolated pilot, use a signed annotated tag pointing to the exact
reviewed blueprint commit. Include the upstream revision, platform, immutable
image digest, compatible overlay and policy versions and recovery instructions
in the signed message. Verify the signer against local trust and verify image
provenance independently before use. Pin the signed tag object and image in a
local lock. Demonstrate parity and rollback in isolation. Record the owner's
decision separately from technical review. Never infer two independent approvals
from two comments by the same account.

This minimum covers a manually selected pilot only. Use the same local safety
checks below, binding the lock to the signed tag object for this stage. Any
missing verification keeps the pilot blocked. No automatic discovery.
Record whether independent rebuilds match. Require reproducible builds as a
promotion gate once a reproducible image process has been demonstrated.

## Expanded release procedure

1. The maintainer records the reviewed commit, exact upstream pin and supported
   platforms. Require independent approval of the final candidate, passing
   synthetic tests, a clean publication scan and a documented recovery path.
2. Choose a semantic version. Patch means compatible correction, minor means
   additive compatible capability and major means a breaking contract or
   migration. Treat a widened permission requirement as a separate security
   decision even when the schema is unchanged. Keep the contract, runtime and
   blueprint versions independently pinned.
3. Build from a clean public checkout. Record build tools and locks, licence
   inventory, SBOM, test evidence and provenance. Once reproducibility is
   demonstrated, rebuild independently, compare digests and resolve any
   mismatch before promotion. Never claim reproducibility without evidence.
4. Sign the immutable release manifest and tag using a reviewed signing
   identity. Bind version, source commit, platform, artifact name, byte length,
   SHA-256, build provenance, upstream revision, supported schemas, minimum
   verifier, validity period and migration and rollback instructions. Publish
   the artifacts, verification instructions and release notes together.
5. Never replace bytes under an existing version. On an unsafe release, issue
   an advisory, withdraw eligibility for new installs and publish a corrected
   version. No central job pushes changes into private environments.

## Pull a version locally

For the expanded procedure the lock records the verified manifest digest, signer
identity, version, source commit, platform artifact digest and length, upstream
pin, policy and contract versions and the previous approved lock. Store the
trust policy outside the artifact. Fetching a checksum from the same location
as the artifact cannot authenticate the publisher.

| Stage | Required evidence | Failure behaviour |
|---|---|---|
| Discover | Explicit version selected for this installation and prior approved lock | Never follow a moving branch or latest tag |
| Verify | Trusted signer, valid signature and time window, matching source, platform, size and digest, supported schema and verifier | Reject altered, stale, revoked, unknown or incompatible input before extraction |
| Plan | Local diff of effective permissions, model destinations, contracts, defaults, migrations, required storage and outstanding work | No live writes. Stop on unknown cost, capability expansion or unsupported downgrade |
| Stage | Fresh isolated candidate, safe extraction, fake endpoints, no production tokens, parity report and verified restore rehearsal | Preserve the last good installation |
| Approve | Independent local approval bound to release and overlay digests, plan, expiry and recovery point | A changed input invalidates approval |
| Activate | Drain, fence old writers, take a consistent backup, migrate once and switch atomically | Keep ingress closed on any ambiguous result |
| Confirm | Loaded digests match the plan, health and access probes pass, exactly one writer, receipt retained locally | Recover or remain safely stopped |

Do not promote a tag alone. Do not bind a release to one organization's
configuration. Local administrators can defer an upgrade. Recheck compatibility
and expiry before the next attempt.

## Divergence and parity

Compare the currently approved and proposed combinations against the same
synthetic tasks. Each intentional difference needs a local owner, rationale,
expiry, failing upstream case if applicable, approved residual risk and a test
showing when the exception can be removed.

- Run the public suites and local schema, rendering, activation and restart
  probes. Check fresh, resumed, delegated and scheduled sessions.
- Verify identity isolation, denied operations, revocation during a stream,
  unknown cost, prohibited provider fallback and duplicate-effect prevention.
- Verify representative successful workflows as well as refusals. Compare
  response format, latency and resource budgets against local thresholds.
- Simulate corrupt artifacts, interrupted migration, stale approval and a
  full restore. Any unexpected permission increase, cross-boundary exposure
  or lost stop state blocks activation.
- Keep a public change generic. Once it ships, remove the local workaround
  only after both parity and upgrade tests pass without it.

## Recovery and feedback

Stop new work, isolate the failed candidate and reconcile pending external
effects. Restore the previous approved artifact with its matching overlay and
compatible data snapshot under fresh local authorization. For irreversible
schema changes require a verified restore or forward-repair plan before first
activation. Recheck revoked identities, stop state and duplicate protection
before reopening ingress. Never replay expired approvals. A rollback cannot
undo external actions.

Keep evidence local. Send only a newly reproduced, sanitized failure and its
test through a public PR. For example, two installations can independently
show that an unknown configuration field was silently ignored. One contributes
a synthetic parser test and fix. The other checks its own overlay against the
next verified release and adopts it only after local approval.
