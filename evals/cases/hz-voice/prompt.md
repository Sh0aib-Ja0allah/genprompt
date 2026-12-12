---
name: hz-voice
description: genprompt humanize hz-voice on invented text
tags: [humanize-extra, hz-voice]
runs: 1
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Write, Edit]
---

/genprompt:humanize --voice samples/dashy.md

The Riverside farmers market is a vibrant hub of local commerce that brings together the community every Sunday morning. Visitors can explore a diverse array of stalls, ranging from artisanal bread to fresh produce. Notably, a local beekeeper offers honey from his own hives, showcasing the region's rich agricultural heritage. The market opens at 8:00 and closes at 12:30, providing ample time for shoppers to discover new favorites. Overall, it is a must-visit destination for anyone seeking an authentic taste of the valley.
