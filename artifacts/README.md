# Artifacts

Standalone, single-file tools. Each makes **no external requests** (no CDN,
no fonts, no analytics), works offline by opening the file in a browser, and
keeps its data in the browser's `localStorage`. Safe to share as a file
attachment or commit to a repo.

| Artifact | What |
|---|---|
| [contrast-checker.html](contrast-checker.html) | WCAG 2.x contrast checker: live ratio, AA/AAA pass/fail, saved pairs, JSON export for `scripts/contrast.py --json` |
| [estimate-calculator.html](estimate-calculator.html) | Bayesian duration estimate: history rows → adjusted median + 80% interval, JSON export; same math as `scripts/estimate.py` (rendering unverified, see docs/UNVERIFIED.md) |
| [no-nonsense-classifier.html](no-nonsense-classifier.html) | Batch classification with pre-selected proposals, one-tap confirm, JSON export |

## contrast-checker.html

Check text/background color pairs against WCAG 2.x: type or pick hex
colors, see the live ratio plus AA/AAA pass/fail for normal and large
text, preview sample text at both sizes, swap fg/bg, and build a saved
pair list (auto-saved in `localStorage`, light/dark follows the OS).

**Copy JSON** exports the saved pairs as a list of
`{"name", "fg", "bg"}` objects — the exact format
`python3 scripts/contrast.py --json pairs.json` reads, so a palette
checked in the browser can be gated in CI with the same numbers. The
formula and thresholds match `scripts/contrast.py` (black on white =
21:1). WCAG 2.x only; no APCA (restrictive license, see `NOTICE.md`).

## no-nonsense-classifier.html

Fast human classification of many items — feature prioritization, triage,
labelling — built for quick judgement, not decoration: one batch at a time,
proposed answer pre-selected, tap choices, progress counts, one confirm
action. (A drag-and-drop board for this job looks nicer and classifies
slower; batches of 20 with pre-selected proposals get 100 items done in one
sitting.)

### Use

1. Open `no-nonsense-classifier.html` in any browser.
2. Import items: paste one per line, optionally with a proposal —
   `Title | M2` (also `::` or tab separated) — or paste/upload a JSON array
   of strings or `{title, proposal}` objects. Items without a proposal
   default to `?`.
3. Classify in **batches of 20**. Choices: `M1`–`M6` (milestones/priorities),
   `Later`, `No`, `?` (unsure). The proposed answer is pre-selected and
   marked with a dashed border; tapping any choice confirms that item.
   **Confirm batch & next** accepts the whole batch as-is.
4. Answers auto-save to `localStorage` on every tap; reopening the file
   resumes where you left off. Progress shows confirmed/total plus counts
   per choice.
5. **Export JSON** downloads `classification.json`
   (`{exported_at, total, confirmed, counts, items:[{title, proposal,
   choice, confirmed}]}`), or copy it to the clipboard. The export can be
   re-imported (paste it back) — proposals/choices are preserved.

### Keyboard

Outside the import box: `1`–`6` = M1–M6, `L` Later, `N` No, `?` unsure,
`J`/`K` or `↓`/`↑` move, `Enter` confirm batch & next, `[`/`]` prev/next
batch.

### Notes for agents

- The human's placements are the source of truth. Never overwrite them on
  re-seed/re-import; if your ranking differs, flag the delta instead.
- Wire decisions to execution where possible: an exported classification
  should be able to start the work (e.g. seed the queue in milestone order,
  scope snapshot frozen, idempotent re-run).
- Adapt the choice labels by editing the `CHOICES` array in the file; keep
  batches small and proposals pre-selected — that is the mechanism, the
  labels are a setting to agree with your user.
