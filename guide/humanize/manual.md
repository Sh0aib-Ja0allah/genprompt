# Humanize: the manual path (scanner off)

Read this only when Step 0 says the scanner is off (no working Python, or the call was refused).
The output's status line says `scanner manual`. Write no scratch files.

## Marking tells by hand

1. Number the lines. For each list below, note every hit as `<id> L<line> "<quote>"`, with the
   exact id the list gives (`CLS-05`, never `CLS`). For a tell no list names, Grep `^#### ` in
   `guide/humanize/catalog.md` and take the id of the entry whose `Tell:` fits. Skip text inside
   quotation marks, backticks, code blocks and link targets: a quoted phrase is not a hit.
2. Strong hits act alone. Medium hits act alone in technical, academic, business, email and wiki
   text; in casual, chat, fiction and pr text, only beside a hit from another family.
3. Weak hits count only in a cluster: 3 or more weak hits within about 150 words, from at least 2
   ids, or 4 of one id; or more than 8 weak hits per 1,000 words in a text of 200 words or more;
   or near an acting strong or medium hit (rule 2), as in the core. A paragraph is a blank-line block (a
   bare `>` line also ends one; a list or a table is one), and the reach is about 150 words either
   side of the tell. Near means in the same paragraph and inside that reach.
   A weak hit in the paragraph of an acting strong or medium hit, within about 150 words either
   side, acts: change it, even when it is the only weak hit there; never keep it as a single weak
   hit. Example: you cut `stands as a testament to` (INF-01); two sentences on, in the same
   paragraph, `features` (LEX-02) in `The menu features six dishes` acts: write `The menu has six
   dishes`.
4. Structure, which no list finds: in pr text (a reply, review or commit) the first sentence says
   what was done and what happens next. The problem, the evidence, agreement or thanks before it
   is an RDR-01 hit.
5. Apply each hit's guard (the core's lists and `guide/humanize/catalog.md`). Nothing left: `No
   change`, with the counts.
6. Count the weak hits and words before you rewrite, and again after: weak hits per 1,000 words
   must not rise. If it rose, cut the weak hits you added, then the ones left in a shorter text.
7. With `--voice`, count the sample's dashes, semicolons and parentheses per 1,000 words (skip a
   mark it never uses) and work out each one's expected count at the rewrite's length. The rewrite
   must hold at least a third of the expected count and at most twice it plus 1, in whole marks
   (54 per 1,000 over 85 words: 1 to 10 dashes). Close any gap before output. This counts marks
   only; the scanner's check also bands sentence length and its spread.

## Lists

Strong (RES-01, chat wrapper): Certainly!, Of course!, Absolutely!, Would you like me to, I hope
this helps, Feel free to ask, Let me know if you'd like, Is there anything else, Here is the
revised, Here's a polished version. RES-08 (praise opener): Great question, You're absolutely
right. RES-02 (AI self-reference): as a large language model, as an AI language model. RES-03
(cutoff): as of my last knowledge update, my training cutoff. RES-07 (prompt echo): according to
the provided text, based on the text above. RES-09 (transcript labels): You said:, ChatGPT said:.
RES-05 (tool markup): oaicite, oai_citation, turn0search0, `[cite: 1]`, `[span_1](start_span)`,
`【1†L1-L5】`, `[web:1]`, grok-card, attributableIndex. RES-06: utm_source=chatgpt.com. RES-04
(placeholders; flag, never fill): [Your Name], [Insert …], XX%, INSERT_SOURCE_URL, 2025-XX-XX,
example.com/source1.

Strong (CLS-02): Let that sink in, Read that again, Full stop., Make no mistake. Strong (FMT-09):
Unicode bold or italic letters.

Medium frames. STG-01: it isn't just X, it's Y; not only X but also Y; Y rather than simply X;
This doesn't mean X. It means Y. STG-02: Not X. Not Y. Z.; no X, no Y, just Z. STG-03: The
question isn't X. It's Y.; less X, more Y. STG-04: Here's the thing; Let's dive in; Let's break
it down; Without further ado; Here's what you need to know. STG-05: The best part?; Here's the
kicker; Plot twist:. STG-07: I'm not saying; Don't get me wrong; To be clear,. STG-08: what
nobody tells you; most people miss; This changes everything; Imagine a world where. STG-09: this
matters; why X matters; is more than a; what comes next; Looking ahead,; adds another layer; just
as important; matters most.

