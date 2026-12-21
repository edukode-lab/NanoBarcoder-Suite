"""Form that builds a sweep grid without writing a .cfg by hand.

One row per parameter to vary. The form only produces the {key: [values]}
dict of a grid; the panel writes it as an ordinary .cfg, so validation, the
sweep itself and resuming work exactly as with a hand-written file.
"""
from __future__ import annotations

from PyQt5 import QtCore, QtWidgets

from .shared import *
from .batch_sweep import PARAM_SPECS, PHASE1_PARAM_KEYS, _cast_and_validate

# The "Add parameter" list: (category, [(key, name)]), following the
# Parameters tabs.
CATEGORIES = [
    ("Demultiplexing", [
        ("minlen", "Minimum length (bp)"),
        ("explen", "Barcode length (bp)"),
        ("demlen", "Window of barcode length ± (bp)"),
        ("primersearchlen", "Window for primer search (bp)"),
        ("primermismatch", "Primer mismatches allowed"),
        ("tagmm", "Tag mismatches allowed")]),
    ("Consensus", [
        ("consfreqfixed", "Main consensus calling frequency"),
        ("consfreqmin", "Frequency range: minimum"),
        ("consfreqmax", "Frequency range: maximum"),
        ("consfreqstep", "Frequency range: step"),
        ("qclentol", "QC length tolerance ± (bp)"),
        ("lendev", "Max. read length deviation (bp)"),
        ("mincoverage", "Minimum read coverage"),
        ("maxcoverage", "Maximum coverage"),
        ("coverage2b", "Coverage phase 2b")]),
    ("Intra-sample variants", [
        ("resolve_mixed.enabled", "Detect intra-sample variants"),
        ("resolve_mixed.min_secondary_frac", "Min. secondary fraction (%)"),
        ("resolve_mixed.tolerance", "Tolerance (%)"),
        ("resolve_mixed.min_variant_reads", "Min. reads"),
        ("resolve_mixed.alert_divergence", "Contamination alert (%)")]),
    ("Phases", [
        ("run_phase1", "Run phase 1"),
        ("run_phase2a", "Run phase 2a"),
        ("run_phase2b", "Run phase 2b"),
        ("run_phase3", "Run phase 3")]),
    ("Reads and run", [
        ("minq", "Minimum mean read quality (Q)"),
        ("gencode", "Genetic code (NCBI table)"),
        ("n_threads", "Processing threads")]),
]
# A row stands alone, without its category: say what "Tolerance" refers to.
NAMES = {key: (f"Variants: {name[0].lower()}{name[1:]}"
               if cat == "Intra-sample variants" and key != "resolve_mixed.enabled"
               else name)
         for cat, pairs in CATEGORIES for key, name in pairs}
MAX_STEPS = 200
_TRUE = ("1", "true", "yes", "on")


def panel_value(base: dict, key: str) -> str:
    """The Parameters-panel value of *key*, written as in a .cfg ('' if unset
    or outside the sweepable range)."""
    node = base or {}
    for part in key.split("."):
        node = node.get(part) if isinstance(node, dict) else None
    if node is None:
        return ""
    kind = PARAM_SPECS[key][0]
    if kind == "bool":
        return "true" if node else "false"
    if kind == "percent":
        node = round(node * 100, 2)
    text = f"{node:g}" if isinstance(node, float) else str(node)
    try:
        _cast_and_validate(key, text)
    except ValueError:
        return ""
    return text


def _progression(values):
    """(first, last, step) if *values* are an increasing regular series."""
    try:
        nums = [float(v) for v in values]
    except ValueError:
        return None
    if len(nums) == 1:
        return nums[0], nums[0], 0.05
    step = nums[1] - nums[0]
    if step < 0.0099 or any(abs(b - a - step) > 1e-6 for a, b in zip(nums, nums[1:])):
        return None
    return nums[0], nums[-1], step


