#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0
"""Draw the dependency and provenance graphs of a StepUp workflow with shared node positions.

The inputs are a JSON file written by exportgraph.py (in the root of this repository)
and a TOML file with settings that differ from the defaults in `Settings`,
e.g. `node_diameter = 0.4` or `highlight = ["report.pdf", {node = "./plan.py", side = "left"}]`.
The colors are taken from the matplotlibrc of UGentish, which must be set with MATPLOTLIBRC.
Both graphs use the same layout, computed by Graphviz dot
for the union of both edge sets, so that the two figures can be alternated on slides.
Edges point upwards, from inputs and creators at the bottom to outputs and products at the top.
"""

import json
import math
import subprocess
import tomllib
from dataclasses import dataclass, fields, replace
from difflib import get_close_matches

import matplotlib.path as mpath
import networkx as nx
import numpy as np
from matplotlib import patheffects
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch, PathPatch
from stepup.core.api import amend, getenv
from stepup.core.call import driver
from stepup.core.path import Path

# Node classes in the exported JSON, plus terminal_output, which is derived here:
# a built file that is not used as input by any step.
# The colors refer to the color cycle of UGentish, in which the palette has the following order:
# C0 blue, C1 red, C2 green, C3 purple, C4 brown, C5 teal, C6 pink, C7 gray, C8 orange, C9 yellow.
COLORS = {
    "static_file": "C8",
    "built_file": "C9",
    "terminal_output": "C9",
    "step": "C0",
    "root": "C7",
    "static_tree": "C1",
}
# Node classes that are only drawn in the provenance graph.
PROV_ONLY = {"root", "static_tree"}

TERMINAL_OUTLINE_COLOR = "black"
FIGSIZE = (12, 6.75)
# Margin around the graph, in points.
MARGIN = 6.0

# For every side of a node: the direction of the text offset and the alignment of the text.
SIDES = {
    "right": ((1, 0), "left", "center"),
    "left": ((-1, 0), "right", "center"),
    "above": ((0, 1), "center", "bottom"),
    "below": ((0, -1), "center", "top"),
}


@dataclass(frozen=True)
class Highlight:
    """A node drawn with a text label, and with a larger marker if highlight_diameter > 0.

    In the TOML file, a highlight is given as the label of the node,
    or as a table with the fields below, e.g. `{node = "./plan.py", text = "plan", side = "left"}`.
    """

    # The label of the node in the exported JSON: a file name or a step command.
    node: str
    # The text shown next to the node. If empty, the file name without its directory
    # or the command of the step without its working directory comment is used.
    text: str = ""
    # The side of the node on which the text is shown.
    side: str = "right"

    def __post_init__(self):
        if self.side not in SIDES:
            raise ValueError(f"Highlight side must be one of {list(SIDES)}, got {self.side!r}")


@dataclass(frozen=True)
class Settings:
    """Settings of one graph. All defaults can be overridden in the TOML file.

    Sizes in inches affect the layout. Sizes in points only affect the drawing.
    """

    # Layout
    # ------
    # Node diameter in the layout, in inches. The drawn nodes are scaled with the layout
    # to fill the figure, so their size depends on the size of the graph.
    node_diameter: float = 0.3
    # Minimal distance between nodes in the same rank and between ranks, in inches.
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

    # Drawing, sizes in points
    # ------------------------
    # Nodes smaller than this diameter in the scaled layout are enlarged.
    # This keeps the nodes of large graphs visible, even if they overlap with their neighbors.
    min_node_diameter: float = 0.0
    terminal_outline_width: float = 2.0
    # The color is a Matplotlib color, e.g. a gray level such as "0.7".
    # Translucent edges (alpha < 1) show overlapping edges as darker areas.
    edge_color: str = "0.7"
    edge_width: float = 1.0
    edge_alpha: float = 1.0
    # Size of the arrowheads, 0 to omit them, e.g. in large graphs where they hide the nodes.
    # Edges always point upwards, so the arrowheads are not essential.
    arrow_size: float = 12.0
    # Highlighted nodes, drawn on top of the others, with a text label.
    # The marker of highlighted nodes is at least as large as the other nodes.
    # With highlight_diameter = 0, highlighted nodes only get a text label.
    highlight: tuple[Highlight, ...] = ()
    highlight_diameter: float = 8.0
    highlight_outline_width: float = 1.2
    highlight_fontsize: float = 11.0

    @classmethod
    def from_toml(cls, path_toml: str) -> Settings:
        """Load the settings of one graph from a TOML file."""
        with open(path_toml, "rb") as fh:
            config = tomllib.load(fh)
        unknown = set(config) - {field.name for field in fields(cls)}
        if len(unknown) > 0:
            raise ValueError(f"Unknown settings in {path_toml}: {sorted(unknown)}")
        # Highlights are given as node labels or as tables with the fields of Highlight.
        config["highlight"] = tuple(
            Highlight(node=item) if isinstance(item, str) else Highlight(**item)
            for item in config.get("highlight", ())
        )
        return cls(**config)

    @property
    def edge_style(self) -> dict:
        """Keyword arguments shared by the patches of the edges and the arrowheads."""
        return {
            "linewidth": self.edge_width,
            "color": self.edge_color,
            "alpha": self.edge_alpha,
            "zorder": 1,
        }


