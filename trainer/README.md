# Strep A bench trainer

A practice simulator for running a point-of-care Strep A PCR test on a benchtop analyser (cobas Liat analyser with the Strep A test kit). It runs in a web browser, fully offline. Nothing is installed and nothing is sent anywhere.

## Open it

Double-click `index.html`. Keep the `lib` and `fonts` folders beside it.

To put it on the web with GitHub Pages: in the repository go to Settings, Pages, choose the main branch and the root folder, and save. The trainer is then served from the repository's Pages address.

## What is in it

| Section | What it does |
| --- | --- |
| Parts | Tour of the analyser and kit on a 3D bench, then a test |
| Swab | Collecting the throat swab, with a hands-on swab task |
| Test | A patient test from log on to recorded result, with a pipette task and a live door timer |
| New lot | Negative and positive controls for a new box of tubes |
| Faults | Twelve cases of things that go wrong |
| Check | Ten questions and an unaided run, ending in a practice record |
| Patient | Plain-language page for people having the test |
| Site | Set-up checklist, quality control, standards and limits |
| Sources | Every document the trainer is built on |

## Files

- `index.html` is the built trainer.
- `lib/three.min.js` is the 3D library (three.js r128, MIT licence).
- `fonts/` holds Atkinson Hyperlegible Next and Mono (SIL Open Font Licence).
- `src/` holds the working files. The wording of every step, fault and quiz question is in `content-a.js` and `content-b.js`.
- `build.js` rebuilds `index.html` from `src/`. It needs Node.js and nothing else: `node build.js`.
- `test/` holds the browser walkthrough scripts used to check the build (they need Playwright and Chrome).
- `START HERE.txt` is the plain-language guide. `RESEARCH NOTES.txt` is the research with links.

## Read this before using it with staff

- It is an independent practice tool. Roche and Copan did not make it, review it or endorse it. Their product names are used only to say what the tool is about.
- It follows the maker's United States documents. Check the steps against the instructions for use supplied with your kit.
- The analyser screen is simplified. Wording on a real analyser depends on its software version.
- It is a rehearsal, not a competency sign-off, and it gives no treatment advice.
