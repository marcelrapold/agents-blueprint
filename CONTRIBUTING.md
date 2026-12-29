# Contributing to Agents Blueprint

Every installation can propose a generic improvement. Each operator decides
which reviewed releases to import. Participation gives the public project
no access to an installation.

```text
independent private overlay                  public blueprint
  observe a local problem
  reproduce with synthetic inputs  ------->  clean public change + failing test
                                              independent review at exact commit
                                              signed, versioned release
  inspect verified release         <-------  immutable manifest and artifacts
  plan, test parity, approve locally
  activate or recover
  report only a neutral reproducer  ------->  next public change
```

## Keep the repositories separate

[GitHub forks of public repositories are public](https://docs.github.com/en/pull-requests/reference/forks#visibility-of-forks).
Use an **independent private repository** for each organization's overlay.
A public fork is appropriate only for a public contribution made entirely
from public material. Never put a local contract, personal data, endpoints,
deployment identifiers, internal links, tokens, policy assignments or private
history in a public branch, issue, comment, artifact or test log. A draft PR
does not create a private workspace.

## Bring a local improvement back

1. **Classify locally.** Describe the expected observable behaviour and the
   smallest failure. Keep local settings and business rules private. If the
   gap belongs to upstream Hermes, document the pinned version and supported
   extension point. Seek separate authorization before contacting upstream.
2. **Check rights before export.** Record the origin, authorship, permission
   to publish, dependency licences, IP review and reviewer privately.
   Public visibility alone grants no permission to reuse code. Stop if rights
   are unclear or if a neutral example would identify the source.
3. **Reproduce independently.** Use an isolated clone of the public repository
   at the reviewed public base, with no private remote, shared object store,
   worktree, credentials or configuration. Create a fresh public branch.
   Reimplement the smallest change using fabricated names and inputs. Show
   the regression test failing on the base and passing after the fix.
4. **Review the export before any push.** Have a second person inspect every
   commit, the full diff, binary and generated files, hidden files, paths,
   author metadata, messages, trailers and links. Run a local secret and
   personal-data scan over the complete proposed range. Check provenance and
   licence notices again. Keep the private checklist inside the organization.
   A clean final snapshot cannot clear a disclosure in an earlier commit.
5. **Cherry-pick only an already cleared, standalone public-safe change.**
   Prefer rebuilding from scratch. If an isolated export is necessary, review
   its complete patch and metadata privately first, recreate it on a clean
   public base and inspect the staged result again. Never pull a private
   branch into the public clone, merge its ancestry, copy private commit IDs
   into trailers or push a mirror. If in doubt, discard the export locally
   and start a clean reproduction.
6. **Open a public PR after approval to publish.** Include only the neutral
   evidence below. Require an independent reviewer on the exact head. A new
   commit invalidates the previous review. A merged PR changes no installation.

## Minimum public PR record

- Public base and candidate revisions, observed failure, intended behaviour
  and a minimal synthetic reproduction.
- Before/after results, negative cases, limitations and tests still pending.
- Security, API, schema, cost and upgrade impact. Identify the owner and
  retirement condition for a workaround.
- Confirmation that provenance, publication rights, complete history and
  secrets checks passed. Do not attach private review evidence.
- Compatibility, migration and rollback notes. Link the public issue and
  identify the next release class.

Run from the project root using Python 3.11 or newer.

```sh
python3 -B -m unittest -v test_pilot
python3 -IB contracts/standard/present.py check
python3 -IB contracts/standard/test_contract.py -v
```

These checks need no live service. Never use production data or paid calls
to demonstrate a change here. If a disclosure is suspected, stop publication,
notify the responsible owner privately and follow the local incident process.
Do not paste sensitive evidence into an issue.

See [release and overlay procedure](docs/releases-and-overlays.md) for the
return path to all participating installations.
