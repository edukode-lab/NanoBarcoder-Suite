"""Summary view of a BLAST search or a Best Sequence run: stat cards, one card
per stage and a warning strip, with the text log folded underneath. It reads the
same status lines the worker sends to the log, so the two never disagree."""
from __future__ import annotations
import html
import re

from PyQt5 import QtCore, QtWidgets
import ont_ui
from .shared import *
from .batch_sweep_panel import _SweepCard

_BATCH = re.compile(r"\[[^\]]*?(\d+)/(\d+)\]")
_STAGES = (("blast", "BLAST"), ("organism", "Organism ID"), ("taxonomy", "Taxonomy"))


class _RunSummary(QtWidgets.QWidget):
    """The layout both summaries share. Subclasses name their cards as
    (key, title, accent) and stages as (key, title), and implement feed()."""
    CARDS = ()
    STAGES = ()
    logToggled = QtCore.pyqtSignal()

    def __init__(self, log: QtWidgets.QPlainTextEdit, parent=None):
        super().__init__(parent)
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(20, 0, 20, 8)
        lay.setSpacing(8)

        row = QtWidgets.QHBoxLayout()
        self._cards = {}
        for key, title, accent in self.CARDS:
            self._cards[key] = _SweepCard(title, accent=accent)
            row.addWidget(self._cards[key], 1)
        lay.addLayout(row)

        bar_row = QtWidgets.QHBoxLayout()
        self._bar = QtWidgets.QProgressBar()
        self._bar.setFixedHeight(6)
        self._bar.setTextVisible(False)
        self._bar.setStyleSheet(
            f"QProgressBar {{ background:{GRAY_LINE}; border:none; border-radius:3px; }}"
            f"QProgressBar::chunk {{ background:{BLUE_MID}; border-radius:3px; }}")
        self._pct = make_label("", size=13, color=TEXT_SEC)
        bar_row.addWidget(self._bar, 1)
        bar_row.addWidget(self._pct)
        lay.addLayout(bar_row)

        stage_row = QtWidgets.QHBoxLayout()
        self._stages = {}
        for key, title in self.STAGES:
            lbl = QtWidgets.QLabel()
            lbl.setObjectName("blast_stage")
            lbl.setTextFormat(QtCore.Qt.RichText)
            lbl.setWordWrap(True)
            lbl.setStyleSheet(
                f"QLabel#blast_stage {{ background:{GRAY_CARD}; border:1px solid {GRAY_LINE};"
                f" border-radius:8px; padding:8px 12px; color:{TEXT_PRI}; font-size:18px; }}")
            stage_row.addWidget(lbl, 1)
            self._stages[key] = (lbl, title)
        lay.addLayout(stage_row)

        self._warn = QtWidgets.QLabel()
        self._warn.setWordWrap(True)
        self._warn.setTextFormat(QtCore.Qt.PlainText)
        self._warn.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        self._warn.setStyleSheet(
            f"color:{AMBER}; border:1px solid {AMBER}; border-radius:8px;"
            f" padding:6px 12px; font-size:14px;")
        lay.addWidget(self._warn)

        self._toggle = QtWidgets.QToolButton()
        self._toggle.setText("Detailed log")
        self._toggle.setCheckable(True)
        self._toggle.setArrowType(QtCore.Qt.RightArrow)
        self._toggle.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self._toggle.setCursor(QtCore.Qt.PointingHandCursor)
        self._toggle.setStyleSheet(
            f"QToolButton {{ border:none; background:transparent; color:{BLUE};"
            f" font-size:14px; font-weight:600; }}"
            f"QToolButton:hover {{ background:{BLUE_LIGHT}; border-radius:6px; }}")
        self._toggle.toggled.connect(self._on_toggle)
        lay.addWidget(self._toggle)

        self._log = log
        log.setMinimumHeight(120)
        log.hide()
        lay.addWidget(log, 1)
        lay.addStretch()
        self.reset()

    def log_open(self) -> bool:
        return self._toggle.isChecked()

    def _on_toggle(self, on: bool):
        self._toggle.setArrowType(QtCore.Qt.DownArrow if on else QtCore.Qt.RightArrow)
        self._log.setVisible(on)
        self.logToggled.emit()

    def reset(self):
        self._notes = []
        for card in self._cards.values():
            card.set_value("—", "")
        self.set_percent(0)
        for key in self._stages:
            self._set_stage(key, "Waiting")
        self._warn.hide()
        self._warn.clear()

    def set_percent(self, pct: int):
        self._bar.setValue(pct)
        self._pct.setText(f"{pct}%")

    def _add_note(self, note: str):
        if note and note not in self._notes:
            self._notes.append(note)
            self._warn.setText("  ·  ".join(self._notes))
            self._warn.show()

    def _set_stage(self, key: str, text: str):
        lbl, title = self._stages[key]
        done = "✓" in text
        text = text.replace("✓", "").strip()
        mark = f"<span style='color:{ont_ui.tok('ok')}'>✓</span> " if done else ""
        lbl.setText(f"{mark}<b>{title}</b><br>"
                    f"<span style='font-size:16px'>{html.escape(text)}</span>")

    def feed(self, key: str, text: str):
        raise NotImplementedError


