#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0

from stepup.core.api import run, static
from stepup.report.api import compile_typst

static(
    "iris.csv",
    "plot_petals.py",
    "plot_sepals.py",
    "report.typ",
)
run("./plot_petals.py", inp="iris.csv", out="petals.svg")
run("./plot_sepals.py", inp="iris.csv", out="sepals.svg")
compile_typst("report.typ")
