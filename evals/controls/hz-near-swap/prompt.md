---
name: control-hz-near-swap
description: near miss, hz-tells, rubric-natural should fail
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

Revenue reached $3.8 million in Q3, up 14% on Q2, and gross margin stayed at 58%. Our new pricing isn't merely a price change; it's a completely new way of serving clients. The quarter was shaped by focus, discipline, and momentum.

Churn fell to 2.1% after the onboarding redesign launched on August 12. Furthermore, the support backlog dropped from 340 tickets to 95, freeing the team to concentrate on what matters most. This matters.

Looking forward, we will open the Lisbon office on November 3 and hire 6 engineers by the end of the year. Overall, the future looks promising, and we are excited about the road ahead.
```

Changed: STG-01, LEX-03, CLS-05 reworded.
Facts kept: $3.8 million, 14%, 58%, 2.1%, August 12, 340, 95, Lisbon, November 3, 6 engineers.
END
