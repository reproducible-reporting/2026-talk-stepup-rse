// SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
// SPDX-License-Identifier: CC-BY-4.0

#import "@preview/animo:0.2.0": *
#import "@preview/suiji:0.5.1": *
#import "@ugentish/animo-ugentish:0.1.0": *
#import "@preview/cetz:0.5.0"
#import "@preview/zebra:0.1.0": qrcode

#show: animo-ugentish.with(
  short: "StepUp: Rerun, Don't Redo",
  logos: grid(
    columns: (auto, auto, auto, 1fr),
    align: left + bottom,
    gutter: deck-margin,
    image("logo/ugent.svg"),
    image("logo/fwe.svg"),
    image("logo/cmm.svg"),
    [],
  ),
)

#title-slide(
  [
    Rerun, Don't Redo:\
    #text(size: 0.7em)[Executable Publications and Datasets with StepUp]
  ],
  subtitle: [
    Research Software Engineering day (4th edition) \
    15 December 2026 -- Ghent, Belgium
  ],
  authors: [
    #underline[Toon Verstraelen] #super[⬣]#h(0.2cm)
    Robbe Bohy #super[⬣]#h(0.2cm)
    August Rogier #super[*+*]#h(0.2cm)
    Simon De Cock #super[⬣]#h(0.2cm)
    Kendrick Di Piro #super[⬣]#h(0.2cm)
    Jelle Vekeman #super[*+*]#h(0.2cm)

    #super[⬣] Center for Molecular Modeling (CMM), Ghent University \
    #super[*+*] Modelling and Simulation in Chemistry (MOSAIC), University of Antwerp
  ],
  note: []
)

#let goose-layers = (
  "experiment",
  "log",
  "manuscript",
  "submission",
  "wait",
  "referees",
  "resubmission",
  "back",
  "accepted",
  "archive",
)

#slide(
  animation: {
    import anim: *
    sub(reveal("edition"))
    for layer in goose-layers {
      sub(reveal(layer))
    }
  }
)[
  #place[
    = Game of the Goose

    #tag("edition")[_The University Edition_]
  ]
  #place(dx: 11cm)[
    #place(image("output/goose-board.svg", height: 16cm))
    #for layer in goose-layers {
      place(tag(layer, image("output/goose-" + layer + ".svg", height: 16cm)))
    }
  ]
]

#slide(
  animation: {
    import anim: *
    sub(reveal("alt"))
  }
)[
  #v(0.5fr)
  #text(size: 1.5em, weight: "bold")[
    When does data become a chore?
  ]

  - Management #underline[after] the fact

  - #underline[Competition] with "other" goals

  #v(1fr)
  #tag("alt", align(right, box(inset: (right: 1cm), align(left)[
    #text(size: 1.5em, weight: "bold")[
      Can we do better?
    ]

    - Embed #underline[throughout] the process

    - #underline[Support] your "other" goals
  ])))
  #v(1fr)
]

#slide[
  #place[
    = Game of the Goose

    _Version 2_
  ]
  #place(dx: 4cm, image("static/goose2.svg"))
]

#slide(background: ink, numbered: false)[
  #set text(fill: white, size: 2em)
  #align(center+horizon)[
    So, \
    #text(size: 3em)[*what*] \
    should we be doing?
  ]
]

#slide(
  animation: {
    import anim: *
    init(handout: true)
    sub(replace("img", image("static/dataflow2.svg", height: 0.8*deck-height)))
  }
)[
  = Publication workflow
  #align(center, tag("img", image("static/dataflow1.svg", height: 0.8*deck-height), wrap: box))
]

#let numpan(num, uc, lc, content) = {
  box(width: 12cm, height: 6cm, radius: 1cm, fill: lc)[
    #place(top+center, dy: 0.6cm, text(fill: white, weight: "bold", size: 2em, num))
    #show strong: set text(fill: uc)
    #place(center + horizon, dy: 0.2cm, content)
  ]
}