def run(inp: list[str], dest: str = "output"):
    """Draw the dependency and provenance graphs.

    The inputs are a JSON file with the graphs and a TOML file with settings.
    """
    path_json, path_toml = (Path(path) for path in inp)
    if not (path_json.endswith(".json") and path_toml.endswith(".toml")):
        raise ValueError(f"Expected a JSON file and a TOML file, got {inp}")
    settings = Settings.from_toml(path_toml)

    # Matplotlib loads this file when it is imported.
    # Without a check, it would silently fall back to its defaults if the file is missing.
    path_rc = getenv("MATPLOTLIBRC", path=True).relpath()
    if not path_rc.is_file():
        raise RuntimeError(
            "MATPLOTLIBRC must point to the matplotlibrc of UGentish. "
            "It is generated by running `stepup build` in the UGentish repository."
        )

    # Declare additional dependencies
    path_dep = Path(dest) / f"{path_json.stem}-dep.svg"
    path_prov = Path(dest) / f"{path_json.stem}-prov.svg"
    amend(inp=path_rc, out=[path_dep, path_prov])

    # Load the graphs into networkx datastructures, both with all nodes.
    with open(path_json) as fh:
        data = json.load(fh)
    dep, prov = (nx.empty_graph(len(data["nodes"]), nx.DiGraph) for _ in range(2))
    dep.add_edges_from(data["dependency"])
    prov.add_edges_from(data["provenance"])

    # Classify nodes
    classes = [
        "terminal_output"
        if node["class"] == "built_file" and dep.out_degree(i) == 0
        else node["class"]
        for i, node in enumerate(data["nodes"])
    ]
    labels = [node["label"] for node in data["nodes"]]

    # Determine the style of the nodes
    highlights = find_highlights(settings.highlight, labels, classes)

    # Use dot from graphviz to lay out the union of both graphs and then draw them with matplotlib.
    # Isolated nodes of the provenance-only classes are left out of the dependency graph.
    layout = dot_layout(nx.compose(dep, prov), settings)
    dep.remove_nodes_from([i for i in dep if classes[i] in PROV_ONLY and dep.degree(i) == 0])
    draw(dep, classes, highlights, layout, settings, path_dep)
    draw(prov, classes, highlights, layout, settings, path_prov)


def find_highlights(
    highlight: tuple[Highlight, ...], labels: list[str], classes: list[str]
) -> dict[int, Highlight]:
    """Find the nodes to highlight and fill in the default texts.

    Returns
    -------
    highlights
        For every highlighted node, its index and the highlight with a non-empty text.
    """
    indexes = {label: i for i, label in enumerate(labels)}
    highlights = {}
    for item in highlight:
        i = indexes.get(item.node)
        if i is None:
            hint = get_close_matches(item.node, labels, n=3, cutoff=0.5)
            raise ValueError(f"Node to highlight not found: {item.node!r}. Close matches: {hint}")
        text = item.text
        if text == "":
            if classes[i] == "step":
                text = item.node.partition("  # wd=")[0]
            else:
                text = item.node.rstrip("/").rpartition("/")[2]
        highlights[i] = replace(item, text=text)
    return highlights