class _Values(QtWidgets.QWidget):
    """The values of one parameter: from/to/step for a frequency, two check
    boxes for on/off, removable chips for everything else."""
    changed = QtCore.pyqtSignal()

    def __init__(self, key, values, parent=None):
        super().__init__(parent)
        self.key = key
        self._values = list(values)
        kind, *limits = PARAM_SPECS[key]
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(6)
        lay.addLayout(row)
        self._note = make_label("", size=14, color=TEXT_SEC)
        self._note.setWordWrap(True)
        lay.addWidget(self._note)
        self._note.hide()

        series = _progression(self._values) if kind == "float" and self._values else None
        self._mode = ("series" if series else
                      "bool" if kind == "bool" else "chips")
        if self._mode == "series":
            self._spins = []
            for text, value, lo, hi in (("from", series[0], *limits),
                                        ("to", series[1], *limits),
                                        ("step", series[2], 0.01, 0.5)):
                row.addWidget(make_label(text, size=14, color=TEXT_SEC))
                spin = QtWidgets.QDoubleSpinBox()
                spin.setRange(lo, hi)
                spin.setSingleStep(0.05)
                spin.setDecimals(2)
                spin.setValue(value)
                spin.setMinimumWidth(86)
                row.addWidget(spin)
                self._spins.append(spin)
            row.addStretch()
            for spin in self._spins:
                spin.valueChanged.connect(self._series_changed)
            self._show_series()
        elif self._mode == "bool":
            self._checks = []
            on = [v.lower() in _TRUE for v in self._values]
            for text, state in (("On", True), ("Off", False)):
                box = QtWidgets.QCheckBox(text)
                box.setChecked(state in on)
                box.toggled.connect(self._bool_changed)
                row.addWidget(box)
                self._checks.append(box)
            row.addStretch()
        else:
            self._chips = QtWidgets.QHBoxLayout()
            self._chips.setSpacing(6)
            row.addLayout(self._chips)
            self._add = QtWidgets.QLineEdit()
            self._add.setPlaceholderText("add value…")
            self._add.setMinimumWidth(110)
            self._add.setMaximumWidth(220)
            self._add.editingFinished.connect(self._add_typed)
            self._add.textEdited.connect(lambda _: self._say(""))
            row.addWidget(self._add)
            row.addStretch()
            self._draw_chips()

    def values(self):
        return list(self._values)

    def _say(self, text, error=False):
        self._note.setStyleSheet(
            f"font-size:14px; color:{RED if error else TEXT_SEC};")
        self._note.setText(text)
        self._note.setVisible(bool(text))

    # ── from / to / step ────────────────────────────────────────────────
    def _series_changed(self, *_):
        first, last, step = (s.value() for s in self._spins)
        count = int((last - first) / step + 1e-6) + 1 if last >= first else 0
        self._values = [f"{first + i * step:.2f}"
                        for i in range(min(count, MAX_STEPS))]
        self._show_series()
        self.changed.emit()

    def _show_series(self):
        if not self._values:
            self._say("“to” must not be smaller than “from”.", error=True)
            return
        shown = ", ".join(self._values[:12])
        self._say(shown + (", …" if len(self._values) > 12 else ""))

    def _bool_changed(self, *_):
        self._values = [v for v, box in zip(("true", "false"), self._checks)
                        if box.isChecked()]
        self.changed.emit()

    # ── chips ───────────────────────────────────────────────────────────
    def _add_typed(self):
        text = self._add.text().strip()
        if not text:
            return
        added, problem = [], ""
        for value in (v.strip() for v in text.split(",")):
            if not value:
                continue
            try:
                _cast_and_validate(self.key, value)
            except ValueError as e:
                problem = str(e).split(": ", 1)[-1]
                continue
            if value not in self._values + added:
                added.append(value)
        self._say(problem, error=True)
        if not problem:
            self._add.clear()
        if added:
            self._values += added
            self._draw_chips()
            self.changed.emit()

    def _remove(self, value):
        self._values.remove(value)
        self._draw_chips()
        self.changed.emit()

    def _draw_chips(self):
        while self._chips.count():
            widget = self._chips.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        for value in self._values:
            chip = QtWidgets.QPushButton(f"{value}  ×")
            chip.setCursor(QtCore.Qt.PointingHandCursor)
            chip.setToolTip("Remove this value")
            chip.setStyleSheet(
                f"QPushButton {{ background:{BLUE_LIGHT}; color:{BLUE}; border:1px solid"
                f" {BLUE_LIGHT}; border-radius:6px; padding:4px 10px; font-size:16px; }}"
                f"QPushButton:hover {{ background:{RED_LT}; color:{RED};"
                f" border-color:{RED}; }}")
            chip.clicked.connect(lambda _, v=value: self._remove(v))
            self._chips.addWidget(chip)


