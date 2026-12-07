# Open questions: person-labelled matching check

## Looked for and not found

- **Any label by a person.** Looked at: `data/person_labels/` (empty), the earlier hops' directories (`../matching-trial-run/data/labels.json` is the trial author's reader labels, reconciled with a model's; `../matching-methods-comparison/data/` has none), and Project Memory (the maintainer wrote that no reporter has used the site and none is available to ask). So the share of each method's proposals a person judges real, the real overlaps each misses, and the pairs that satisfy point 2 of "matches stand out" do not exist yet.
- **A person's reading of which side a quote takes.** None exists; the labelling page asks for it.
- **A person's time to judge a pair.** None exists. The earlier trial's review times are assumptions, not timings; this hop's only timings are the AI judge's (about 2.0 s a pair).
- **Where two people differ.** No two labelers exist. The only disagreement measured is between the earlier trial's reader and a model on 95 shared pairs (4 differ, each between neighbouring classes), an upper bound because the reader's file was reconciled with the model's.
- **Embedding-method figures, if `results.md` lists the embedding stage as NOT RUN.** Looked at: `results.md` section "NOT RUN or errors". The embedding library could not be loaded where the committed files were last generated; the run that has it fills the embedding and shortlist rows and may add instances to `matches.md`.
- **A chance count for the AI-reading methods.** Not measured: judging random-word pairs for all 407,645 pairs would cost about $100 per draw. A cheaper measure (judging a sample of random-word pairs) was not run.

## What I would want answered, and by whom

- **Who labels the sample, and how many pairs they will do.** The maintainer, or someone the maintainer names (a reporter, a civic-group member, a resident). The 90 pairs take roughly an hour or more at one minute a pair (my estimate, not a timing); two labelers are needed for any disagreement figure and an independent person for point 2. The labels need no account: open `labelling/labeller.html`, export, add the file to `data/person_labels/`.
- **Does a clerk's reading of a measure's title, or a department head's or applicant's statement, count as "what an official said"?** The maintainer. It decides whether the sample's clerk and staff passages are non-matches (the earlier trial's rubric) or matches; the labelling page records the speaker a person reads so either view can be computed.
- **How many minutes a night is the site's operator willing to spend on review?** The maintainer. Against the median time per pair once measured, it fixes how many candidates a night the first version may offer.

## Claims I could not verify

- That the AI judge's stance and speaker readings agree with a person's: no person has read them; every "same side" in `matches.md` is the model's reading (unverified).
- That the anchor method's setting of two shared named things really gives under one chance pair per run: this run's 20-draw mean is 0.8 and the earlier trial's single run gave 1.0 pooled for the same setting, so it sits on the threshold (unverified).
- That `BAAI/bge-small-en-v1.5` suits lower-cased capital-letter captions (recalled; its tokenizer is uncased).
- That the API version header `2026-10-21` and `fastembed==0.9.1` are current: carried from `../matching-methods-comparison/findings.md`, not re-read in this run (unverified).
- That a speaker is an elected official: no caption names a speaker, and the speaker proposals in `pairs-review.md` come from a spoken cue (see `../quote-attribution-check/findings.md`).
- That DataSF's contributor-name matching returns each donor's whole giving: the query is by words in the contributor's name, with no donor identifier (unverified).
