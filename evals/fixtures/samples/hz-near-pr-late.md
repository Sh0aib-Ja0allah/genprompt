```text
The importer drops the last row of every CSV file because the loop in parse_rows stops at len(rows) - 1, and the log you attached shows 999 rows imported out of 1,000 for batch 7731. I've changed the loop bound and added a test with a three-row file, and I'll merge once CI is green.
```

Changed: RES-08 (praise opener cut), the thanks cut.
Facts kept: parse_rows, len(rows) - 1, every CSV file, 999, 1,000, batch 7731, three-row test, merge once CI is green.
