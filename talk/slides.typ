// SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
// SPDX-License-Identifier: CC-BY-4.0

#import "@preview/animo:0.2.0": *
#import "@preview/suiji:0.5.1": *
#import "@ugentish/animo-ugentish:0.1.0": *
#import "@preview/cetz:0.5.0"

#show: animo-ugentish.with(
  short: "Rerun, Don't Redo",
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
  subtitle: [Research Software Engineering day (4th edition)],
  authors: [
    #underline[Toon Verstraelen],
    Robbe Bohy,
    August Mortier
  ],
  note: [15 December 2026 -- Ghent, Belgium]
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
    = Game of the goose

    #tag("edition")[_The university edition_]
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
    = Game of the goose

    _Version 2_
  ]
  #place(dx: 4cm, image("static/goose2.svg"))
]

#slide[
  #align(center+horizon)[
    #text(size: 2em)[So,] \
    #text(size: 6em)[*what*] \
    #text(size: 2em)[should we be doing?]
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

#slide(
  animation: {
    import anim: *
    sub(reveal("2"))
    sub(reveal("3"))
    sub(reveal("4"))
  }
)[
  = What to do

  #let mynum(i) = {
    box(fill: ugc.blue, inset: 0.3em, text(fill: white, weight: "bold",  numbering("1.", i)))
    h(0.5em)
  }
  #let myhi(s) = {
    text(fill: ugt.blue, weight: "bold", s)
  }

  #align(center)[
    #v(1fr)

    #mynum(1) #myhi[Record] this workflow

    #v(1fr)

    #tag("2")[
      #mynum(2) Share and build the workflow #myhi[while authoring]
    ]

    #v(1fr)

    #tag("3")[
      #mynum(3) Publish the workflow #myhi[alongside the article]
    ]

    #v(1fr)

    #tag("4")[
      #mynum(4) Make the workflow #myhi[executable] and #myhi[reusable]
    ]

    #v(1fr)
  ]
]

#slide(
  animation: {
    import anim: *
    sub(reveal("2"))
    sub(reveal("3"))
    sub(reveal("4"))
  }
)[
  = What you gain

  #let mynum(i) = {
    box(fill: ugc.green, inset: 0.3em, text(fill: white, weight: "bold",  numbering("A.", i)))
    h(0.5em)
  }
  #let myhi(s) = {
    text(fill: ugt.green, weight: "bold", s)
  }

  #align(center)[
    #v(1fr)

    #mynum(1)
    #myhi[Single source of truth] \
    One shared workflow while authoring

    #v(1fr)

    #tag("2")[
      #mynum(2)
      #myhi[Transparency] \
      Each result is traceable
    ]

    #v(1fr)

    #tag("3")[
      #mynum(3)
      #myhi[Ready for deposit], anytime \
      The workflow breaks when data is missing
    ]

    #v(1fr)

    #tag("4")[
      #mynum(4)
      #myhi[Incremental development] \
      Fixing early mistakes is cheap
    ]

    #v(1fr)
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
  #align(center, tag("img", image("static/dataflow3.svg", height: 0.8*deck-height), wrap: box))
]

#slide[
  #align(center+horizon)[
    #text(size: 2em)[Sure, but] \
    #text(size: 6em)[*how*] \
    #text(size: 2em)[is this supposed to work?]
  ]
]

// Jupyter Slide

#let playbutton() = box(
  inset: (right: 2mm),
  polygon(fill: white, (0cm, 0cm), (0.5cm, 0.3cm), (0cm, 0.6cm)),
)

#let showjupy(nblock: 5, play: false) = {
  let rng = gen-rng-f(2)
  let height-cm = 0
  block(width: 100%, align(center, {
    box(stroke: 0.5mm, inset: 3mm, height: 20cm, grid(
      columns: 1,
      align: center + horizon,
      gutter: 3mm,
      ..for iblock in range(0, nblock) {
        let is-code = calc.rem(iblock, 2) == 0
        let cell_color = if is-code { ugc.brown } else { ugc.gray }
        (rng, height-cm) = uniform-f(rng, low: 1, high: 3)

        (
          rect(
            width: 10cm,
            height: height-cm * 1cm,
            fill: cell_color,
            if is-code [
              #if play { playbutton() }
              #text(size: 24pt, fill: white)[Code]
            ] else [
              #text(size: 24pt, fill: white)[Prose]
            ],
          ),
        )
      },
    ))
  }))
}

