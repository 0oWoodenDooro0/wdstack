---
name: to-spec
description: "Turn the current conversation into a spec and publish it to the project issue tracker: no interview, just synthesis of what you've already discussed."
disable-model-invocation: true
---

This skill takes the current conversation context and codebase understanding and produces a spec. Do NOT interview the user; just synthesize what you already know.

Publish using the issue tracker configured in `docs/agents/issue-tracker.md` (and triage labels in `docs/agents/triage-labels.md` if present). If `docs/agents/issue-tracker.md` is missing, ask the user directly where to publish instead of running `setup-matt-pocock-skills`.

## Process

1. Explore the repo to understand the current state of the codebase, if you haven't already. Use the project's domain glossary vocabulary throughout the spec, and respect any ADRs in the area you're touching.

2. Sketch out the seams at which you're going to test the feature. Existing seams should be preferred to new ones. Use the highest seam possible. If new seams are needed, choose them at the highest point you can. The fewer seams across the codebase, the better - the ideal number is one.

3. Write the spec using the template below and publish it directly to the resolved tracker without pausing for seam confirmation (unless the user explicitly asked to review seams first). Apply the `ready-for-agent` triage label on remote trackers (creating the label if missing). Also save the published spec (with its issue URL/ID) to `<coordinator-scratch>/spec.md` so downstream `$to-tickets` and `$implement-spec` runs can reuse it locally after compaction. Summarize the published link and chosen testing seams in your reply so the user can adjust afterward if needed.

<spec-template>

## Problem Statement

The problem that the user is facing, from the user's perspective.

## Solution

The solution to the problem, from the user's perspective.

## User Stories

A numbered list of user stories covering every **in-scope** behavior and settled edge case (park deferred or non-MVP business logic under `Out of Scope` instead of padding). Each user story should be in the format of:

1. As an <actor>, I want a <feature>, so that <benefit>

<user-story-example>
1. As a mobile bank customer, I want to see balance on my accounts, so that I can make better informed decisions about my spending
</user-story-example>

## Implementation Decisions

A list of implementation decisions that were made. This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Technical clarifications from the developer
- Architectural decisions
- Schema changes
- API contracts
- Specific interactions
- UI design references (Stitch Project/Screen IDs and `DESIGN.md` path, when applicable)

Do NOT include specific file paths or code snippets. They may end up being outdated very quickly.

Exception: inline a compact table or snippet when it encodes a decision more precisely than prose can—such as a domain model decision table, entity state machine, ownership/snapshot invariant, reducer, schema, or type shape (noting briefly if it came from a prototype). Trim to the decision-rich parts only.

## Testing Decisions

A list of testing decisions that were made. Include:

- **Must Not Break**: one sentence naming the single failure that would break user trust ("If X breaks, users stop using this"), and note whether pure state/money/permission invariants warrant `/home/user/.gemini/config/skills/verify-properties/SKILL.md`
- **Verification Gaps (if any)**: missing harnesses, sandboxes, evals, or fixtures that must be built first so agents can verify changes reliably
- A description of what makes a good test (only test external behavior, not implementation details)
- Which modules will be tested
- Prior art for the tests (i.e. similar types of tests in the codebase)

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Any further notes about the feature.

</spec-template>
