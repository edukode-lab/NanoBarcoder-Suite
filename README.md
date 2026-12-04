# NanoBarcoder Suite

Desktop tool for demultiplexing and analysis of **Oxford Nanopore (ONT)** reads
using DNA barcodes.

This is a fork / Python 3 rewrite of **ONTbarcoder 2.0**
(Srivathsan et al. 2024, *Cladistics* 40: 192–203,
<https://doi.org/10.1111/cla.12566>). The barcode-calling algorithm is unchanged;
this fork rebuilds the interface, ports the pipeline to Python 3 with
deterministic multiprocessing, and adds a set of analysis tools (FASTA
Compare, FASTA Tools, FASTQ Inspector, BLAST, Best Sequence, Notes, Parameter
Sweep) plus a non-coding marker mode.

**NanoBarcoder Suite is an independent derivative of ONTbarcoder 2.x. It is not an official release of the original software and is not endorsed by its authors.**

See [`CHANGELOG.md`](CHANGELOG.md) for the full list of differences from the
original.

## Screenshots

| Conventional mode | Real-time mode |
| :---: | :---: |
| ![Conventional mode](guide/images/mode-conventional.png) | ![Real-time mode](guide/images/mode-realtime.png) |
| Single completed FASTQ file | FASTQ files generated live during sequencing |

**Light and dark themes** (toggle in the top bar), with the sidebar split into *Workflow* and *Utilities* tabs:

![Dark theme](guide/images/theme-dark.png)

## Releases (ready-to-run executables)

Prebuilt bundles are published on the **[Releases](../../releases)** page — no
Python install needed:

| Platform | Asset                        |
| -------- | ---------------------------- |
| Windows  | `NanoBarcoderSuite_win.zip`  |
| Linux    | *Not published yet for 1.1.1* — [run from source](#running-from-source) or [build it](#building-the-executables) with `./build_linux.sh` |

Unpack the Windows zip and run the `NanoBarcoderSuite` executable.

## Running from source

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python NanoBarcoderSuite.py
```

Requires Python 3.11+ (tested on 3.13). For real-time barcoding you also need
**Dorado** and the **POD5** tooling installed and on `PATH`.

## Project layout

```
NanoBarcoderSuite.py          Main application / GUI
_utilities/              Worker pipeline + tool panels
  pipeline.py            Deterministic multiprocessing worker pipeline
  batch_sweep.py / batch_sweep_panel.py / best_seq_panel.py /
  blast_panel.py / compare_panel.py / fasta_tools.py /
  fastq_inspector.py / notes_panel.py / shared.py
  orf_trim_fasta.py      ORF trimming (FASTA Tools → Trim to coding ORF; also a CLI)
_mafftfiles/             Bundled MAFFT (disttbfast) + parameter files
_profiles/               Saved parameter profiles + BLAST config (git-ignored)
_notes/                  Markdown notes shown in the Notes panel
guide/                   User manual (HTML) + screenshots
icon.ico                 Application icon

NanoBarcoderSuite.spec        PyInstaller recipe — Windows
NanoBarcoderSuite_linux.spec  PyInstaller recipe — Linux
build_linux.sh           Linux build driver (runs PyInstaller, assembles the
                         bundle, produces dist/NanoBarcoderSuite_linux.tar.gz)
build_linux_docker.sh    Same build inside a manylinux container
linux/                   Linux packaging assets
  launch.sh              Launcher: checks the Qt/xcb prerequisites first
  install.sh             Desktop-entry installer
  icon.svg / NanoBarcoderSuite.desktop.in
```

## Building the executables

Both platforms build from the *same* sources; only the spec and the bundled
MAFFT binary differ (`_mafftfiles/disttbfast.exe` vs `_mafftfiles/disttbfast`).
Build each one on its own platform — PyInstaller does not cross-compile.

```bash
# Windows
pyinstaller NanoBarcoderSuite.spec          # -> dist/NanoBarcoderSuite/

# Linux
./build_linux.sh                       # -> dist/NanoBarcoderSuite_linux.tar.gz
```

The specs collect the whole `_utilities` package rather than listing panels one
by one, so a newly added panel cannot be silently left out of the bundle.


## Credits

- **Original software:** Amrita Srivathsan, V. Feng, D. Suárez, B. Emerson &
  R. Meier — *ONTbarcoder 2.0*.
- **NanoBarcoder Suite development:** Eduardo Tovar Luque — Instituto Humboldt, 2026.

## License

Licensed under the **GNU General Public License v3.0** — see [`LICENSE`](LICENSE).
As a derivative of ONTbarcoder 2.0, NanoBarcoder Suite keeps the upstream copyleft terms.

If you use this tool, please also cite the original ONTbarcoder paper
(Srivathsan et al. 2024, *Cladistics* 40: 192–203,
<https://doi.org/10.1111/cla.12566>).