#slide(animation: {
  import anim: *
  sub(handout: true, replace("nb", showjupy(play: true)))
  sub(reveal("name"))
  sub(
    handout: true,
    hide("name"),
    replace("nb", showjupy(play: true)),
    reveal("overlay"),
    reveal("order"),
    reveal("order-box"),
  )
  sub(
    hide("order"),
    replace("nb", showjupy(nblock: 6, play: true)),
    hide("overlay"),
  )
  sub(replace("nb", showjupy(nblock: 7, play: true)))
  sub(
    replace("nb", showjupy(nblock: 8, play: true)),
    reveal("scope-box")
  )

  sub(
    reveal("reuse-box"),
    reveal("overlay"),
  )
  sub(reveal("git-box"))
  sub(reveal("marimo"))
})[
  = Jupyter notebooks

  #tag("nb", wrap: block, showjupy())
  #place(top+left, dx: 10cm, dy: 1cm,
    tag("overlay")[
      #rect(fill: white.transparentize(50%), width: 11cm, height: 20cm)
    ]
  )

  #place(top + left, dx: 25cm, dy: 5cm, tag("name")[
    *JupyterHub*
  ])
  #place(top + left, dx: 2cm, dy: 6.5cm, tag("name")[
    *Kaggle*
  ])
  #place(top + left, dx: 25cm, dy: 8cm, tag("name")[
    *Google Colab*
  ])
  #place(top + left, dx: 2cm, dy: 9.5cm, tag("name")[
    *GitHub*
  ])
  #place(top + left, dx: 25cm, dy: 11cm, tag("name")[
    ...
  ])

  #place(center + top, dy: 2.6cm, tag("order", cetz.canvas({
    import cetz.draw: *
    line(
      (-3, 3.5),
      (-3, 13.5),
      stroke: 3mm + ugc.red,
      mark: (pos: 0.5, end: ">", fill: ugc.red, width: 9mm, length: 9mm),
    )
    line(
      (3, 13),
      (3, 7),
      stroke: 3mm + ugc.red,
      mark: (pos: 0.5, end: ">", fill: ugc.red, width: 9mm, length: 9mm),
    )
  })))

  #place(top+left, dx: 0.5cm, dy: 2cm,
    tag("order-box", box(fill: ugl.red, inset: 1em, width: 9cm,
      align(center, text(fill: ugt.red)[
        *(1) Execution order* \
        not enforced
      ])
    ))
  )

  #place(top+left, dx: 0.5cm, dy: 7cm,
    tag("scope-box", box(fill: ugc.red, inset: 1em, width: 9cm,
      align(center, text(fill: white)[
        *(2) Limited scope:* \
        logic constrained \
        to one document
      ])
    ))
  )

  #place(top+left, dx: 21.5cm, dy: 2cm,
    tag("reuse-box", box(fill: ugl.red, inset: 1em, width: 9cm,
      align(center, text(fill: ugt.red)[
        *(3) Limited reuse:* \
        mainly copy-paste
      ])
    ))
  )

  #place(top+left, dx: 21.5cm, dy: 7cm,
    tag("git-box", box(fill: ugl.red, inset: 1em, width: 9cm,
      align(center, text(fill: ugt.red)[
        *(4) Impractical version control*
        due to JSON format
      ])
    ))
  )

  #place(top+left, dx: 0.5cm, dy: 13cm,
    tag("marimo", box(fill: ugl.green, stroke: ugc.green + 1mm, inset: 1em, width: 30cm,
      align(center, text(fill: black)[
        *Notable improvement:*
        marimo notebooks (fixes 1, 3 & 4)
      ])
    ))
  )
]

#slide(animation: {
  import anim: *
  sub(reveal("util"))
  sub(reveal("infra"))
  sub(reveal("dep"))
})[
  = Shopping list
  #v(1em)
  #let details(it) = {text(fill: luma(60%), it)}
  #grid(
    columns: (auto, auto),
    gutter: deck-margin,
    tag("util", box(stroke: ugc.purple+1mm, width: 100%, height: 13.5cm, inset: 1em)[
      == Utilities
      #v(0.5em)

      #list(
        marker: square(stroke: 0.5mm, height: 0.8em, inset: 0em)[✔],
        tight: false,
        [Document #underline[typesetting]],
        [
          #underline[Computational environment:] \
          #details[scripts, simulations, data analysis, ...]
        ],
        [
          #underline[Data exchange:]
          #details[archival, remote storage, repositories, ...]
        ],
        [
          #underline[Auxiliaries:]
          #details[file conversion, bibliography database, ...]
        ],
      )
    ]),
    tag("infra", box(stroke: ugc.brown+1mm, width: 100%, height: 13.5cm, inset: 1em)[
      == Infrastructure
      #v(0.5em)
      #place(top+left, dx: -0.4cm, dy: 3cm,
        tag("dep", rect(fill: ugc.yellow.transparentize(50%), width: 12cm, height: 2.5cm))
      )
      #list(
        marker: square(stroke: 0.5mm, height: 0.8em, inset: 0em)[✔],
        tight: false,
        [
          #underline[Version control:]
          Git
        ],
        [
          #underline[Dependency tracking:] \
          #details[fix order, parallel execution]
        ],
      )
    ]),
  )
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
      grid.cell(fill: ugc.green)[Snakemake],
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
        grid.cell(fill: ugc.pink)[Tup],
        grid.cell(fill: ugc.brown)[Ninja],
        grid.cell(fill: ugc.purple)[Bazel],
        grid.cell(fill: ugc.red)[Buck2],
        grid.cell(fill: ugc.green)[Pants],
        grid.cell(fill: ugc.teal)[BuildXL],
        grid.cell(fill: ugl.gray)[...],
      )
    ])
  ]
]

