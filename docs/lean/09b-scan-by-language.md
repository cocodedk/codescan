---
gate: bash scripts/gate.sh tests/test_scan_languages.py
---
# 09b: choose which languages a scan reads

## What the owner wants

After spec 09 every scan reads JavaScript and TypeScript as well as Python. A Python project that keeps
copied-in scripts (`static/js/app.js` in a Django app) then gets functions it never wrote in
`uncalled_functions` and `most_complex_functions`, with no way back to a Python-only scan. Starts from
`main` after spec 09 is merged.

## What changes

- **A `--languages` option.** `scanner.py` takes `--languages`, a comma-separated list of `python`,
  `javascript` and `typescript` (the language constants of spec 09). Without it every language is
  scanned. `analyze_directory` takes the same choice as a parameter, defaulting to every language.
- **Only the chosen languages are read.** A file whose extension belongs to a language not chosen is
  skipped before it is parsed, and does not count in the scan statistics.
- **Wrong names stop early.** An unknown or empty name stops the scan before anything is written, with a
  message naming the allowed values.

## Edges

- `--languages python` scans exactly the files the scanner read before spec 09.
- Names are case-insensitive and spaces around commas are ignored.
- A repeated name counts once.

## Done when

The suite passes, and a new `tests/test_scan_languages.py` proves (temporary projects, real Neo4j), on a
project holding `.py`, `.js` and `.ts` files:

1. Without `--languages`, all three files are scanned.
2. `--languages python` scans only the `.py` file.
3. `--languages python,typescript` scans the `.py` and `.ts` files.
4. `--languages " Python , JavaScript "` scans the `.py` and `.js` files.
5. `--languages ruby` and `--languages ""` stop with a message naming `python`, `javascript` and
   `typescript`, and write nothing to the graph.
6. `scanner.py --help` lists `--languages`, and the README's scanner options list it.
7. Every earlier test still passes.

## Out of scope

A setting in a config file or environment variable, choosing by folder, and per-language ignore lists.
