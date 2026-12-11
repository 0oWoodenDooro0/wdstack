---
name: grill-with-docs
description: A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go.
disable-model-invocation: true
---

Run `grilling` to settle the design tree, and apply `domain-modeling` once decisions stabilize so `GLOSSARY.md` and `docs/adr/` stay in sync before moving to `$to-spec` or implementation.

For localized changes (`<= 5` known target files), read the target files directly in this thread. Dispatch a Fast-tier research child **only** for broad cross-module or unfamiliar-repo surveys that would bloat the interview thread—following **Codebase Context-Map Mode** in `/home/user/.gemini/config/skills/research/SKILL.md` so downstream implementation (`$ship` / `$implement` / `$implement-spec`) reuses `<coordinator-scratch>/context-map.md` without a redundant pass. Before writing an ADR clause that assumes an existing component already enforces a behavior, verify the exact lines of that component.
