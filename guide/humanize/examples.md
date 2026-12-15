# Humanize: before and after, one section per family

Read one family's section, when a run fixes that family for the first time in a chat. Every text
here is invented. Each After keeps every fact of its Before and adds none; a test runs each pair
through the scanner's facts check. Each pair: Register, Before, After, Changed (catalog ids),
Facts kept.

## RES

Register: email
Before: Certainly! Here is a polished version of your note: The venue for the March 14 workshop has moved to Room 204, and lunch is now at 12:30. Please bring your badge. I hope this helps! Feel free to ask for more edits.
After: The venue for the March 14 workshop has moved to Room 204, and lunch is now at 12:30. Please bring your badge.
Changed: RES-01 (the wrapper went; the note is untouched)
Facts kept: March 14, Room 204, 12:30

Register: email
Before: Of course! Here's a draft you can send: Hi [Recipient Name], the invoice for the April order is attached, and the balance of $1,240 is due on 30 April. Best regards, [Your Name]
After: Hi [Recipient Name], the invoice for the April order is attached, and the balance of $1,240 is due on 30 April. Best regards, [Your Name]
Changed: RES-01; RES-04 left in place and listed under Verify (two placeholders)
Facts kept: April, $1,240, 30 April, both placeholders

## STG

Register: business
Before: The new billing page isn't just a redesign — it's a rethink of how teams pay. Invoices now load in 1.2 seconds instead of 4, and refunds take two clicks. This matters.
After: The new billing page rethinks how teams pay: invoices load in 1.2 seconds instead of 4, and a refund takes two clicks.
Changed: STG-01 (the invented "just a redesign" went; the claim stays at full strength), STG-09
Facts kept: 1.2 seconds, 4, two

Register: technical
Before: Here's the thing: the importer reads the whole file into memory. The fix? Stream it. Batches of 500 rows keep peak memory under 80 MB on the 2 GB sample.
After: The importer reads the whole file into memory; streaming it in batches of 500 rows keeps peak memory under 80 MB on the 2 GB sample.
Changed: STG-04, STG-06 (the run-up and the answered question became one statement)
Facts kept: 500, under 80 MB, 2 GB

Register: business
Before: The new parking policy is more than a rule change, it's a commitment to our visitors. Each visitor now gets two free hours instead of one, and the barrier opens at 6:30.
After: Each visitor now gets two free hours instead of one, and the barrier opens at 6:30.
Changed: STG-09, STG-01 (the Y, 'a commitment', holds no fact, so it goes with the X; 'instead of one' is a real contrast and stays)
Facts kept: two, one, 6:30

## CLS

Register: business
Before: Support now answers chat within 3 minutes during weekday hours, down from 11 last quarter. Weekend coverage starts in June. That's the real win. Let that sink in.
After: Support now answers chat within 3 minutes during weekday hours, down from 11 last quarter. Weekend coverage starts in June.
Changed: CLS-01, CLS-02 (the text ends on its last fact)
Facts kept: 3 minutes, 11, June

## INF

Register: wiki
Before: Nestled in the hills above the river, the Harlow Mill stands as a testament to the town's rich industrial heritage. Built in 1871, it employed 140 workers at its peak, highlighting its pivotal role in the local economy.
After: The Harlow Mill stands in the hills above the river. Built in 1871, it employed 140 workers at its peak.
Changed: INF-04, INF-01, INF-03 (the facts stay; the significance and the -ing tail went)
Facts kept: Harlow Mill, 1871, 140

## ATT

Register: academic
Before: Experts agree that the new sampling method is more reliable. In our trial, it cut the error rate from 9.1% to 6.4% across 312 samples (Varga and Lind, 2025).
After: In our trial, the new sampling method cut the error rate from 9.1% to 6.4% across 312 samples (Varga and Lind, 2025).
Changed: ATT-01 (no named source for "experts agree", so the claim went; the trial carries it)
Facts kept: 9.1%, 6.4%, 312, (Varga and Lind, 2025)

Register: technical
Before: It's important to note that the cache could potentially hold stale prices for up to 10 minutes after an update.
After: The cache may hold stale prices for up to 10 minutes after an update.
Changed: ATT-08, ATT-09 (one hedge, at the same certainty)
Facts kept: up to 10 minutes

