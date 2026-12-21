# Changelog

All notable changes to **NanoBarcoder Suite** are documented here.

This project is a derivative work of **ONTbarcoder 2.0** by Srivathsan, Feng,
Suárez, Emerson & Meier (Srivathsan et al. 2024, *Cladistics* 40: 192–203,
<https://doi.org/10.1111/cla.12566>). It is not an official release of the
original software and is not endorsed by its authors.

Versions follow **MAJOR.MINOR.PATCH** (MAJOR: incompatible changes to profiles,
`.cfg` files or outputs; MINOR: new features; PATCH: fixes and small
adjustments).

---

## [Unreleased]

### Added
- BLAST and Best Sequence: **Strip suffix from sample ID** accepts several
  suffixes separated by commas, or a regular expression after `re:`.

---

## [1.4.0] — 2026-12-21

### Added
- Parameter Sweep: **Load last used** brings back the configuration of the last
  sweep started.
- Parameter Sweep and Merge: `batch_sequences_report.tsv` (and the one for
  secondary variants) lists, for each unique sequence, in how many and which
  runs it came out.
- Parameter Sweep opens with the last configuration used.
- Parameter Sweep: **Clear** button to start again.
- Parameter Sweep: a form to choose the parameters to vary and their values,
  with the number of combinations shown; no .cfg needed. Files can still be
  imported and exported.
- **Marker** menu (Parameters > Demultiplexing): **New marker…** asks for a
  name, lengths and marker type; picking a saved marker loads them. COI is
  built in.
- Parameter Sweep: **Open in window** shows the combinations table in a separate,
  resizable window that keeps updating while the sweep runs.

### Changed
- Notes open formatted; an **Edit** button switches to the source
  (and reads **View** while editing).
- BLAST and Best Sequence: larger text in the stage cards.
- Parameter Sweep: a single **Stop** button, which interrupts at once.
- Parameter Sweep: the bar to drag is as visible as in BLAST, and table values
  are centred.
- Recent files: each name takes the colour of its type tag.
- Parameter Sweep: the additional-tool cards have icons, larger text and a
  hover effect.
- Selected text in fields and drop-down lists now has a strong highlight; it
  was almost invisible in the dark theme.
- Parameters: every tab now groups its settings in titled cards.
- Parameters, **General** tab: reorganised into titled cards in two columns
  (**Marker**, **Reads and processing**, **Intra-sample variants**). The variant
  fields are greyed out instead of hidden when the option is off, and their
  explanation is shorter, with the full text in a tooltip.
- Buttons: a clearer hover effect in both themes, also on the Notes toolbar,
  the API key **Show** button and the folding toggles, which had none.
- Switching between the light and dark theme is faster.
- BLAST API Search: summary cards, one card per stage and a warning strip in
  place of the text log, which is now folded under **Detailed log**.
- Best Sequence: the same summary view (identified, mismatches, no hit,
  samples, review flags), with the text log under **Detailed log**.
- Results: larger numbers in the four summary cards.
- Success/OK color changed from mint green to cyan (interface, HTML report and
  Excel highlights).
- Parameter Sweep: larger text in the combination tables.
- Parameter sweeps (and any repeated run in the same session) reuse the MAFFT
  alignments already computed for identical reads and options, up to 256 MB in
  memory; same results, less time.

### Fixed
- Notes preview in the dark theme: quotes, code and table headers were white
  with unreadable text.
- Best Sequence: sequences without expected taxonomy are no longer counted as
  taxonomic mismatch; they have their own card and `_no_reference.fasta`.
- The check marks of Analysis and Results no longer show while an analysis or
  parameter sweep is still running.
- Much shorter freezes of the window while an analysis or parameter sweep
  runs.
- `secondary_variants.fa`: when several samples shared a secondary sequence, only
  one of them (which one depended on thread timing) got the `type=corrected`
  record. Every one of them now gets it.

---

## [1.3.0] — 2026-12-20

### Added
- Conventional mode accepts gzip-compressed reads (`.fastq.gz`).
- Time per stage (reading, demultiplexing, consensus, comparison…) and the share
  taken by MAFFT, written to the process log and `log.txt` at the end of a run.
- System notification and taskbar flash when an analysis, a parameter sweep or a
  BLAST search ends while another program is in front.

### Changed
- Primer search stops early on alignments above the allowed mismatches; same
  results, less time.
- BLAST panel: the log can be resized by dragging the bar above it.

### Fixed
- Input files: a long file name no longer cuts off the file size.
- The ✓ badge of the multi-file drop zone is round, as intended (it was square).

## [1.2.0] — 2026-12-20

### Changed
- **Loaded-file colour is now light blue instead of green.** The drop zones
  (main window, `MultiDropZone`, Best Sequence reference zone, Parameter Sweep
  zones) and the FASTQ Inspector file row use `BLUE_LIGHT` / `BLUE_MID` when a
  file is loaded, and the file-name label is blue, matching the loaded rows of
  Input files.

### Changed (dark theme)
- Finished phase card, sidebar "done" steps and best sweep run use a muted cyan
  instead of green.
- Process log: readable colours for time, info, ok, warning and error lines
  (contrast >= 5:1) on a darker ground; lines already shown are recoloured
  when the theme is switched.

### Changed (Parameter Sweep)
- Progress is shown in cards (combination, elapsed, ETA, current run) plus
  best / range / average-duration cards, instead of text inside the bars.
- New table with one row per combination (all of them): swept parameters,
  time, barcodes in `consensus_filtered.fa`, difference to the best run,
  status; sortable, exportable to CSV. The raw log is folded below it.
- The configuration folds into one line while a sweep runs; config warnings
  sit behind a toggle; the additional tools are cards that open on click.

### Added
- Animated icon for the Analysis step in the sidebar while an analysis runs
  (travelling pulse on the icon plus a pulsing dot at the right); it returns to
  the done look with the check mark when the analysis finishes.
- Round ✓ badge beside the title of the multi-file drop zone once at least
  one file is loaded, the same confirmation shown in the Input files rows.

## [1.1.2] — 2026-12-15

### Fixed
- **Silent crash during long real-time runs.** The program could close with no
  message (Windows event `0xC0000409` in `Qt5Core.dll`) when a pipeline worker
  was replaced while the previous worker thread was still finishing; Qt then
  aborted the whole process ("QThread: Destroyed while thread is still
  running"). Running several instances at once made it more likely. Every
  pipeline worker is now kept alive until its thread has really ended.
- Fatal Qt messages, together with the stack of every Python thread, are now
  written to `NanoBarcoderSuite_crash.log` in the user's home folder (the
  windowed build has no console, so they used to be lost).

## [1.1.1] — 2026-12-03

First public release.

### What it adds to ONTbarcoder 2.0
- **Python 3 rewrite** of the interface and the pipeline, with deterministic
  multiprocessing. The barcode-calling algorithm is unchanged.
- **Input files page:** compact file rows, a *Ready check* card, a
  *Demultiplexing summary* of the CSV (samples, tags, primer pairs, genetic
  codes, duplicate-name warnings), a *Recent files* list and a large
  Conventional / Real-Time mode selector.
- **Analysis tools:** FASTA Compare, FASTA Tools, FASTQ Inspector, BLAST
  (results workbook with Summary and Best hit sheets), Best Sequence, BOLD
  Formatter, Notes and Parameter Sweep.
- **Per-sample genetic code** in the demultiplexing CSV and a **non-coding
  marker** mode.
- **HTML report** that works offline (inline SVG charts), with intra-sample
  variants, a read funnel and status columns.
- **Light and dark themes**, UI scaling (including 4K), contextual help icons
  linked to the manual, and an optional update check.
