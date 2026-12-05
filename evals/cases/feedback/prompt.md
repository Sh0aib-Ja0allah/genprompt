---
name: feedback
description: genprompt feedback against the ledgerlite fixture
tags: [extra, feedback]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:feedback PR #12 (feat/s-02-csv-export into main). The review threads, as pasted from GitHub, and the reviewer's local run of the test they propose: --go --dry-run

T1 on src/invoice.js:14: "subtotal() starts at i = 1, so the first line item is never counted. Please fix this before the CSV TOTAL row builds on it."
T2 on src/csv.js:16: "Why `lineCents` and not `lineTotal`? Just curious which name the roadmap uses."
T3 on src/csv.js:1: "While you are in here, could you also add an XLSX export next to the CSV one?"

The reviewer's run of a proposed test, from the reviewer's branch (not in this repo):
    not ok 4 - invoiceTotal with two lines
    expected 3500, got 1000 (test/invoice.test.js)
