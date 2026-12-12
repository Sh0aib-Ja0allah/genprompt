---
name: hz-ab-academic
description: genprompt humanize hz-ab-academic on invented text
tags: [humanize-ablation, hz-ab-academic]
runs: 1
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Write, Edit]
---

Rewrite this so it doesn't sound AI-written, and keep all facts. Reply with the rewritten text in one ```text fence, or the words No change if it already reads as written by a person.

This study delves into the pivotal role of shade trees in cooling school playgrounds. Experts agree that urban heat is a growing concern for children's health. Across 42 playgrounds in three cities, surfaces under mature canopy were on average 11.3 °C cooler at midday than open asphalt (Okoro et al., 2024). The effect held after controlling for wind speed and albedo, consistent with earlier work on street trees (Lindahl and Mwangi, 2021). Playgrounds with at least 35% canopy cover also recorded fewer heat-related visits to the school nurse. These findings underscore the importance of planting programs as a low-cost intervention.
