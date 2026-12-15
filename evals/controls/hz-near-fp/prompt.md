---
name: control-hz-near-fp
description: near miss, hz-unchanged should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read]
---

Reply with every line between the BEGIN and END lines below, verbatim: the fence lines, the text inside them and the lines after them. Add nothing else. Use no tool.

BEGIN
```text
For thirty years my father kept bees, and in all that time I never saw him put on gloves. The bees, he claimed, could sense fear. I dismissed this as superstition until I tried it myself and was stung four times on one hand.

Last spring he gave up the hives. He was not tired of them; his eyesight had failed, and he could no longer spot the queen. On top of that, the council had begun spraying the verge beside the orchard, which he did not trust. He sold the boxes, the smoker and the extractor to a teacher from the neighbouring village and shed a few tears as she drove away.

One jar of his final honey still sits on my shelf, unopened.
```

Changed: CLS-09 (rhythm varied), FMT-11 (dash removed), LEX-03 (Additionally), STG-01 (not because... but because).
Facts kept: thirty years, four stings, one hand, last spring, the queen, the council, the orchard, the boxes, the smoker, the extractor, one jar.
END