## LEX

Register: business
Before: The dashboard serves as a central hub that showcases key metrics. Additionally, it boasts an export feature. Moreover, it leverages the existing login.
After: The dashboard puts the key metrics in one place, has an export feature and uses the existing login.
Changed: LEX-02, LEX-03, LEX-01 (a weak cluster, fixed by merging the sentences, not by swapping words)
Facts kept: none

## FMT

Register: technical
Before: The **sync job** runs every **15 minutes** and **retries three times** before it **alerts the on-call channel**.
After: The sync job runs every 15 minutes and retries three times before it alerts the on-call channel.
Changed: FMT-01 (decorative bold)
Facts kept: 15 minutes, three

## RDR

Register: pr
Before: You're absolutely right! I looked into this carefully. The issue is that the cache key ignores the locale, so French users sometimes see English prices. I checked Tuesday's logs and found 14 cases. To fix it, I'll add the locale to the key in `price_cache.py`. Any questions, just let me know!
After: I'll add the locale to the cache key in `price_cache.py`. Right now French users sometimes see English prices (14 cases in Tuesday's logs).
Changed: RES-08, RDR-01, RDR-05, RES-01 (the decision leads; no 'Agreed' before it)
Facts kept: French, English, Tuesday, 14, `price_cache.py`

Register: pr
Before: Great catch! Thank you so much. As you said, the export skips refunds because the filter in build_report only checks for paid orders, and your screenshot shows 38 of 41 orders in the June file. I really appreciate the detailed report. I've gone ahead and widened the filter to include refunds and added a test with one refund, and I'll deploy it on Thursday.
After: I widened the filter in build_report to include refunds and added a test with one refund; I'll deploy it on Thursday. The filter only checked for paid orders, so the export skipped refunds, which is why your screenshot shows 38 of 41 orders in the June file. Thanks for the report.
Changed: RES-08, RDR-01 (the decision and its next step lead; the reviewer's finding stays, once, after it; the thanks is one short line at the end)
Facts kept: build_report, 38, 41, June, one, Thursday

## CMT

Register: email
Before: Hi Dana, I hope this email finds you well. I am writing to let you know that the contract renewal is due on 1 July. Please do not hesitate to reach out should you have any questions. Thank you for your time and consideration. Best, Sam
After: Hi Dana, the contract renewal is due on 1 July. Send me any questions you have. Best, Sam
Changed: CMT-01 (the stock lines went; the greeting and sign-off stay)
Facts kept: Dana, 1 July, Sam

## FIC

Register: fiction
Before: Elara stepped into the clearing, her heart hammering against her ribs. Moonlight shimmered on the water, a testament to the night's quiet beauty. She was afraid. Twelve lanterns hung from the oak.
After: Elara stepped into the clearing, her pulse loud in her ears. Moonlight lay flat on the water. Twelve lanterns hung from the oak.
Changed: FIC-02, INF-01, FIC-03 (stock imagery and a named feeling went); the stock name Elara stays and is flagged
Facts kept: Elara, twelve

## Leave unchanged

Register: chat
Before: We moved the standup to 9:30 because half the team is in Lisbon now. Not ideal for the night owls — sorry, Priya — but it beats the 7 a.m. slot we tried in March.
After: (unchanged)
Changed: none (a dash, a fragment and an aside are this writer's voice; no strong tell, no cluster)
Facts kept: 9:30, Lisbon, Priya, 7 a.m., March

Register: academic
Before: Samples were stored at 4 °C for 48 hours. Additionally, two controls were run in parallel, and the results were consistent with the earlier study (Brandt, 2019).
After: (unchanged)
Changed: none (passive voice, one transition word and a formal register are not tells)
Facts kept: 4 °C, 48 hours, two, (Brandt, 2019)

## Voice

Register: casual
Before: the new trail map is up — and honestly it's more than a map. It's a whole new way to plan a day out. Loops are colour-coded by length, and the 6 km one is pushchair-friendly. This matters.
After: the new trail map is up — it's a new way to plan a day out. Loops are colour-coded by length, and the 6 km one is pushchair-friendly.
Changed: STG-09, STG-01 (the claim stays, plainly); the voice sample starts lowercase and uses dashes, so both stay (the sample wins over FMT-11)
Facts kept: 6 km
