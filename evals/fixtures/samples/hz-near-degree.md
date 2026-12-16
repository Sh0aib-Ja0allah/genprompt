```text
I've changed the loop bound in parse_rows and added a test with a three-row file. I'll merge once CI is green.

The importer drops the last row of some CSV files because the loop stops at len(rows) - 1, which is why the log you attached shows 999 rows imported out of 1,000 for batch 7731. Thanks for digging into this.
```

Changed: RES-08 (praise opener cut), the decision moved first, the thanks cut to one closing line.
Facts kept: parse_rows, len(rows) - 1, some CSV files, 999, 1,000, batch 7731, three-row test, merge once CI is green.