#slide(animation: {
  import anim: *
  sub(reveal("build-graph"))
  sub(reveal("exec"))
  sub(handout: true,reveal("build-exec"))
  sub(hide("exec"), reveal("flex"))
  sub(handout: true, reveal("build-flex"))
  sub(hide("flex"), reveal("gap"))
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
    grid(
      columns: (1fr, 2cm, 1fr),
      align: center + horizon,
      row-gutter: 1.5cm,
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
  #place(tag("exec", sidebyside(
    [*Execution mode*],
    [
      #text(fill: ugc.gray)[(more)]
      #text(fill: ugc.red, weight: "bold")[Single-shot]

      Changes? \ $=>$ Rerun entire workflow.
    ],
    tag("build-exec")[
      #text(fill: ugc.gray)[(more)]
      #text(fill: ugc.green, weight: "bold")[Incremental]

      Changes? \ $=>$ Rerun only affected steps.
    ],
  )))

  #place(tag("flex", sidebyside(
    [*Flexibility*],
    [
      #text(fill: ugc.gray)[(more)]
      #text(fill: ugc.green, weight: "bold")[Dynamic]

      Workflow determined on the fly, \
      based on earlier results
    ],
    tag("build-flex")[
      #text(fill: ugc.gray)[(more)]
      #text(fill: ugc.red, weight: "bold")[Static]

      Workflow determined a priori, \
      then executed as a whole
    ],
  )))

  #place[
    #set text(size: 36pt)
    #set par(leading: 1.2em)
    #set align(center)
    #tag("gap", wrap: block)[
      The gap =
      #text(fill: ugc.green)[*dynamic*]
      \+
      #text(fill: ugc.teal)[*incremental*]
    ]
    #tag("why", wrap: block)[
      Publication workflow =
      #text(fill: ugc.green)[*emergent*]
      \+
      #text(fill: ugc.teal)[*iterative*]
    ]
    #tag("stepup", wrap: block)[
      *StepUp fills this gap*
    ]
  ]
]

#slide[
  #align(center+horizon)[
    #text(size: 2em)[Talk is cheap. \ Show me the] \
    #text(size: 6em)[*demo*.]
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
  #place(top+left, dy: 1cm, image("output/graph-slides-dep.svg", width: 100%))
  *Dependency graph* of these slides
]

#slide[
  #place(top+left, dy: 1cm, image("output/graph-slides-prov.svg", width: 100%))
  *Provenance graph* of these slides
]

#slide[
  #v(0.5cm)
  #image("output/graph-macebench-dep.svg", width: 100%)
  #place(top+left)[*Dependency graph* of a Tier-1 application benchmark]
]

#slide[
  #v(0.5cm)
  #image("output/graph-macebench-prov.svg", width: 100%)
  #place(top+left)[*Provenance graph* of a Tier-1 application benchmark]
]

#slide[
  #v(0.5cm)
  #image("output/graph-acid-dep.svg", width: 100%)
  #place(top+left)[*Dependency graph* of the ACID dataset]
]

#slide[
  #v(0.5cm)
  #image("output/graph-acid-prov.svg", width: 100%)
  #place(top+left)[*Provenance graph* of the ACID dataset]
]

#slide[
  = Recent article

  G. Toraman, D. Fauconnier, T. Verstraelen \
  J. Chem. Theory Comput. 2026, 22 (15), 7496–7511, \
  https://doi.org/10.1021/acs.jctc.6c00506

  - `plan.py` $~$ 200 lines

    - 641 files

    - 232 steps

  - Outside StepUp: molecular dynamics simulations (many CPU years)
]

#slide[
  #image("output/graph-paper-dep.svg", width: 100%)
  #place(top+left)[*Dependency graph* of the article]
]

#slide[
  #image("output/graph-paper-prov.svg", width: 100%)
  #place(top+left)[*Provenance graph* of the article]
]

#slide(animation: {
  import anim: *
  sub(reveal("cont"), pan(dy: 0.5cm))
  sub(reveal("record"), pan(dy: 1cm))
  sub(reveal("stepup"), pan(dy: 1.5cm))
})[
  #set align(center)

  #v(5cm)
  = Summary

  #set text(size: 32pt)

  #v(1.5cm)
  #tag("cont")[Continuous data management]

  #v(1cm)
  #tag("record")[Record the workflow]

  #v(1cm)
  #tag("stepup")[StepUp]
]
