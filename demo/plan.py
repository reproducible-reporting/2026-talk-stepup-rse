#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0

from stepup.core.api import run, static
from stepup.report.api import compile_latex

static(
    "iris.csv",
    "plot_petals.py",
    "plot_sepals.py",
    "report.tex",
)
run("./plot_petals.py", inp="iris.csv", out="petals.pdf")
run("./plot_sepals.py", inp="iris.csv", out="sepals.pdf")
compile_latex("report.tex")