def dot_layout(graph: nx.DiGraph, settings: Settings) -> tuple[dict, dict, tuple]:
    """Compute node positions and edge routes with Graphviz dot.

    The neighbors of nodes with a large fan-in or fan-out are staggered over multiple ranks.
    The number of ranks grows with the square root of the fan-in or fan-out.
    Edges that would close a cycle do not constrain the ranks of the nodes.

    Returns
    -------
    pos
        The position of every node, in points.
    routes
        For every edge, the control points of a piecewise cubic Bézier curve,
        from the center of the source to that of the sink, in points.
    bbox
        The bounding box of the layout, (x0, y0, x1, y1), in points.
    """
    # The graph flows upwards, from inputs and creators at the bottom to products at the top.
    # The ratio spreads the ranks (or the nodes in a rank) to match the aspect ratio of the figure.
    # The layout is only used for positions. Hence, nodes have no labels.
    # Edges have no arrowheads and are not clipped,
    # so their splines run from center to center, hidden behind the nodes drawn on top.
    minlens = stagger_edges(graph, settings.stagger_degree)
    lines = [
        "digraph {",
        (
            f"graph [rankdir=BT, nodesep={settings.nodesep}, ranksep={settings.ranksep}, "
            f"ratio={FIGSIZE[1] / FIGSIZE[0]:.4f}];"
        ),
        f'node [shape=circle, fixedsize=true, width={settings.node_diameter}, label=""];',
        "edge [arrowhead=none, headclip=false, tailclip=false];",
        *(f"{node};" for node in graph),
        *(f"{a} -> {b} [minlen={minlens.get((a, b), 1)}];" for a, b in graph.edges),
        "}",
    ]
    result = subprocess.run(
        ["dot", "-Tjson0"], input="\n".join(lines), stdout=subprocess.PIPE, text=True, check=True
    )
    laid_out = json.loads(result.stdout)

    # Edges refer to their nodes by their index in the list of objects.
    nodes = [int(obj["name"]) for obj in laid_out["objects"]]
    pos = {
        node: parse_points(obj["pos"])[0]
        for node, obj in zip(nodes, laid_out["objects"], strict=True)
    }
    routes = {
        (nodes[edge["tail"]], nodes[edge["head"]]): parse_points(edge["pos"])
        for edge in laid_out.get("edges", [])
    }
    bbox = tuple(float(word) for word in laid_out["bb"].split(","))
    return pos, routes, bbox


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


def parse_points(text: str) -> list[tuple[float, float]]:
    """Parse a pos attribute of Graphviz into a list of points."""
    return [tuple(float(coord) for coord in word.split(",")) for word in text.split()]


