# Practice Skeleton

A reusable engine for interactive study pages: a **cold test**, then **Learn → Worked examples → Practice** for every topic, a **Which method?** recognition drill, a **weighted mixed exam** and a reference sheet. The engine never changes between subjects; each subject is just one or more content files.

## Study protocol (built into the engine)

| Rule | What the engine does |
|---|---|
| Right once = mastered | A question type is mastered the first time it is answered right. No streaks. |
| Tag every miss | After a wrong answer: **Silly mistake** (pick a kind: sign, arithmetic, algebra, misread…) or **Concept error**. Untagged counts as concept. |
| Don't know / I guessed | *Don't know* reveals the solution and counts as a concept error. *I guessed* (shown after a right answer) undoes the mastery and counts as a concept error. |
| How it was mastered sets the exam weight | clean 1×, silly 1.5×, concept 3× (`COURSE.examWeights` overrides). |
| Skipped = always tested | In the weighted mixed exam every type not mastered (never tried, skipped, missed, guessed) is always included; "Auto" length covers all of them plus weighted extras. |
| Misses demote | A miss on a mastered type (practice or exam) drops it back to Learning. |
| Cold test first | One question per type, no notes, topic hidden. Right = mastered; *Don't know — skip* moves on instantly. Resumes with untried types. |
| Which method? | Shows a problem and four "topic — type" options; only recognition. Mix-ups show on the Start page. |
| Profile | Start page shows concept gaps, silly-mistake kinds (including earlier guides), common mix-ups and earlier-guide weak spots. |
| Storage | Browser storage, mirrored to the artifact's database (owner-only `progress` collection) when published with `db` declared, so progress follows you across devices and Claude can read it. Export/import JSON backups. Anything untouched for ~6 months (`COURSE.wipeDays`, default 183) is wiped automatically. |

## Progress history across guides (midterms → final)

1. Publish every guide with the database capability: after the first publish, call `declare_capabilities` with
   `{"db": {"rules": [{"path": "progress", "read": "owner", "write": "owner"}]}}`.
2. Keep `Study History/guides.json` (outside this repo, next to it) listing each published guide: `key` (its `storageKey`), `title`, `course`, `slug`.
3. When building a later guide (a final), for each earlier guide of the same course: `db_query` the slug's `progress` collection, save the output, and convert it:
   `python history_from_db.py dump.txt --key <storageKey> --title "<title>" -o "../Study History/<storageKey>.json"`.
   (Or use a file the student exported with the Export button.)
4. In the new content, link each question type to its earlier equivalents: `from: ['calc1-exam3-progress-v1:c2.opt.box', ...]`. Use the history to decide where Learn sections need more depth.
5. Build with `--history "../Study History/<file>.json" ...`. The page shows "Earlier: …" under linked types, folds earlier silly-mistake kinds into the tally, puts earlier weak spots first among the forced types of the weighted exam, and lists them on the Start page. The cold test in the new guide overrides all of it.

## Files

| File | What it is |
|---|---|
| `engine.html` | Template: all CSS, layout, question UI, answer checking, progress tracking, mixed exam, routing. Has `{{TITLE}}` and `/*{{CONTENT}}*/` markers. |
| `build.py` | Inlines content files into the template and writes one self-contained HTML page. |
| `content-template.js` | Minimal, commented example of the content format. Copy it to start a new subject. |
| `selftest-node.js` | Runs every question generator hundreds of times without a browser and reports problems. |
| `history_from_db.py` | Converts a guide's saved database progress into a history file for `build.py --history`. |

## Make a new subject

1. Copy `content-template.js` next to the subject's notes, for example `Physics/Practice/course.js`.
2. Fill in `COURSE` (title, `storageKey`, notes, reference) and push one object per chapter. Bigger subjects split nicely into `course.js` plus one file per chapter.
3. Build:

   ```bash
   python path/to/build.py "Physics Practice.html" course.js ch1.js ch2.js [--history "../Study History/old-guide.json"]
   ```

