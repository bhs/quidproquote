# How to label the sample

This folder holds what a person needs to label pairs without seeing which method found them.

1. Open `labeller.html` in a browser (double-click it; no server and no network are needed).
2. Enter your name or initials, tick the box only if it is true, and label each pair: the overlap, which side the
   passage takes, and (optionally) who seems to be speaking. The page times each pair from when it appears to when
   you press *Save and next*; it pauses while the tab is hidden or when you press *Pause*.
3. Press *Export my labels (JSON)* and save the file as `../data/person_labels/<your-name>.json`.
4. Run `python run.py` from the folder above (or the results command); `../people-results.md` and `../matches.md` fill in.

**Do not open `KEY-open-after-labelling.json`, `../results.md`, `../people-results.md`, `../matches.md`, `../pairs-review.md` or
anyone else's label file before you have exported your labels.** The key says which method proposed each pair; the
others show scores and judges' readings. `sheet.json` holds the same pairs as the page, for anyone who labels another
way (the export format is in `../people.py`).

Label ids are hashes of the pair (`people.opaque_id`), so they stay the same when the sample is rebuilt; a rebuilt sample
may add or drop pairs, and a label for a pair no longer in the sample is ignored (and counted).

The levels, as the page words them:
- **real**: the passage speaks to the same specific measure, program, proposal or stated position as the priority.
- **loose**: the same broad subject only.
- **none**: something else, even if words or numbers are shared.
