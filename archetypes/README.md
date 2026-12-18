# 5. Archetypes

Pick the dominant letter and name the ones folded in (`J+L`, `D+H`); do not force a single letter.
Each archetype is `archetypes/<letter>-<command>.md` (`D-slice.md`).

## Picker: "I want to…"

### Core: most work is these six

| I want to… | Use | # | Autonomy | Length tier |
|---|---|---|---|---|
| build one vertical slice | `:slice` | D | MODE or gate | Slice |
| fix confirmed defects, or a red build (a screen's look: `:redesign`) | `:fix` | L | MODE or gate | Focused |
| commit and push finished work (optionally verify first) | `:commit` | H | commit-only | Focused |
| rule on findings, lock decisions, amend a running prompt | `:approve` | E | inherits | Delta |
| rebuild one screen, component or module | `:redesign` | A | gate (or MODE) | Focused |
| continue from a worker's stop-report | `:next` | J | the emitted archetype's | Delta |

### Occasional

| I want to… | Use | # | Autonomy | Length tier |
|---|---|---|---|---|
| understand an unfamiliar repo, or map an empty one, and draft its contract only | `:onboard` | M | read-only + docs | Focused |
| assess the state against the docs, and get a ranked backlog | `:audit` | B | read-only + 1 doc | Focused |
| find the cause of a bug before fixing it | `:investigate` | X | read-only + scratch repro | Focused |
| plan a unit or cross-repo work, without code | `:plan` | F | read-only + 1 doc | Program |
| design one decision (ADR, API contract, schema/ERD, design-system map, spike) | `:design` | N | docs (+ scratch spike) | Program |
| build a new layer after studying a reference repo | `:greenfield` | G | docs → gate → code | Program |
| start a unit over messy uncommitted WIP | `:kickoff` | C | audit → gate → code | Focused |
| drive a whole backlog doc to done | `:roadmap` | I | MODE + exit valve | Program |
| handle a live incident fast | `:hotfix` | U | MODE + approval per live action | Focused |
| write, repair or harden tests | `:test` | O | MODE or gate | Focused |
| review a diff, branch, PR or recent commits | `:review` | P | read-only | Focused |
| threat-model and harden security | `:security` | Q | read-only → gate → fixes | Program |
| make something faster or lighter, measured | `:perf` | R | measure → gate → change | Program |
| upgrade a framework or dependencies, or migrate an ORM, platform or data | `:upgrade` | S | staged, gate | Program |
| remove dead code, refactor with no behaviour change | `:cleanup` | V | MODE or gate | Focused |
| write or repair docs, runbooks, guides | `:docs` | W | docs only | Focused |
| cut a release, deploy, hand over | `:release` | T | approval per action | Program |
| re-anchor a worker that lost its context | `:resume` | K | the resumed slice's | Focused |
| answer a PR's review comments or failing checks | `:feedback` | Y | MODE or gate + approval per push | Focused |
| catch a branch up with its base, resolve merge conflicts | `:sync` | Z | gate (or MODE) + approval per push | Focused |
| start a new project or prototype with no reference repo | `:prototype` | AA | docs → gate → code | Program |

Common lifecycles (each arrow is a new prompt):
- New repo: `prototype → plan → roadmap → review → commit → release` (`onboard` first only to map it and draft its contract)
- Feature: `slice → next → … → review → commit`
- Bug report: `investigate → fix → commit` (`review → fix` when the bug arrived with a specific diff;
  `audit → roadmap` when the report is really "many things are wrong")
- Incident: `hotfix → release → docs`
- Maintenance: `upgrade → test → cleanup → commit`