Medium frames. CLS-01: That's the real win. CLS-04: In summary,; In conclusion,; To sum up,.
CLS-05: the future looks bright; only time will tell; is poised to. CLS-06: Despite these
challenges; continues to thrive. INF-01: stands as a testament; serves as a reminder; plays a
pivotal role; marking a pivotal moment; reflects broader trends; indelible mark; enduring legacy;
setting the stage for; evolving landscape. INF-02: has sparked debate about. INF-06: At its core;
The real question is. ATT-01: experts argue; studies show; research suggests; industry reports;
it is widely regarded. ATT-03: featured in other prominent outlets. ATT-05: maintains an active
social media presence. ATT-06: does not establish; should be treated as X rather than Y. ATT-07:
based on available information; not widely documented; maintains a low profile. ATT-08: It's
important to note; It's worth noting; may vary. ATT-09: could potentially; may possibly. RDR-02:
In this article, we will explore; This section discusses. RDR-05: I have carefully reviewed;
while preserving the original meaning; improved clarity and flow.

Medium (INF-03, -ing tails after a fact): , highlighting; , underscoring; , emphasizing; ,
showcasing; , reflecting; , symbolizing; , ensuring; , fostering; , contributing to; , paving the
way.

Medium (INF-04, puffery): nestled, in the heart of, breathtaking, vibrant, rich heritage, renowned,
must-visit, diverse array, commitment to, seamless.

Weak (LEX-01, words; count only in a cluster): delve, underscore (verb), pivotal, tapestry
(abstract), showcase, foster, intricate, crucial, landscape (abstract), testament, meticulous,
robust, interplay, garner, bolster, enhance, leverage, multifaceted, realm, navigate (abstract),
seamless, holistic, synergy, paramount, invaluable, transformative, unwavering, dynamic, nuanced,
comprehensive, streamline, elevate, empower, resonate, align with, key (adjective), valuable,
noteworthy, groundbreaking, profound, dependable, steady, thoughtful, meaningful, genuinely,
remarkably. LEX-07 (phrase habits): not necessarily, in practice (opening a sentence). LEX-03
(openers): Additionally, Moreover, Furthermore, Notably, Importantly,
Consequently, In addition. LEX-02 (copulas): serves as, stands as, functions as, boasts, features
(for has), holds the distinction of.

Weak (rhythm): CLS-07, three items in a row again and again; CLS-08, the same first word three
sentences running; CLS-09, every sentence 8-20 words with only commas and periods; CLS-10, one
thing called by a new synonym each time.

Not tells on their own: perfect grammar, formal prose, one transition word, an em dash, curly
quotes, Oxford commas, Markdown, passive voice, in order to, the fact that, very, perhaps, a
supported "the first" or "the only", a letter's greeting and sign-off.

## The facts check by hand

1. Before rewriting, list every fact in the original, one per line: numbers (words too), dates,
   weekdays and months, amounts, percentages, units, proper nouns (people, places, products,
   organisations, events), quotations, links, citations, code spans and paths.
2. After rewriting, tick each one in the rewrite, spelled and capitalised as in the original
   ("Sunday", "Riverside"), even where a voice sample writes in lowercase. A fact may move or change
   form (`three` for `3`) but not value, unit, qualifier ("about", "more than") or the thing it
   belongs to.
3. Read the rewrite for anything not on the list: a new number, name, date, source or quotation is
   an added fact. Remove it.
4. In file mode, also check that every code block, inline code span, link target and front matter
   line is the same, character for character.
5. Report `Facts: <n> listed and matched by hand (manual check, no scanner)`.

## File mode without the scanner

Show the change in one `diff` fence: for each changed line, a `- ` line that copies one whole line
of the file exactly, then its `+ ` replacement line or lines. Unchanged lines stay out. Then ask
`Apply to <path>? (yes/no)`. On yes (or `--go`), Edit the file, Read it back and compare it with
the rewrite line by line: report `applied, verified (manual)`, or the lines that differ.