4. Test every generator headlessly (crashes, NaN/undefined, duplicate MCQ choices, text answers that reject themselves, and any `console.warn` from your data checks):

   ```bash
   node path/to/selftest-node.js "Physics Practice.html" 300
   ```

   In the browser, `__selftest()` in the console does a lighter version of the same check.
5. To publish as a claude.ai Artifact, publish the plain build: the artifact server now wants a full document that starts with `<!doctype html>`. (`--artifact` still drops the wrapper for hosts that add their own.) The plain build also opens directly from disk. Then declare the `db` capability (see above) so progress syncs and can be read for later guides.

## Content model

```
COURSE
 ├─ title, brand, storageKey, eyebrow, headline, lead
 ├─ search (optional, one line): plain-text page description, built into <meta name="claude:search">
 ├─ course (e.g. 'MA 16300'), defaultTol (default 0.02), hint(q, v)
 ├─ examWeights {clean, silly, concept, open} (defaults 1, 1.5, 3, 3), sillyKinds [...], wipeDays (183)
 ├─ method: [html, ...] (optional) replaces the "How to use it" steps
 ├─ notes:     [{title, html}]                 panels on the Start page
 ├─ reference: [{chapter, title, html}]        Reference tab
 └─ chapters:  [{id, num, title, short, source, color:[light, dark],
                 topics: [{id, sec, title, learn (HTML), traps:[...],
                           types: [{id, name, cue, example?:{src, q, steps:[], answer}, gen(),
                                    noExam?, noMethod?, from?:['guideKey:typeKey']}]}]}]
```

Each **question type** has a `gen()` that returns a fresh question every call. The same generator feeds the practice box, the mixed exam and the "Another example" button, so one function gives unlimited worked examples as well as unlimited practice. A static `example` (for instance a sample problem copied from the lecture slides) is optional. Without one, the engine generates the example.

### Question kinds

| Constructor | Use for | Checking |
|---|---|---|
| `num(q, ans, unit, sol, {tol, abs, exact})` | calculations | relative tolerance (2% default), or `abs`, or `exact` |
| `mcq(q, correct, wrongs, sol)` | concept checks, classification | choices are shuffled |
| `mcqFixed(q, choices, i, sol)` | slide questions with fixed A–E order | |
| `text(q, ans, sol, {check, accept, fmt})` | typed answers (formulas, configurations, names) | `check(str)` returns `true`/`false` or `{ok, msg}`; or `accept` list compared with `norm()` |
| `text(q, ans, sol, {code:true, rows, starter, run, checkAns})` | code answers | a monospace box with Run / Check buttons; `run(src)` returns HTML for the output area, `check(src)` may return `{retry:true, msg}` for a code error so the attempt is not counted; `checkAns` is the reference text the self-test feeds to `check` |
| `multi(q, choices, correct, sol)` | select all that apply | exact set match |
| `order(q, itemsInOrder, dir, sol)` | ranking | exact sequence |
| `poolGen([[q, correct, wrongs, why], ...])` | quick concept-check banks | |

### Writing good content

- **Learn** sections assume zero background. Build each idea from the one before it, define every term the first time it appears, and use `.idea` boxes for the one sentence to remember.
- **Every type needs a cue** that says how to recognise it on an exam ("the words *at STP*").
- **Solutions** go in `steps(...)`, one line per step, ending with the bolded answer.
- Give `storageKey` a new value for each page, or progress collides between pages. Keep it stable once published: it is the guide's key in history files.
- Type names should name the method ("Related rates — ladder"), because the Which method? drill uses "topic — type" as its options. Types named "Concept checks" are left out of that drill automatically; set `noMethod: true` on any other type where the method is not the point.
- Old (v1) progress with streaks is migrated on load: a 2-streak becomes mastered (clean if it was never missed, otherwise concept).
- Content must not contain the literal text `</script`; the build refuses it.

## Requirements

Python 3 for the build and Node.js for the headless test. The built page is plain HTML/CSS/JS with no dependencies besides Google Fonts.

