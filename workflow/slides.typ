// SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
// SPDX-License-Identifier: CC-BY-4.0

#import "@preview/animo:0.2.0": *
#import "@ugentish/animo-ugentish:0.1.0": *

#show: animo-ugentish.with(
  short: "Rerun, Don't Redo",
  logos: grid(
    columns: (auto, auto, auto, 1fr),
    align: left + bottom,
    gutter: deck-margin,
    image("logo-ugent.svg"),
    image("logo-fwe.svg"),
    image("logo-cmm.svg"),
    [],
  ),
)

#title-slide(
  [
    Rerun, Don't Redo:\
    #text(size: 0.7em)[Executable Publications and Datasets with StepUp]
  ],
  subtitle: [Research Software Engineering day (4th edition)],
  authors: [Toon Verstraelen],
  note: [15 December 2026 -- Ghent, Belgium]
)

#slide()[
  Some text
]
