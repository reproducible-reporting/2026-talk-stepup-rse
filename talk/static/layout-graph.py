#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0
"""Prepare the layout of the dependency and provenance graphs of a StepUp workflow.

The inputs are a JSON file written by export-graph.py
and a TOML file with settings that differ from the defaults in `Settings`, e.g. `seed = 2`.
This script writes the input for Graphviz dot and defines a step that runs dot.
Because it defines a step, it must itself be a planning step:

    call("static/layout-graph.py", "work", inp=[path_json, path_toml], planning=True)

By default, the layout is computed for the union of both edge sets,
so that draw-graph.py can draw both graphs with the same node positions,
and the two figures can be alternated on slides.
With `provenance = false`, only the dependency edges are used,
and draw-graph.py only draws the dependency graph.
Edges point upwards, from inputs and creators at the bottom to outputs and products at the top.
"""

import json
import math
import tomllib
from dataclasses import dataclass, fields

import networkx as nx
import numpy as np
from stepup.core.api import amend, run, shq
from stepup.core.call import driver
from stepup.core.path import Path

# The aspect ratio (height / width) of the figures drawn by draw-graph.py.
# Dot writes it to its output, from which draw-graph.py derives the height of the figure.
ASPECT_RATIO = 6.75 / 12


@dataclass(frozen=True)
class Settings:
    """Layout settings of one graph, all sizes in inches.

    All defaults can be overridden in the TOML file.
    """

    # Node diameter in the layout. The drawn nodes are scaled with the layout
    # to fill the figure, so their size depends on the size of the graph.
    node_diameter: float = 0.3
    # Minimal distance between nodes in the same rank and between ranks.
    nodesep: float = 0.08
    ranksep: float = 0.2
    # Dot puts all neighbors of a node with many edges in one rank, which makes the graph too wide.
    # Hence, the inputs and outputs of nodes with many of them are staggered over
    # ceil(sqrt(degree / stagger_degree)) levels, where degree is the number of inputs
    # or outputs of the node.
    # Each of these neighbors gets a level, in turn (restarting for every such node),
    # and its edge to or from that node gets a minimal length of one plus that level.
    # Set stagger_degree to 0 to disable staggering altogether.
    stagger_degree: float = 9.0
    # Dot is deterministic, but its layout depends on the order of the nodes and edges in its input.
    # A seed other than 0 shuffles this order, which gives a different layout.
    # Try a few seeds and keep the one with the nicest layout.
    seed: int = 0
    # Set to false to ignore the provenance edges, if only the dependency graph is shown.
    # Otherwise, dot reserves space for edges that are not visible in the dependency graph.
    provenance: bool = True

    @classmethod
    def from_toml(cls, path_toml: str) -> Settings:
        """Load the layout settings of one graph from a TOML file."""
        with open(path_toml, "rb") as fh:
            config = tomllib.load(fh)
        unknown = set(config) - {field.name for field in fields(cls)}
        if len(unknown) > 0:
            raise ValueError(f"Unknown settings in {path_toml}: {sorted(unknown)}")
        return cls(**config)


def work(inp: list[str], dest: str = "output"):
    """Write the input for dot and define a step that runs dot.

    The inputs are a JSON file with the graphs and a TOML file with layout settings.
    The output of dot is a JSON file in dest, which draw-graph.py takes as input.
    """
    path_json, path_toml = (Path(path) for path in inp)
    if not (path_json.endswith(".json") and path_toml.endswith(".toml")):
        raise ValueError(f"Expected a JSON file and a TOML file, got {inp}")
    settings = Settings.from_toml(path_toml)

    # Declare additional outputs
    path_dot = Path(dest) / f"{path_json.stem}-layout.dot"
    path_layout = Path(dest) / f"{path_json.stem}-layout.json"
    amend(out=path_dot)

    # Load the union of both graphs (or only the dependency graph) into a networkx datastructure,
    # with all nodes.
    with open(path_json) as fh:
        data = json.load(fh)
    graph = nx.empty_graph(len(data["nodes"]), nx.DiGraph)
    graph.add_edges_from(data["dependency"])
    if settings.provenance:
        graph.add_edges_from(data["provenance"])

    # Write the input for dot and let StepUp run dot in a separate step.
    # Unchanged settings give the same input for dot, in which case StepUp skips dot.
    with open(path_dot, "w") as fh:
        fh.write(format_dot(graph, settings))
    run(lambda inp, out: f"dot -Tjson0 -o {shq(out)} {shq(inp)}", inp=path_dot, out=path_layout)


def format_dot(graph: nx.DiGraph, settings: Settings) -> str:
    """Write a graph in the DOT language, for a layout with Graphviz dot.

    The neighbors of nodes with a large fan-in or fan-out are staggered over multiple ranks.
    The number of ranks grows with the square root of the fan-in or fan-out.
    Edges that would close a cycle do not constrain the ranks of the nodes.
    """
    # The graph flows upwards, from inputs and creators at the bottom to products at the top.
    # The ratio spreads the ranks (or the nodes in a rank) to match the aspect ratio of the figure.
    # The layout is only used for positions. Hence, nodes have no labels.
    # Edges have no arrowheads and are not clipped,
    # so their splines run from center to center, hidden behind the nodes drawn on top.
    minlens = stagger_edges(graph, settings.stagger_degree)
    node_order = list(graph)
    edge_order = list(graph.edges)
    if settings.seed != 0:
        rng = np.random.default_rng(settings.seed)
        node_order = [node_order[i] for i in rng.permutation(len(node_order))]
        edge_order = [edge_order[i] for i in rng.permutation(len(edge_order))]
    lines = [
        "digraph {",
        (
            f"graph [rankdir=BT, nodesep={settings.nodesep}, ranksep={settings.ranksep}, "
            f"ratio={ASPECT_RATIO:.4f}];"
        ),
        f'node [shape=circle, fixedsize=true, width={settings.node_diameter}, label=""];',
        "edge [arrowhead=none, headclip=false, tailclip=false];",
        *(f"{node};" for node in node_order),
        *(f"{a} -> {b} [minlen={minlens.get((a, b), 1)}];" for a, b in edge_order),
        "}",
    ]
    return "\n".join(lines) + "\n"


def stagger_edges(graph: nx.DiGraph, stagger_degree: float) -> dict[tuple[int, int], int]:
    """Determine minimal edge lengths to stagger the neighbors of high-degree nodes.

    Returns
    -------
    minlens
        The minimal length (in ranks) of every staggered edge, i.e. longer than one rank.
        An edge staggered for both of its ends gets the largest of the two lengths.
    """
    minlens = {}
    if stagger_degree <= 0:
        return minlens
    for node_edges in graph.in_edges, graph.out_edges:
        for node in graph:
            edges = list(node_edges(node))
            stagger = math.ceil(math.sqrt(len(edges) / stagger_degree))
            for i, edge in enumerate(edges):
                if i % stagger > 0:
                    minlens[edge] = max(minlens.get(edge, 1), 1 + i % stagger)
    return minlens


if __name__ == "__main__":
    driver()
