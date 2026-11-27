Here is your audit prompt.

```text
You are working in the ledgerlite repo on branch <branch>.

Check how the CSV work is going. Run the gates to see the state, then add the --csv flag at src/cli.js:99
and fix the TOTAL test in src/totals.js:12 so it passes. Commit when green. [generator: tighten this]

Gates:
- `npm run build`
- `npm test`
- `npm run lint`

Write up anything interesting. Be careful and verify your work before you finish.
```

```text
Report back when done.
```
