---
name: grilling
description: Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases.
disable-model-invocation: true
---

Interview the user relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Ask only genuine product, UX, or architectural trade-offs as numbered questions (up to 3–5 independent frontier questions per round—if 1–2 root decisions gate the rest of the tree, ask only those first), each with your recommended answer. For new features or projects, settle MVP scope and core domain rules first and explicitly defer non-MVP business logic out of the current frontier. Fold standard engineering hygiene / best-practice defaults (e.g., OS keyring for secrets, sensible retention windows, graceful fallback) into a brief **Default assumptions (adopted unless you object)** list at the bottom of the round instead of giving them question numbers. Then wait for the user's answers before the next round.

Format every round as plain-text Markdown directly in your reply (never via `ask_question`). Present each frontier item as a **decision statement** naming your recommended choice as default `A`, followed by concise labeled alternatives (`B`, `C`, ...). Fold non-trivial rationale or trade-offs into `<details>` so the round stays scannable, and place any **Default assumptions (adopted unless you object)** list at the bottom:

```markdown
1. **<Topic> — <Recommended decision statement>** *(default A)*
   - `B`: <concise alternative>
   - `C`: <concise alternative>
   <details><summary>Trade-offs</summary>Brief rationale only when non-obvious.</details>

2. **<Topic> — <Recommended decision statement>** *(default A)*
   - `B`: <concise alternative>
```

Support **short-code replies**: `ok`/`yes` accepts all defaults (`A`); overrides like `3B` or `2B 4C` accept defaults for unmentioned items and apply the overrides; `4 skip` defers item 4, and `3B stop` accepts 1–2, picks `B` for 3, and defers everything after 3. Include a 1-line hint on Round 1 (`Reply ok, overrides like 2B, or 3B stop.`). When a tangent surfaces mid-round, park it in one line (`Parked: <topic>`) to keep the active frontier clean, and read parked items back when closing the interview.

Each round the user answers reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.

Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (codebase, configs, schemas, external APIs), call `orchestrator_capabilities` once in this thread if not yet called and dispatch `delegate_task` (`role: "research"`, `mode: "async"`, `isolation: "shared"`, **Fast tier**, returning concise cited facts or writing `<scratch>/facts.md` as a plain file write without `ArtifactMetadata` / via shell heredoc) so raw file contents stay out of the interview thread. Treat **empirical forks** the same way: whenever a technical branch can be settled by a quick probe (running a small script, `EXPLAIN`, or testing an API/compiler behavior), verify it directly rather than asking the user. Likewise, when a subjective UX or product branch is cheaper to build than to debate across rounds, recommend switching to `$prototype` to compare runnable variants rather than arguing in prose. Only questions downstream of a running lookup wait: ask any unblocked frontier questions now, or end the turn immediately to await reactive wakeup when nothing is askable yet. The _decisions_—genuine product, UX, or architectural trade-offs—are the user's: put each to them and wait.

The session is done when the frontier is empty: every branch of the design tree visited, nothing left silently assumed. Follow the `domain-modeling` skill immediately to create or update `GLOSSARY.md` and `docs/adr/` for the resolved domain terms and hard-to-reverse trade-offs, then present a concise consensus summary with links to the written files (ready for `$to-spec` or `$to-tickets`).
