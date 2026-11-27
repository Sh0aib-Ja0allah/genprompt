# Backlog

Units for a small team. Each lane owns its paths, and no file is in two lanes.
package.json, README.md and docs/ belong to no lane.

| ID | Unit | Lane | Paths |
|---|---|---|---|
| T-01 | toCsvRows(invoice): one CSV row per line item (label, qty, unitCents, lineCents) | csv | src/csv.js, test/csv.test.js |
| T-02 | The --csv flag: src/cli.js prints the rows of T-01 | csv | src/cli.js |
| T-03 | formatCents groups thousands (1,234.50 EUR) | format | src/format.js, test/format.test.js |
| T-04 | formatCents refuses an amount that is not an integer | format | src/format.js, test/format.test.js |
