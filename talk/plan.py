#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0

from stepup.core.api import call, glob, run, static
from stepup.core.path import Path
from stepup.report.api import compile_typst

static(
    "slides.typ",
    "logo/",
    "../ugentish/",
    "static/",
    "../demo/",
)
call("static/split-svg.py", "run", inp="static/goose.svg")
paths_json = list(glob("static/graph-*.json"))
run(
    (lambda inp, out: f"static/export-graph.py {inp[0]} {out[0]}"),
    inp="../demo/.stepup/graph.db",
    out="output/graph-demo.json",
)
paths_json.append(Path("output/graph-demo.json"))
for path_json in paths_json:
    path_toml = f"static/{path_json.stem}.toml"
    call("static/draw-graph.py", "run", inp=[path_json, path_toml])
compile_typst("slides.typ", "slides.html", path_root="../")
compile_typst("slides.typ", "handout.pdf", path_root="../")
