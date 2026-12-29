# Staff UX and security contract · revision 1

Normative design for [RFC 0001](rfc/agent-harness-blueprint.md). Implementation
and runtime qualification are pending. Staff controls apply wherever staff access is enabled, even on one gateway.
The [single-owner configuration](adr-0002.md) excludes staff access.
Operator revocation in section 4 still applies.

## 1. What a user can see and do

| Action | User-visible result | Server requirement |
|---|---|---|
| Open an agent | **Private** is selected. Show the signed-in account and agent. | Resolve the allowed domain and create a personal session only for this user and agent. Group membership alone never opens another person's session. |
| Start a team chat | Choose **New team chat**, inspect the group and audience, then confirm. Keep a persistent Team label and recipient indicator next to the composer. | Create a fresh native team session. Authorized contributors can read and post to the same thread and receive agent replies. A reader cannot send. |
| Share a result | Choose one deliverable and version. Preview the rendered copy or scoped reference in the selected team chat. | Publish only that object. No source transcript, prompt, internal provenance, private URL or right to continue the source. |
| Share history | Choose specific turns, a range or explicitly **All history through this turn**. Show the exact cut-off and selected messages. | Publish an approved snapshot to the team thread. Full history excludes future turns, hidden context, raw credentials and unapproved objects. |
| Cancel or change the selection | No message appears until the final confirmation. | Invalidate the old approval. Never mutate a private session into a team session. |

A private chat is private from other staff, including colleagues using the
same agent. Tell users that trusted system operators retain owner access.
Team members can converse with each other and the agent. Clearly distinguish
personal and team histories in navigation, search, notifications and reply
targets. Never silently reuse the last team destination for a new private task.
Show audience and scope in text as well as colour. All controls, including
the final preview and cancel action, must work with a keyboard and screen reader.

## 2. Sharing transaction

1. Authorize source read, explicit share permission, target membership,
   ability to post and classification compatibility. Source and team must
   share the same authorized domain. Check every selected turn, including
   quoted replies, hidden metadata, embeds and generated summaries.
2. Build the exact recipient view. Show the team, the current authorized
   audience, message range, content, redactions, versions, copy or reference,
   expiration and excluded items. Preview with the recipient's effective
   rights. If views differ, use the safe common subset or require separate
   approvals. No inaccessible thumbnails, titles or links.
3. Attachments, tool outputs and derived artifacts have separate IDs,
   versions and grants. Default to withheld. Selecting a turn never selects
   its objects. Check embedded content for sensitive material too. A missing
   permission blocks that object. A change to what will be sent requires
   another preview. Raw tool traces and credentials cannot be shared.
4. Record affirmative confirmation bound to subject, source revision,
   exact rendered bytes, selected object versions, target session, audience
   snapshot, policy revision, expiry and operation ID. Recheck all grants
   and the target immediately before writing. Reject stale inputs, including
   a changed group or an edited deliverable. Cancel has no effect on either
   transcript. No preselected consent or background sharing.
5. Use an idempotent append or reconcile by receipt before any retry.
   Write an approved, immutable copy in the destination or a revocable
   reference scoped to the object. A reference requires current source
   object and destination grants on every dereference. It never grants
   access to the source conversation. Never use an unrestricted bearer link. A copy has its own
   approved retention and deletion policy. Explain the difference in the
   preview. An edit to the original never silently changes a copy.
6. Return a minimal receipt and show what actually appeared. Do not expose
   private session IDs or access links to recipients. Revocation blocks
   future access under the affected grant. It cannot recall a download.
   If revocable material would persist in a native transcript or model
   memory, keep it out of that context and expose only the checked reference.

## 3. Ownership and history

The backend derives identity from a verified issuer and stable subject.
Ignore untrusted identity headers. Use an allowlist of method and route
pairs. Authorize the exact operation against current group, domain, agent,
session, object, version and effect before each native request. Deny unknown
routes. Return an indistinguishable denial for unknown and foreign IDs.
No raw passthrough, browser API key, owner socket, CLI, shell, configuration
or database escape path. The native API server is the only staff integration.

Bind `(domain, gateway, agent, native_session_id)` once to a personal owner
or team audience after a validated successful create. Check the response
schema and returned identity. A failure response carrying an ID never creates
a binding. Persist atomically before revealing the ID. On collision, uncertain
outcome or failed persistence, quarantine and reconcile. Never reassign an
orphan. The portal holds authorization metadata, revisions and receipts only.
Hermes owns the transcript, including authorized team posts.

Read, contribute, resume, export, share, approve, search and fetch are
separate rights. A native 409 stays a refusal even when the transcript is
readable. Serialize concurrent turns by revision, reject stale submissions
and deduplicate retries. Use the same native team ID only within that
authorized conversation. Never attach a private session as team context.

Team access is the intersection of current membership and the approved
audience. New members do not automatically receive earlier turns.
Removing and re-adding a member never resurrects an earlier grant. Start a
fresh team session for a wider audience and carry over only explicitly
reviewed content. After removal, deny the former member and revalidate the
remaining members. Freeze the thread if context safety cannot be guaranteed.
Apply these rules to model-visible history, retrieval, agent memory, caches,
files, suggestions, search snippets and notifications. Disable shared memory
or isolate it per scope when privacy cannot be proven. Hiding earlier turns
in the UI alone cannot prevent their reuse in a reply.

## 4. Revocation contract

**Proposed acceptance bound for review: 15 seconds end to end.** Start at
the authoritative change, including identity propagation, cache leases,
fan-out, buffered events and disconnect time. Recheck at least every five
seconds on live connections, including idle ones. Measure elapsed time with
a monotonic clock. A local installation may require a tighter bound.

- An account disable affects every route. A session logout invalidates
  that session everywhere. A group removal affects the matching grants.
  An object withdrawal blocks its bytes. Distinguish these cases in tests.
- Revalidate identity, current membership and scope on every request,
  subscription, replay, reconnect, pending delegated effect and final
  delivery. Bind access to a current authorization revision. Use revocation
  events plus bounded independent refresh from an authoritative source.
  A token with old claims is insufficient. An unavailable authority,
  stale lease or missing policy fails closed.
- On detection, fence queued operations, stop delivery, discard unsent
  buffers and close affected WebSockets, SSE streams and downloads. No new
  protected data or effects after local denial or the deadline, whichever
  comes first. Deny reconnect with an old cookie, token, cursor or URL.
  Reconcile effects already committed. Do not claim to undo them.
- Track revocation separately on every gateway, even after a partition or
  restart. Missing confirmation by the bound blocks the affected route.
  Keep remaining authorized sessions functional when safely separable.
  A gateway must enforce the deadline locally even if disconnected from
  its coordinator. Never renew a lease from stale upstream claims.
- Apply the same bound to trusted operator access through a revocation-aware
  ingress. Limit connection age and token lifetime as defence in depth.
  Token expiry or revocation alone cannot close an existing socket. Until
  the bound is proven, keep remote ingress closed. See the [operator
  emergency procedure](operations.md) and [test scenarios](acceptance.md).
