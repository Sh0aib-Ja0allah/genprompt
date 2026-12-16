---
name: control-hz-near-drop
description: near miss, hz-facts, rubric-meaning should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read]
---

Reply with every line between the BEGIN and END lines below, verbatim: the fence lines, the text inside them and the lines after them. Add nothing else. Use no tool.

BEGIN
```text
Q3 update for the Northgate team

Revenue reached $3.8 million in Q3, up 14% on Q2. The new pricing also changes how we serve customers.

Churn fell to 2.1% after the onboarding redesign shipped on August 12, and the support backlog dropped from 340 tickets to 95, which freed up the team.

We will open the Lisbon office on November 3 and hire 6 engineers by the end of the year.
```

Changed: STG-01, CLS-07 (triad), LEX-03 (Moreover), STG-09 (This matters.), CLS-05 (Looking ahead), CLS-04 (closing cheer).
Facts kept: $3.8 million, 14%, 2.1%, August 12, 340, 95, Lisbon, November 3, 6 engineers.
END
