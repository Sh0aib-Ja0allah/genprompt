# Humanize: the manual path (scanner off)

Read this only when Step 0 says the scanner is off (no working Python, or the call was refused).
The output's status line says `scanner manual`. Write no scratch files.

## Marking tells by hand

1. Number the lines. For each list below, note every hit as `<id> L<line> "<quote>"`. Skip text
   inside quotation marks, backticks, code blocks and link targets: a quoted phrase is not a hit.
2. Strong hits act alone. Medium hits act alone in technical, academic, business, email and wiki
   text; in casual, chat, fiction and pr text, only beside a hit from another family.
3. Weak hits count only in a cluster: 3 or more weak hits within about 150 words, from at least 2
   ids, or 4 of one id; or more than 8 weak hits per 1,000 words in a text of 200 words or more.
4. Apply each hit's guard (the core's lists and `guide/humanize/catalog.md`). Nothing left: `No
   change`, with the counts.

## Lists

Strong (RES, residue): Certainly!, Of course!, Absolutely!, Great question, I hope this helps, Would
you like me to, Let me know if you'd like, Feel free to ask, Is there anything else, Here is the
revised, Here's a polished version, as an AI language model, as a large language model, as of my
last knowledge update, my training cutoff, according to the provided text, based on the text
above, You're absolutely right, You said:, ChatGPT said:. Tool markup: oaicite, oai_citation,
turn0search0, `[cite: 1]`, `[span_1](start_span)`, `【1†L1-L5】`, `[web:1]`, grok-card,
attributableIndex, utm_source=chatgpt.com. Placeholders (flag, never fill): [Your Name], [Insert
…], XX%, INSERT_SOURCE_URL, 2025-XX-XX, example.com/source1.

Strong (CLS-02): Let that sink in, Read that again, Full stop., Make no mistake. Strong (FMT-09):
Unicode bold or italic letters.

Medium frames (STG): it isn't just X, it's Y; not only X but also Y; Y rather than simply X; This
doesn't mean X. It means Y.; Not a X. Not a Y. A Z.; no X, no Y, just Z; The question isn't X. It's
Y.; less X, more Y; Here's the thing; Here's what you need to know; Let's dive in; Let's break it
down; Without further ado; The best part?; Here's the kicker; Plot twist:; I'm not saying; To be
clear,; Don't get me wrong; what nobody tells you; most people miss; This changes everything;
Imagine a world where; this matters; why X matters; is more than a; what comes next; Looking
ahead,; adds another layer; just as important; matters most.

Medium frames (CLS, INF, ATT, RDR): That's the real win.; In summary,; In conclusion,; To sum up,;
the future looks bright; only time will tell; is poised to; Despite these challenges; continues to
thrive; stands as a testament; serves as a reminder; plays a pivotal role; marking a pivotal
moment; reflects broader trends; indelible mark; enduring legacy; setting the stage for; evolving
landscape; has sparked debate about; At its core; The real question is; experts argue; studies
show; research suggests; industry reports; it is widely regarded; featured in other prominent
outlets; maintains an active social media presence; does not establish; should be treated as X
rather than Y; based on available information; not widely documented; maintains a low profile;
It's important to note; It's worth noting; may vary; could potentially; may possibly; In this
article, we will explore; This section discusses; I have carefully reviewed; while preserving the
original meaning; improved clarity and flow.

Medium (INF-03, -ing tails after a fact): , highlighting; , underscoring; , emphasizing; ,
showcasing; , reflecting; , symbolizing; , ensuring; , fostering; , contributing to; , paving the
way.

Medium (INF-04, puffery): nestled, in the heart of, breathtaking, vibrant, rich heritage, renowned,
must-visit, diverse array, commitment to, seamless.

Weak (LEX, words; count only in a cluster): delve, underscore (verb), pivotal, tapestry (abstract),
showcase, foster, intricate, crucial, landscape (abstract), testament, meticulous, robust,
interplay, garner, bolster, enhance, leverage, multifaceted, realm, navigate (abstract), seamless,
holistic, synergy, paramount, invaluable, transformative, unwavering, dynamic, nuanced,
comprehensive, streamline, elevate, empower, resonate, align with, key (adjective), valuable,
noteworthy, groundbreaking, profound, dependable, steady, thoughtful, meaningful, genuinely,
remarkably. Openers: Additionally, Moreover, Furthermore, Notably, Importantly, Consequently, In
addition. Copulas: serves as, stands as, functions as, boasts, features (for has), holds the
distinction of.

Weak (rhythm): three items in a row again and again; the same first word three sentences running;
every sentence 8-20 words with only commas and periods; one thing called by a new synonym each
time.

Not tells on their own: perfect grammar, formal prose, one transition word, an em dash, curly
quotes, Oxford commas, Markdown, passive voice, in order to, the fact that, very, perhaps, a
supported "the first" or "the only", a letter's greeting and sign-off.

## The facts check by hand

1. Before rewriting, list every fact in the original, one per line: numbers (words too), dates,
   weekdays and months, amounts, percentages, units, names, quotations, links, citations, code
   spans and paths.
2. After rewriting, tick each one in the rewrite. A fact may move or change form (`three` for `3`)
   but not value, unit, qualifier ("about", "more than") or the thing it belongs to.
3. Read the rewrite for anything not on the list: a new number, name, date, source or quotation is
   an added fact. Remove it.
4. In file mode, also check that every code block, inline code span, link target and front matter
   line is the same, character for character.
5. Report `Facts: <n> listed and matched by hand (manual check, no scanner)`.

## File mode without the scanner

Show the change as old and new lines for each changed paragraph, then `Apply to <path>? (yes/no)`.
After the user's yes, Edit the file, then say `applied, not verified (no scanner)`.
