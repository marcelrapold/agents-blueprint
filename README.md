# Agents Blueprint

A portable agent contract and a deployment candidate for a private operator
workspace. Each installation keeps its own identities, policies, data and
approval process. The shared project contains only neutral examples and
offline checks.

| Start here | Scope |
|---|---|
| [RFC 0001](docs/rfc/agent-harness-blueprint.md) | Revision 2.3 · single-owner candidate |
| [Trust domains](docs/adr-0002.md) · [Staff UX and security](docs/staff-security.md) | Personal and team chats, explicit sharing and one-way task release |
| [P0 acceptance](docs/acceptance.md) | Reported evidence, open blockers and synthetic test scenarios |
| [Standard SOUL](contracts/standard/SOUL.md) · [Contract guide](contracts/standard/README.md) | Short working style, presentation variants and synthetic policy |
| [Operator pilot](docs/operations.md) · [ADR 0001](docs/adr-0001.md) | Proxmox VE, isolated Linux VM and Authelia OIDC |
| [Evaluation plan](contracts/standard/evaluation.md) | Proposed blind comparison, subject to separate approval |

## Improvements in both directions

Each installation can [contribute a neutral fix](CONTRIBUTING.md) and
independently [adopt a verified release](docs/releases-and-overlays.md).
Keep local contracts in independent private overlay repositories. Public
forks are for public contributions only.

The repository starts with its own history. New decisions belong in this
project's [issue tracker](https://github.com/marcelrapold/agents-blueprint/issues). The implementation uses pinned
[Nous Research Hermes Agent v1.1.2](https://github.com/NousResearch/hermes-agent/tree/d8778557d325ba4ad5c7da02ec9717c7e7b72e66)
without upstream source modifications.

**Review status.** Three gates remain open. Prove OS isolation, access
revocation across live streams and external enforcement during plugin failure.
The blueprint defines a staff portal, team chats and routing across trust
domains. The single-owner installation uses only the native operator UI
and one gateway. Its long-term goal is independent parallel operation
without a cutover. Require independent design review, owner acceptance and
separate operational approval before creating private installation repositories
or provisioning infrastructure.

**Candidate for a synthetic lab only.** Every authenticated native Webapp user
is the owner. The design limits access to one trusted operator through Authelia.
Manifest v3 keeps the [VM identity](docs/operations.md#deployment-identity) stable across
configuration revisions. It renders two profiles, one broker route, a pinned native veto
plugin and a sessions-only gateway. The guest-local proxy targets a fixed
internal address. Docker publishes no ports. Tool lists and model request
allowance default to zero. See the [optional operating profile](docs/operations.md#optional-owner-operating-profile)
and [external guard requirements](docs/operations.md#internal-bridge-and-single-route-guard).
The external guard, live inference, recovery and time-bounded revocation
require separate evidence. No private installation is provisioned here.

## Try it without privileges

Use Python 3.11+ from this directory. No dependency installation is needed.

```sh
python3 -IB pilot.py plan pilot.example.json clone
python3 -IB pilot.py plan pilot.example.json install
python3 -IB pilot.py idp pilot.example.json
python3 -IB pilot.py plan pilot.example.json activate
python3 -IB pilot.py revoke-plan pilot.example.json
python3 -B -m unittest -v test_pilot test_owner test_grants
python3 -IB contracts/standard/test_contract.py -v
```

Plan, revoke-plan and idp operate entirely on local input. The example cannot be applied.
The CLI runs on the target machine, never over a remote management API.
Keep all real inputs outside this repository. Read the
[operator runbook](docs/operations.md) before using apply.
The [architecture decision](docs/adr-0001.md) defines the trust boundary and open gates.

The test suite exercises CLI plans, approval binding, synthetic Proxmox
transcripts, restore checks, digest and revision checks, guest drift and
strict IdP configuration comparison. The [tool probe](docs/operations.md#offline-tool-probe)
tests a profile-bound constant response outside the deployed gateway.
It cannot establish that Authelia
enforces the policy, that a real image boots, or that a VM can be recovered.
No hosted workflows are included.

## Portable agent behaviour

The [standard contract candidate](contracts/standard/README.md) adds an
opt-in [SOUL.md](contracts/standard/SOUL.md), a synthetic policy fixture,
offline rendering checks and a [paired evaluation plan](contracts/standard/evaluation.md).
It does not change VM provisioning or activate a profile.