class _ParameterPicker(QtWidgets.QFrame):
    """Popup list of the sweepable parameters, folded by category. The ones
    already in the form are greyed out."""
    picked = QtCore.pyqtSignal(str)
    WIDTH = 400

    def __init__(self, used, parent=None):
        super().__init__(parent, QtCore.Qt.Popup)
        self.setObjectName("param_picker")
        self.setStyleSheet(
            f"QFrame#param_picker {{ background:{WHITE}; border:1px solid {GRAY_LINE}; }}")
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        self.tree = tree = QtWidgets.QTreeWidget()
        tree.setHeaderHidden(True)
        tree.setIndentation(18)
        tree.setExpandsOnDoubleClick(False)
        tree.setStyleSheet(
            f"QTreeWidget {{ background:{WHITE}; border:none; font-size:16px;"
            f" selection-background-color:{BLUE_LIGHT}; }}"
            f"QTreeWidget::item {{ padding:6px 4px; }}"
            f"QTreeWidget::item:hover, QTreeWidget::item:selected"
            f" {{ background:{BLUE_LIGHT}; color:{TEXT_PRI}; }}"
            f"QTreeWidget::item:disabled {{ color:{TEXT_HINT}; }}")
        lay.addWidget(tree)
        for category, pairs in CATEGORIES:
            top = QtWidgets.QTreeWidgetItem([f"{category}  ({len(pairs)})"])
            font = tree.font()
            font.setPixelSize(16)
            font.setBold(True)
            top.setFont(0, font)
            tree.addTopLevelItem(top)
            for key, name in pairs:
                item = QtWidgets.QTreeWidgetItem([name])
                item.setData(0, QtCore.Qt.UserRole, key)
                if key in used:
                    item.setText(0, f"{name}   ✓ added")
                    item.setFlags(QtCore.Qt.NoItemFlags)
                top.addChild(item)
        tree.itemClicked.connect(self._on_clicked)
        tree.itemActivated.connect(self._on_clicked)   # keyboard
        tree.itemExpanded.connect(self._fit)
        tree.itemCollapsed.connect(self._fit)

    def _on_clicked(self, item, _column=0):
        key = item.data(0, QtCore.Qt.UserRole)
        if key is None:
            item.setExpanded(not item.isExpanded())
        elif item.flags() & QtCore.Qt.ItemIsEnabled:
            self.close()
            self.picked.emit(key)

    def open_at(self, button):
        """Open under *button*, or above it when there is more room there."""
        screen = button.screen().availableGeometry()
        top = button.mapToGlobal(QtCore.QPoint(0, 0))
        below = screen.bottom() - (top.y() + button.height()) - 8
        above = top.y() - screen.top() - 8
        self._anchor = (top, button.height(), below >= min(above, 420), below, above)
        self._fit()
        self.show()
        self.tree.setFocus()

    def _fit(self, *_):
        """As tall as the rows showing, within the room on that side."""
        top, height, down, below, above = self._anchor
        rows, it = 0, QtWidgets.QTreeWidgetItemIterator(self.tree)
        while it.value():
            item = it.value()
            if item.parent() is None or item.parent().isExpanded():
                rows += max(self.tree.visualItemRect(item).height(), 34)
            it += 1
        wanted = rows + 14
        tall = max(120, min(wanted, below if down else above))
        y = top.y() + height + 2 if down else top.y() - tall - 2
        self.setGeometry(top.x(), y, self.WIDTH, tall)