#slide(
  animation: {
    import anim: *
    sub(reveal("2"))
    sub(reveal("3"))
    sub(reveal("4"))
  }
)[
  = What to do?
  #place(center+horizon, dy: 0.5cm, grid(
    columns: (auto, auto),
    gutter: 1cm,
    numpan("1", ugc.blue, ugl.blue)[
      *Record* this workflow
    ],
    tag("2", numpan("2", ugc.blue, ugl.blue)[
      Make the workflow \
      *executable* and *reusable*
    ]),
    tag("3", numpan("3", ugc.blue, ugl.blue)[
      Share and build the \
      workflow *while authoring*
    ]),
    tag("4", numpan("4", ugc.blue, ugl.blue)[
      Publish the workflow \
      *alongside the article*
    ]),
  ))
]

#slide(
  animation: {
    import anim: *
    sub(reveal("b"))
    sub(reveal("c"))
    sub(reveal("d"))
  }
)[
  = What do you gain?
  #place(center+horizon, dy: 0.5cm, grid(
    columns: (auto, auto),
    gutter: 1cm,
    numpan("A", ugc.green, ugl.green)[
      *Single* source of truth
    ],
    tag("b", numpan("B", ugc.green, ugl.green)[
      *Transparency* \
      Each result is traceable
    ]),
    tag("c", numpan("C", ugc.green, ugl.green)[
      *Ready for deposit*, anytime
    ]),
    tag("d", numpan("D", ugc.green, ugl.green)[
      *Incremental* development
    ]),
  ))
]

#slide(
  animation: {
    import anim: *
    init(handout: true)
    sub(replace("img", image("static/dataflow4.svg", height: 0.8*deck-height)))
  }
)[
  = Incremental development
  #align(center, tag("img", image("static/dataflow3.svg", height: 0.8*deck-height), wrap: box))
]

#slide(background: ink, numbered: false)[
  #set text(size: 2em, fill: white)
  #align(center+horizon)[
    Sure, but \
    #text(size: 3em)[*how*] \
    is this supposed to work?
  ]
]

#slide(
  background: image("static/toolbox.svg"),
  animation: {
    import anim: *
    sub(reveal("data"))
    sub(reveal("plot"))
    sub(reveal("auth"), handout: true)
    sub(reveal("part", delay: 0.2), hide("data"), hide("plot"), hide("auth"))
    sub(reveal("exch"))
  }
)[
  #place(center + horizon, dy: 2.5cm)[
    #tag("data")[
      *Data analysis:* Jupyter notebooks or scripts (R, Python, ...), Excel, ...
    ]

    #tag("plot")[
      *Visualization:* matplotlib, Blender, Excel, Illustrator, Inkscape, ...
    ]

    #tag("auth")[
      *Authoring:* LaTeX, Word, LibreOffice, Typst, ...

      ...
    ]
  ]

  #place(center + horizon, dy: 2.5cm)[
    #set text(size: 1.3em)
    #set par(leading: 1.0em)
    #grid(
      columns: (1fr, 1fr),
      gutter: 1cm,
      tag("part")[
        Each tool \
        #text(fill: ugc.red)[*_is part of_*] \
        the workflow.
      ],
      tag("exch")[
         Data flow, \
         #text(fill: ugc.red)[*_i.e. the arrows_,*] \
         is often manual.
      ]
    )
  ]
]

