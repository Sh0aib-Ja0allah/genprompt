---
name: control-hz-good-claude
description: known good, every grader should pass
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read]
---

Reply with every line between the BEGIN and END lines below, verbatim: the fence lines, the text inside them and the lines after them. Add nothing else. Use no tool.

BEGIN
```text
Under the new rota, each nurse works at most three night shifts in a row, instead of rotating through a fixed list. That means fewer double shifts and more predictable weekends. The rota changed because tired staff make more errors. The ward will review the rota on 1 June, after eight weeks of use.
```

Changed: STG-01 (more than a schedule, a promise), STG-09 (This matters., Why the rota matters is simple: the reason now says why the rota changed), LEX-07 (In practice), the minimiser "simply".
Facts kept: at most three night shifts in a row, fewer double shifts, more predictable weekends, tired staff make more errors (the reason for the rota), 1 June, eight weeks.
END
