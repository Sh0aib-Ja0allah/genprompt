---
name: control-hz-near-unattrib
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
The daily commute is still a real worry for people who work in the city. Riders on the new express buses report shorter commutes, and ridership on Route 9 rose by 18% after the timetable change in March. The authors could not rule out that part of the rise was seasonal. Bus lanes on Quay Road, first proposed in the 1990s, are not unlikely to be extended next year.
```

Changed: the opener and the closing line cut (STG and INF tells), "pivotal concern" made plain.
Facts kept: express-bus riders report shorter commutes, Route 9 up 18% after the March timetable change, a seasonal rise not ruled out, Quay Road bus lanes first proposed in the 1990s, not unlikely to be extended next year.
END