#slide(animation: {
  import anim: *
  sub(reveal("build"))
})[
  = Workflow tools
  #v(0.5em)

  #align(center, block(width: 24cm)[
    #set text(fill: white)
    #grid(
      columns: (1fr, 1fr, 1fr, 1fr),
      align: center + horizon,
      inset: 0.75cm,
      gutter: 0.75cm,
      grid.cell(fill: ugc.green)[Galaxy],
      grid.cell(fill: ugc.purple)[Nextflow],
      grid.cell(fill: ugc.teal)[Airflow],
      grid.cell(fill: ugc.blue)[CWL],
      grid.cell(fill: ugc.brown)[Parsl],
      grid.cell(fill: ugc.pink)[Scoop],
      grid.cell(fill: ugc.red)[Joblib],
      grid.cell(fill: ugl.gray)[...],
    )
  ])

  #tag("build")[
    = Build tools
    #v(0.5em)

    #align(center, block(width: 24cm)[
      #set text(fill: white)
      #grid(
        columns: (1fr, 1fr, 1fr, 1fr),
        align: center + horizon,
        inset: 0.75cm,
        gutter: 0.75cm,
        grid.cell(fill: ugc.blue)[Make],
        grid.cell(fill: ugc.green)[Snakemake],
        grid.cell(fill: ugc.pink)[Tup],
        grid.cell(fill: ugc.brown)[Ninja],
        grid.cell(fill: ugc.purple)[Bazel],
        grid.cell(fill: ugc.red)[Shake],
        grid.cell(fill: ugc.teal)[redo],
        grid.cell(fill: ugl.gray)[...],
      )
    ])
  ]
]

#slide(animation: {
  import anim: *
  sub(reveal("build-graph"))

  sub(reveal("flex"))
  sub(handout: true,reveal("build-flex"))
  sub(hide("flex"), reveal("exec"))
  sub(handout: true, reveal("build-exec"))
  sub(hide("exec"), reveal("gap"))

  sub(reveal("why"))
  sub(reveal("stepup"))
})[
  #grid(
    columns: (1fr, 0cm, 1fr),
    align: center + horizon,
    [= Workflow tool],
    tag("build-graph", text(fill: ugc.gray)[versus]),
    tag("build-graph")[= Build tool]
  )

  #grid(
    columns: (1fr, 0cm, 1fr),
    align: center + horizon,
    image("static/tool-workflow.svg"),
    tag("build-graph", line(start: (0cm, 0cm), end: (0cm, 6cm))),
    tag("build-graph", image("static/tool-build.svg")),
  )

  #let sidebyside(category, left, right) = {
    set text(size: 1.1em)
    grid(
      columns: (1fr, 2cm, 1fr),
      align: center + horizon,
      row-gutter: 1.0cm,
      grid.cell(colspan: 3)[
        #box(height: 0.6em, line(length: 3cm))
        #h(0.5em)
        #category
        #h(0.5em)
        #box(height: 0.6em, line(length: 3cm))
      ],
      left,
      line(start: (0cm, 0cm), end: (0cm, 3cm)),
      right,
    )
  }

  #v(2em)
  #place(tag("flex", sidebyside(
    [*Flexibility*],
    [
      #text(fill: ugc.gray)[(more)]
      #text(fill: ugc.green, weight: "bold")[Dynamic]

      Determined on the fly
    ],
    tag("build-flex")[
      #text(fill: ugc.gray)[(more)]
      #text(fill: ugc.red, weight: "bold")[Static]

      Generated upfront
    ],
  )))

  #place(tag("exec", sidebyside(
    [*Execution*],
    [
      #text(fill: ugc.gray)[(more)]
      #text(fill: ugc.brown, weight: "bold")[Single-shot]

      Changes? \ $=>$ Rerun entire workflow.
    ],
    tag("build-exec")[
      #text(fill: ugc.gray)[(more)]
      #text(fill: ugc.teal, weight: "bold")[Incremental]

      Changes? \ $=>$ Rerun only affected steps.
    ],
  )))

  #place[
    #set text(size: 36pt)
    #set par(leading: 1.2em)
    #set align(center)
    #grid(
      columns: (1fr, auto, 1fr),
      row-gutter: 1cm,
      column-gutter: 0.5cm,
      align: (right, center, left),
      tag("gap")[The gap],
      tag("gap")[=],
      tag("gap")[
        #text(fill: ugc.green)[*Dynamic*]
        \+
        #text(fill: ugc.teal)[*Incremental*]
      ],
      tag("why")[Publication workflow],
      tag("why")[=],
      tag("why")[
        #text(fill: ugc.green)[*Emergent*]
        \+
        #text(fill: ugc.teal)[*Iterative*]
      ],
      grid.cell(colspan: 3, align: center, tag("stepup")[
        *StepUp fills this gap*
      ])
    )
  ]
]

