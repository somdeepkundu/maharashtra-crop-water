#!/usr/bin/env bash
# Rebuild the LaTeX PDF and the Word version. Run from report/latex/.
set -e
latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex
cp report.pdf ../Maharashtra_irrigated_rainfed_report_LaTeX.pdf
python3 - <<'PY'
from pathlib import Path
md = Path('report_for_word.md').read_text()
sec = Path('generated/irrigated_section.md')
md = md.replace('<!-- IRRIGATED_SECTION -->', sec.read_text() if sec.exists() else '')
Path('/tmp/report_build.md').write_text(md)
PY
pandoc /tmp/report_build.md -o ../Maharashtra_irrigated_rainfed_report_LaTeX.docx --resource-path=.
latexmk -c