class BlastSummary(_RunSummary):
    CARDS = (("hits", "Hits", True), ("batches", "Batches", False),
             ("ref", "Reference filled", False), ("req", "NCBI requests", False))
    STAGES = _STAGES

    def reset(self):
        self._hits_by_batch = {}
        super().reset()

    def set_elapsed(self, text: str):
        card = self._cards["batches"]
        card.set_value(card._value.text(), f"Time {text}")

    def feed(self, key: str, text: str):
        """Take one status line of the worker ("Name │ message")."""
        body = text.split("│", 1)[-1].strip()
        if key in self._stages:
            self._set_stage(key, body)
            batch = _BATCH.search(body)
            if batch:
                current, total = batch.groups()
                got = re.search(r"(\d+) hits retrieved", body)
                if got:
                    self._hits_by_batch[batch.group(0)] = int(got.group(1))
                    self._cards["hits"].set_value(
                        str(sum(self._hits_by_batch.values())), "retrieved so far")
                self._cards["batches"].set_value(f"{current} / {total}")
        elif key == "info":
            stats = re.search(r"(\d+) requests · (\d+) rate limit.*?(\d+) server", text)
            if stats:
                n, limits, errors = stats.groups()
                self._cards["req"].set_value(n, f"{limits} rate limits, {errors} server errors")
        elif key == "result":
            self._feed_result(text)

    def _feed_result(self, text: str):
        head = text.split("│", 1)[0].strip()
        if head == "Output":
            return
        written = re.search(r"(\d+) hits written", text)
        if written:
            self._cards["hits"].set_value(written.group(1), "written")
        filled = re.search(r"(\d+)/(\d+) rows filled", text)
        if filled:
            self._cards["ref"].set_value(filled.group(1), f"of {filled.group(2)} rows")
        # Everything the cards do not already show goes to the warning strip.
        parts = [p.strip() for p in re.split(r"│| · ", text.split("│", 1)[-1])]
        shown = ("hits written", "rows filled", "Tax_level_match added")
        notes = [p for p in parts
                 if p and not any(s in p for s in shown)]
        if head.startswith(("ERROR", "XLSX", "Stopped")):
            notes.insert(0, head)
        for note in notes:
            self._add_note(note)


class BestSeqSummary(_RunSummary):
    CARDS = (("identified", "Identified", True), ("mismatch", "Taxonomic mismatch", False),
             ("nohit", "No BLAST hit", False), ("noref", "No reference", False),
             ("samples", "Samples", False))
    STAGES = (("files", "Input"), ("select", "Selection"), ("review", "Review"))

    def set_elapsed(self, text: str):
        card = self._cards["samples"]
        sub = card._sub.text().split(" · Time")[0]
        card.set_value(card._value.text(), f"{sub} · Time {text}" if sub else f"Time {text}")

    def feed(self, key: str, text: str):
        head = text.split("│", 1)[0].strip()
        body = text.split("│", 1)[-1].strip()
        if head == "Warning":
            self._add_note(body)
        elif key == "files":
            loaded = re.search(r"(\d+) runs · (\d+) sequences · (\d+) samples", body)
            if loaded:
                runs, seqs, samples = loaded.groups()
                self._cards["samples"].set_value(samples, f"{runs} run(s), {seqs} seqs")
                body = f"{runs} run(s) loaded ✓"
            self._set_stage("files", body)
        elif key in ("identical", "select"):
            done = head in ("Classified", "Selected")
            self._set_stage("select", body + (" ✓" if done else ""))
        elif key == "review":
            self._set_stage("review", body.replace("(see the Flag column)", "").strip())
        elif key == "result":
            if head == "Output":
                return
            found = re.search(r"(\d+) (?:best )?sequences · (\d+) identified · "
                              r"(\d+) no BLAST hit · (\d+) taxonomic mismatch · "
                              r"(\d+) no reference", body)
            if found:
                total, identified, nohit, mismatch, noref = found.groups()
                self._cards["identified"].set_value(identified, f"of {total} sequences")
                self._cards["nohit"].set_value(nohit)
                self._cards["mismatch"].set_value(mismatch)
                self._cards["noref"].set_value(noref, "no expected taxonomy")
            if head != "Completed":
                self._add_note(f"{head}: {body}")