def draw(
    graph: nx.DiGraph,
    classes: list[str],
    highlights: dict[int, Highlight],
    layout: tuple[dict, dict, tuple],
    settings: Settings,
    path_svg: str,
):
    """Draw one graph, with fixed axes limits, so that all figures share node positions."""
    pos, routes, bbox = layout
    # The axes are placed manually, so the constrained layout from matplotlibrc is disabled.
    fig = Figure(figsize=FIGSIZE, layout="none")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_axis_off()
    scale = fit_axes(ax, bbox)
    # Node radius in the figure, in points.
    radius = 0.5 * max(settings.node_diameter * 72 * scale, settings.min_node_diameter)

    for source, sink in graph.edges:
        points = routes[source, sink]
        codes = [mpath.Path.MOVETO] + [mpath.Path.CURVE4] * (len(points) - 1)
        path = mpath.Path(points, codes)
        ax.add_patch(PathPatch(path, fill=False, **settings.edge_style))
        if settings.arrow_size > 0:
            shrink_b = radius
            if classes[sink] == "terminal_output":
                shrink_b += 0.5 * settings.terminal_outline_width
            add_arrowhead(ax, path, radius, shrink_b, scale, settings)

    # Nodes without outline, except for terminal outputs.
    terminal = [classes[i] == "terminal_output" for i in graph]
    ax.scatter(
        *np.transpose([pos[i] for i in graph]),
        # Marker area, in points squared.
        s=(2 * radius) ** 2,
        c=[COLORS[classes[i]] for i in graph],
        marker="o",
        edgecolors=[TERMINAL_OUTLINE_COLOR if t else "none" for t in terminal],
        linewidths=[settings.terminal_outline_width if t else 0.0 for t in terminal],
        zorder=2,
    )

    # Highlighted nodes, on top of the others, with a text label.
    for i, item in highlights.items():
        if i not in graph:
            continue
        x, y = pos[i]
        diameter = 2 * radius
        if settings.highlight_diameter > 0:
            diameter = max(diameter, settings.highlight_diameter)
            ax.plot(
                [x],
                [y],
                marker="o",
                markersize=diameter,
                markerfacecolor=COLORS[classes[i]],
                markeredgecolor=TERMINAL_OUTLINE_COLOR,
                markeredgewidth=settings.highlight_outline_width,
                zorder=3,
            )
        (dx, dy), halign, valign = SIDES[item.side]
        # A gap of 4 points between the node (including a terminal outline) and the text.
        offset = 0.5 * diameter + 4
        ax.annotate(
            item.text,
            (x, y),
            xytext=(dx * offset, dy * offset),
            textcoords="offset points",
            horizontalalignment=halign,
            verticalalignment=valign,
            fontsize=settings.highlight_fontsize,
            # A white halo keeps the text readable on top of edges.
            path_effects=[patheffects.withStroke(linewidth=3, foreground="white")],
            zorder=4,
        )

    fig.savefig(path_svg, format="svg")


def fit_axes(ax, bbox: tuple[float, float, float, float]) -> float:
    """Fit the bounding box of the layout in the axes, with equal aspect ratio.

    Returns
    -------
    scale
        The size in the figure (in points) of one point in the layout.
    """
    width, height = (72 * size for size in FIGSIZE)
    x0, y0, x1, y1 = bbox
    scale = min((width - 2 * MARGIN) / (x1 - x0), (height - 2 * MARGIN) / (y1 - y0))
    xmid, ymid = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    half_width, half_height = 0.5 * width / scale, 0.5 * height / scale
    ax.set_xlim(xmid - half_width, xmid + half_width)
    ax.set_ylim(ymid - half_height, ymid + half_height)
    return scale


def add_arrowhead(
    ax,
    path: mpath.Path,
    shrink_a: float,
    shrink_b: float,
    scale: float,
    settings: Settings,
):
    """Add an arrowhead halfway the visible part of a path of cubic Bézier curves.

    The visible part excludes a length shrink_a at the start and shrink_b at the end (in points),
    i.e. the parts of the path hidden behind the nodes.
    One unit of length in the path is `scale` points in the figure (see `fit_axes`).
    """
    # Sample the path and compute the arc length, in points.
    t = np.linspace(0, 1, 17)
    samples = np.concatenate(
        [segment(t) for segment, code in path.iter_bezier() if code == mpath.Path.CURVE4]
    )
    arc = scale * np.concatenate(
        [[0.0], np.cumsum(np.linalg.norm(np.diff(samples, axis=0), axis=1))]
    )
    end = arc[-1] - shrink_b
    if end <= shrink_a:
        return
    # The default head length of the -|> style is 0.4 times the mutation scale.
    half = 0.2 * settings.arrow_size
    middle = 0.5 * (shrink_a + end)
    tail, tip = (
        (np.interp(s, arc, samples[:, 0]), np.interp(s, arc, samples[:, 1]))
        for s in (middle - half, middle + half)
    )
    ax.add_patch(
        FancyArrowPatch(
            tail,
            tip,
            arrowstyle="-|>",
            mutation_scale=settings.arrow_size,
            shrinkA=0,
            shrinkB=0,
            **settings.edge_style,
        )
    )


if __name__ == "__main__":
    driver()
