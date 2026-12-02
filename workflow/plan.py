#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0

from stepup.core.api import static
from stepup.report.api import compile_typst

static("slides.typ", "*.svg", "../ugentish/")
compile_typst("slides.typ", "slides.html")
compile_typst("slides.typ", "handout.pdf")