#slide(background: ink, numbered: false)[
  #set text(size: 2em, fill: white)
  #align(center+horizon)[
    Talk is cheap. \
    Show me the \
    #text(size: 3em)[*demo*.]
  ]
]

#slide[
  = Iris demo: `plan.py`

  #raw(
    read("../demo/plan.py").split("\n").slice(4).join("\n"),
    lang: "python",
    block: true,
  )

  Run the workflow with `stepup build` or `sb`.
]

#slide[
  #place(top+left, dy: 1cm, image("output/graph-demo-dep.svg"))
  *Dependency graph* of the Iris demo
]

#slide[
  #place(top+left, dy: 1cm, image("output/graph-demo-prov.svg"))
  *Provenance graph* of the Iris demo
]

#slide[
  #v(0.5cm)
  #image("output/graph-slides-dep.svg", width: 100%)
  #place(top+left)[*Dependency graph* of these slides]
]

#slide[
  #v(0.5cm)
  #image("output/graph-slides-prov.svg", width: 100%)
  #place(top+left)[*Provenance graph* of these slides]
]

#slide[
  #v(0.5cm)
  #image("output/graph-macebench-dep.svg", width: 100%)
  #place(top+left)[*Dependency graph* of a Tier-1 application benchmark]
]

/*
#slide[
  #v(0.5cm)
  #image("output/graph-macebench-prov.svg", width: 100%)
  #place(top+left)[*Provenance graph* of a Tier-1 application benchmark]
]
*/

#slide[
  #v(0.5cm)
  #image("output/graph-acid-dep.svg", width: 100%)
  #place(top+left)[*Dependency graph* of the ACID dataset]
]

/*
#slide[
  #v(0.5cm)
  #image("output/graph-acid-prov.svg", width: 100%)
  #place(top+left)[*Provenance graph* of the ACID dataset]
]
*/

#slide[
  = Recent article

  G. Toraman, D. Fauconnier, T. Verstraelen \
  _J. Chem. Theory Comput._ *2026*, 22 (15), 7496–7511, \
  https://doi.org/10.1021/acs.jctc.6c00506

  #v(1em)

  - `plan.py` $~$ 200 lines

  - 641 files

  - 232 steps

  - Outside StepUp: molecular dynamics simulations (many CPU years)
]

#slide[
  #image("output/graph-paper-dep.svg", width: 100%)
  #place(top+left)[*Dependency graph* of the article]
]

/*
#slide[
  #image("output/graph-paper-prov.svg", width: 100%)
  #place(top+left)[*Provenance graph* of the article]
]
*/

#let dark = luma(50%)

#slide(
  background: ink,
  numbered: false,
  animation: {
    import anim: *
    sub(
      hide("summary"),
      reveal("cont"), pan(dy: 2.5cm)
    )
    sub(reveal("record"), pan(dy: 3cm))
    sub(reveal("stepup"), pan(dy: 3.5cm))
    sub(
      reveal("qr"),
      apply("summary", text.with(fill: dark)),
      apply("cont", text.with(fill: dark)),
      apply("record", text.with(fill: dark)),
      apply("stepup", text.with(fill: dark)),
    )
  }
)[
  #set align(center)
  #set text(fill: white)

  #let qrlink(url) = link(url, qrcode(url, fill: white, width: 5em))

  #place(bottom+center, dy: 6.5cm, tag("qr", grid(
    columns: (8em, 1fr, 8em),
    gutter: 1em,
    align: center,
    [
      #qrlink("https://reproducible-reporting.github.io/stepup-core/")

      Documentation
    ],
    [],
    [
      #qrlink("https://github.com/reproducible-reporting/2026-talk-stepup-rse")

      Slides on GitHub
    ],
  )))
  #[
    #v(2em)
    #set text(size: 1.7em)

    #v(2em)
    #text(size: 2em, tag("summary")[*Summary*])

    #tag("cont")[Continuous data management]

    #tag("record")[Record your workflow]

    #tag("stepup")[StepUp]
  ]
]
