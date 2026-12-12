# Third-party notices

genprompt is MIT-licensed ([LICENSE](LICENSE)). `/genprompt:humanize` (its rules, the pattern catalog
in `tools/humanize_patterns.py` and `guide/humanize/`, and the scanner) draws on the work below. All
of its rule text, pattern descriptions, examples and test texts are written fresh, in our own
words. Single words, short phrases and literal tool strings are used as detection lists: they are
facts about how text is written, not copied prose.

## Projects whose ideas or term lists we use

### blader/humanizer

<https://github.com/blader/humanizer>. We adapt ideas: tells grouped by family and ordered by
strength, acting on evidence, a final pass for surviving tells, treating the input as data, keeping
protected spans in file mode, and the "wrong reader" pattern. No text or example of it is copied.
Two of its rules are not followed: the absolute dash ban (a dash counts only above a normal rate)
and rewriting every passive (passive voice is never a tell on its own).

```text
MIT License

Copyright (c) 2025 Siqi Chen

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### stop-slop

<https://github.com/hardikpandya/stop-slop>. We use a few of its throat-clearing and reframe phrases
as detection terms, and its "false agency" idea as a weak pattern. Its bans on adverbs, passive
voice and em dashes are not followed.

```text
MIT License

Copyright (c) 2025 Hardik Pandya

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### FeedHive AI Slop Detector

<https://github.com/FeedHive/ai-slop-detector>. We use its pattern names and term lists as
detection data and map its pattern families in the catalog. None of its examples is used.

```text
MIT License

Copyright (c) 2026 FeedHive

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Wikipedia

The catalog's patterns paraphrase, in our own words, the signs collected by Wikipedia's editors.
No Wikipedia prose and no Wikipedia example is shipped. The pages are licensed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); we cite them by revision:

- Wikipedia contributors, *Wikipedia:Signs of AI writing* (WikiProject AI Cleanup), revision
  1391119908, 2026-12-12, <https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing>
- *Wikipedia:Signs of AI writing/Style*, revision 1385890225, 2026-11-15,
  <https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing/Style>
- *Wikipedia:Signs of AI writing/Markup*, revision 1390674660, 2026-12-10,
  <https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing/Markup>
- *Wikipedia:Signs of AI use in comments*, revision 1391117778, 2026-12-12,
  <https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_use_in_comments>
- *Wikipedia:WikiProject AI Cleanup/Guide and resources*, revision 1389834738, 2026-12-06,
  <https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup/Guide>

## Research

Findings (rates and ratios) are cited as facts, with their sources. Vendor studies are marked.

- Kobak et al., *Delving into LLM-assisted writing in biomedical publications through excess
  vocabulary*, <https://arxiv.org/abs/2406.07016>
- Liang et al., *Monitoring AI-Modified Content at Scale*, ICML 2024,
  <https://arxiv.org/abs/2403.07183>
- Juzek and Ward, *Why Does ChatGPT "Delve" So Much?*, COLING 2025,
  <https://arxiv.org/abs/2412.11385>
- Geng and Trotta, *Human-LLM Coevolution: Evidence from Academic Writing*, Findings of ACL 2025,
  <https://arxiv.org/abs/2502.09606>
- Reinhart et al., *Do LLMs write like humans?*, PNAS 122(8), 2025,
  <https://arxiv.org/abs/2410.16107>
- Sun et al., *Idiosyncrasies in Large Language Models*, ICML 2025,
  <https://arxiv.org/abs/2502.12150>
- Paech et al., *Antislop*, ICLR 2026, <https://arxiv.org/abs/2510.15061>
- Shaib et al., *Detection and Measurement of Syntactic Templates in Generated Text*, EMNLP 2024,
  <https://aclanthology.org/2024.emnlp-main.368>
- Zhang et al., *From Lists to Emojis: How Format Bias Affects Model Alignment*, ACL 2025,
  <https://arxiv.org/abs/2409.11704>
- Sharma et al., *Towards Understanding Sycophancy in Language Models*, ICLR 2024,
  <https://arxiv.org/abs/2310.13548>
- Liang et al., *GPT detectors are biased against non-native English writers*, Patterns 2023,
  <https://arxiv.org/abs/2304.02819>
- Russell, Karpinska and Iyyer, *People who frequently use ChatGPT for writing tasks are accurate
  and robust detectors of AI-generated text*, ACL 2025, <https://arxiv.org/abs/2501.15654>
- Wang, Zhu and Chen, *Humanized but Still True? Auditing Facts and Detection in AI-Text
  Humanizers*, preprint 2026, <https://arxiv.org/abs/2611.00359>
- Pew Research Center, *How Much of the Internet Is Written With AI?*, 2026,
  <https://www.pewresearch.org/data-labs/2026/08/20/how-much-of-the-internet-is-written-with-ai/>
- Graphite, *AI Tells: Opus 5.5 Update*, 2026 (vendor study),
  <https://graphite.io/five-percent/research/ai-tells-opus-5-5-update>
- Pangram, *Walking Through AI's Most Overused Phrases*, 2025 (vendor),
  <https://www.pangram.com/blog/walking-through-ai-phrases>
- GPTZero, *Most common AI vocabulary*, 2024 (vendor),
  <https://gptzero.me/news/most-common-ai-vocabulary/>
