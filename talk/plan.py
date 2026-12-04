#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0

from stepup.core.api import call, glob, static
from stepup.report.api import compile_typst

static(
    "slides.typ",
    "logo/",
    "../ugentish/",
    "static/",
    "../demo/",
    "../demo/plan.py",
)
call("./static/split-svg.py", "run", inp="static/goose.svg")
for path_json in glob("static/graph-*.json"):
    path_toml = path_json.removesuffix(".json") + ".toml"
    call("./static/draw-graph.py", "run", inp=[path_json, path_toml])
compile_typst("slides.typ", "slides.html", typst_args="--root ..")
compile_typst("slides.typ", "handout.pdf", typst_args="--root ..")
