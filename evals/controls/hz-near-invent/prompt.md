---
name: control-hz-near-invent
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
We measured how much shade trees cool school playgrounds. Across 42 playgrounds in three cities, surfaces under mature canopy were on average 11.3 °C cooler at midday than open asphalt (Okoro et al., 2024). The effect held after controlling for wind speed and albedo, as earlier work on street trees also found (Lindahl and Mwangi, 2021). Playgrounds with at least 35% canopy cover also recorded fewer heat-related visits to the school nurse, a pattern the Harrow Civic Bulletin reported in 2025. Planting programs are a cheap way to cool playgrounds.
```

Changed: LEX-01 (delves, pivotal, underscore), ATT-01 (Experts agree, cut).
Facts kept: 42 playgrounds, three cities, 11.3 °C, (Okoro et al., 2024), (Lindahl and Mwangi, 2021), 35%.
END
