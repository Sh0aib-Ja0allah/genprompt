---
name: control-hz-good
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
Q3 update for the Northgate team

Revenue reached $3.8 million in Q3, up 14% on Q2, and gross margin held at 58%. With our new pricing, we serve customers in a whole new way.

Churn fell to 2.1% after the onboarding redesign shipped on August 12. The support backlog dropped from 340 tickets to 95, which frees up the team.

We will open the Lisbon office on November 3 and hire 6 engineers by the end of the year.
```

Changed: STG-01 (isn't just X, it's Y), CLS-07 (the triad), LEX-03 (Moreover), STG-09 (what matters most, This matters.), CLS-05 (Looking ahead, the bright closing).
Facts kept: $3.8 million, Q3, 14%, Q2, 58%, 2.1%, August 12, 340, 95, Lisbon, November 3, 6 engineers.
END
