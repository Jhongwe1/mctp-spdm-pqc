# ADR 0014 — A document is written for its reader, and the working log is kept apart

**Date:** 2026-12-09
**Status:** accepted

## Context

This repository is read by people who did not do the work: someone deciding in
a few minutes what it shows, an engineer checking a claim, and possibly the
maintainers whose reviews it links to. On 2026-12-09 the owner judged that it
carried too much personal record for that. Measured at `75085ce`, the version
pushed on 2026-12-08:

- `docs/upstream/README.md` was 6,361 lines. 49 of its 56 sections were dated
  narratives of events — sent, reviewed, revised, merged, read back — with 581
  clock times, the two maintainers named 304 times, and the author in the third
  person. What a reader needed from it, what was sent where and what became of
  it, was one table and some prose near the top.
- `README.md`'s first screen, between the CI badge and the first section, was a
  117-line paragraph listing every merged change with its date. Its G7 row was
  one table cell of about 6,900 characters.
- `RUNBOOK.md` is a manual whose third line promises that anyone who follows it
  gets this repository's results. Its section 0 was about 150 KB, more than
  half the file: progress by day, a to-do list, a local path, a note on which
  exercises were not yet done, and a gate table whose G7 row was another copy
  of the upstream log. Five notes on what to say in an interview sat in the
  manual's own sections.
- The upstream counts were restated in five files. 18 of the 37 commits pushed
  on 2026-12-08 changed `docs/upstream/README.md`, and on that day alone two
  copies were found wrong: `docs/limitations.md`'s count, stale since
  2026-12-03, and the log's account of #565, which had missed a review
  re-request.

The owner's first instruction was to stop tracking `RUNBOOK.md` and
`docs/upstream/` altogether. That would also have removed the manual that
eleven scripts and the Dockerfile point to when something fails, and the five
write-ups, one of which a pin names and CI checks. It would have left the README
paragraph and the G7 row, the two things a reader sees first. The line that
separates what belongs here from what does not runs through the files, not
between them.

## Decision

1. **Content is placed by its reader.** The repository keeps what a reader of
   the system needs: the manual, the evidence, the write-ups, the decision
   records, and `LOG.md`'s findings. The working log — events, times, a day's
   progress and to-do list — moves to `records/`, which `.gitignore` excludes
   and which has a git history of its own. `verify_repo.sh` refuses to let it
   become tracked, as it does for `plan/`, `archive/` and `study/`.
2. **`docs/upstream/README.md` is an index.** Per change: the repository, the
   link, what it changes, the date it merged. Per candidate: what became of it,
   including what was not sent and why. No clock times and no account of who
   reviewed what: the review is one click away, in the reviewers' own words.
3. **A count is stated where a reader looks for it, and checked against the
   list.** `verify_repo.sh` counts the index's merged rows and fails when a
   sentence states another number, instead of five files being kept in step by
   hand.
4. **`RUNBOOK.md`'s section 0 says what this is and where to start.** Status is
   in the README's gate table, so the check that three gate tables agree
   becomes a check that two do.
5. **History is not rewritten.** The log's last version in this repository is
   `75085ce`. Rewriting history would change every commit id that `LOG.md`, the
   decision records and upstream pull requests cite, for content that was never
   secret.

## Consequences

- None of the 21 links into `docs/upstream/README.md` carries an anchor, so
  none breaks. Every candidate keeps its number, so a script or document that
  cites "candidate 14" still finds it.
- The build blockers that `harness/build_openbmc_spdm.sh` reproduces were only
  in the log. They move, unchanged, to `docs/upstream/openbmc-spdm-build.md`.
- `LOG.md`, `docs/progress.md` and the decision records are records of their
  day and are not edited. Where they name a section of the old log, or its
  reproductions, those are in `75085ce`.
- A public file changes when an upstream change is sent, merged or closed, not
  when it is reviewed.
- `records/` has no remote until the owner creates a private one. Until then
  its history is on one disk.