class SweepForm(QtWidgets.QWidget):
    """Rows of (parameter, values). Emits `changed` on every edit and
    `fileDropped` when a .cfg is dropped on it."""
    changed = QtCore.pyqtSignal()
    fileDropped = QtCore.pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._base_provider = None
        self._rows = []            # (key, frame, _Values, count label)

        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self._empty = make_label(
            "Add the parameters you want to vary (or import a .cfg). Everything "
            "else keeps its value from the Parameters tab.",
            size=16, color=TEXT_SEC)
        self._empty.setWordWrap(True)
        lay.addWidget(self._empty)
        self._list = QtWidgets.QVBoxLayout()
        self._list.setSpacing(8)
        lay.addLayout(self._list)

        self._add_btn = QtWidgets.QPushButton("+  Add parameter")
        self._add_btn.setObjectName("secondary_btn")
        self._add_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self._add_btn.clicked.connect(self._open_menu)
        lay.addWidget(self._add_btn, 0, QtCore.Qt.AlignLeft)

    def set_base_provider(self, provider):
        """provider() -> Parameters-panel values, the first value of a new row."""
        self._base_provider = provider

    def keys(self):
        return [row[0] for row in self._rows]

    def is_complete(self):
        return bool(self._rows) and all(row[2].values() for row in self._rows)

    def sweep(self):
        """{key: [values]} in run order: demultiplexing parameters first, so
        Phase 1 is not repeated more than needed."""
        rows = sorted(self._rows, key=lambda r: r[0] not in PHASE1_PARAM_KEYS)
        return {key: editor.values() for key, _, editor, _ in rows}

    def set_sweep(self, sweep):
        """Replace the rows (no `changed` signal)."""
        for key in self.keys():
            self._drop_row(key)
        for key, values in sweep.items():
            self._add_row(key, values)

    def add_parameter(self, key):
        base = None
        if self._base_provider is not None:
            try:
                base = self._base_provider()
            except Exception:
                base = None
        first = panel_value(base, key)
        self._add_row(key, [first] if first else [])
        self.changed.emit()

    def _open_menu(self):
        picker = _ParameterPicker(set(self.keys()), self)
        picker.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        picker.picked.connect(self.add_parameter)
        picker.open_at(self._add_btn)

    def _add_row(self, key, values):
        frame = QtWidgets.QFrame()
        frame.setObjectName("sweep_row")
        frame.setStyleSheet(
            f"QFrame#sweep_row {{ border:none; border-top:1px solid {GRAY_LINE}; }}")
        lay = QtWidgets.QHBoxLayout(frame)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(12)
        name = make_label(NAMES.get(key, key), size=16)
        name.setWordWrap(True)
        name.setFixedWidth(260)
        name.setToolTip(f"Key in a .cfg: {key}")
        lay.addWidget(name, 0, QtCore.Qt.AlignTop)
        editor = _Values(key, values)
        lay.addWidget(editor, 1)
        count = make_label("", size=14, color=TEXT_SEC)
        count.setFixedWidth(70)
        lay.addWidget(count, 0, QtCore.Qt.AlignTop)
        remove = QtWidgets.QPushButton("✕")
        remove.setFixedSize(28, 28)
        remove.setCursor(QtCore.Qt.PointingHandCursor)
        remove.setToolTip("Stop varying this parameter")
        remove.setStyleSheet(
            f"QPushButton {{ background:transparent; color:{TEXT_SEC}; border:none;"
            f" border-radius:5px; font-weight:bold; }}"
            f"QPushButton:hover {{ background:{RED_LT}; color:{RED}; }}")
        remove.clicked.connect(lambda _, k=key: self._remove_row(k))
        lay.addWidget(remove, 0, QtCore.Qt.AlignTop)

        row = (key, frame, editor, count)
        editor.changed.connect(lambda r=row: self._row_changed(r))
        self._rows.append(row)
        self._list.addWidget(frame)
        self._count(row)
        self._empty.hide()

    @staticmethod
    def _count(row):
        n = len(row[2].values())
        row[3].setText(f"{n} value" + ("" if n == 1 else "s"))

    def _row_changed(self, row):
        self._count(row)
        self.changed.emit()

    def _drop_row(self, key):
        for row in list(self._rows):
            if row[0] == key:
                self._rows.remove(row)
                row[1].hide()
                row[1].deleteLater()
        self._empty.setVisible(not self._rows)

    def _remove_row(self, key):
        self._drop_row(key)
        self.changed.emit()

    # ── .cfg drag & drop ────────────────────────────────────────────────
    @staticmethod
    def _dropped_cfg(event):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith((".cfg", ".txt", ".ini")):
                return path
        return ""

    def dragEnterEvent(self, event):
        if self._dropped_cfg(event):
            event.acceptProposedAction()

    def dropEvent(self, event):
        path = self._dropped_cfg(event)
        if path:
            event.acceptProposedAction()
            self.fileDropped.emit(path)
