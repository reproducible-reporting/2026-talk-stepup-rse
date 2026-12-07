#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0
"""Draw the dependency and provenance graphs of a StepUp workflow with shared node positions.

The input is a JSON file written by exportgraph.py (in the root of this repository),
optionally followed by a TOML file with settings that differ from the defaults in `Settings`,
e.g. `node_diameter = 0.4` or `highlight = ["report.pdf", {node = "./plan.py", side = "left"}]`.
The colors are taken from the matplotlibrc of UGentish, which must be set with MATPLOTLIBRC.
Both graphs use the same layout, computed by Graphviz (unflatten followed by dot)
for the union of both edge sets, so that the two figures can be alternated on slides.
Edges point upwards, from inputs and creators at the bottom to outputs and products at the top.
"""

import json
import os
import subprocess
import tomllib
from dataclasses import dataclass, fields, replace
from difflib import get_close_matches

import matplotlib as mpl
import matplotlib.path as mpath
import networkx as nx
import numpy as np
import pydot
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


# For every side of a node: the direction of the text offset and the alignment of the text.
SIDES = {
    "right": ((1, 0), "left", "center"),
    "left": ((-1, 0), "right", "center"),
    "above": ((0, 1), "center", "bottom"),
    "below": ((0, -1), "center", "top"),
}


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
    # Unflatten staggers wide layers over multiple ranks, see `man unflatten`:
    # leaf nodes (degree 1) are staggered over up to unflatten_leaf_ranks ranks,
    # and with unflatten_fanout, nodes with one incoming and one outgoing edge as well.
    unflatten_leaf_ranks: int = 3
    unflatten_fanout: bool = True
    # Unflatten does not touch nodes with multiple inputs or outputs, which are common here,
    # e.g. files used by several steps. Hence, the inputs of nodes with more than stagger_fanin
    # predecessors are staggered too: each input gets a level from 0 to stagger - 1, in turn,
    # and its edges to such nodes get a minimal length of one plus that level.
    stagger_fanin: int = 3
    stagger: int = 2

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
    # Edges from static files that are inputs to at least this many steps
    # (e.g. shared modules or matplotlibrc) are drawn with the opacity shared_alpha,
    # so they don't cover the graph. 0 disables this.
    shared_out_degree: int = 0
    shared_alpha: float = 0.08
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
    def unflatten_args(self) -> list[str]:
        args = ["-l", str(self.unflatten_leaf_ranks)]
        if self.unflatten_fanout:
            args.append("-f")
        return args

    @property
    def graph_attrs(self) -> dict[str, str]:
        """Graph attributes for dot.

        The graphs flow upwards, from inputs and creators at the bottom to products at the top.
        The ratio spreads the ranks (or the nodes in a rank)
        to match the aspect ratio of the figure.
        """
        return {
            "rankdir": "BT",
            "nodesep": str(self.nodesep),
            "ranksep": str(self.ranksep),
            "ratio": f"{FIGSIZE[1] / FIGSIZE[0]:.4f}",
        }


def run(inp: list[str], dest: str = "output"):
    """Draw the dependency and provenance graphs.

    The inputs are a JSON file with the graphs and optionally a TOML file with settings.
    """
    path_inp = Path(inp[0])
    if not path_inp.endswith(".json"):
        raise ValueError(f"Expected a JSON file, got {path_inp}")
    if len(inp) > 2 or (len(inp) == 2 and not inp[1].endswith(".toml")):
        raise ValueError(f"Expected at most one TOML file after the JSON file, got {inp[1:]}")
    settings = Settings() if len(inp) == 1 else Settings.from_toml(inp[1])
    # Matplotlib loads this file when it is imported.
    # Without a check, it would silently fall back to its defaults if the file is missing.
    path_rc = getenv("MATPLOTLIBRC", path=True).relpath()
    if path_rc is None or not os.path.isfile(path_rc):
        raise RuntimeError(
            "MATPLOTLIBRC must point to the matplotlibrc of UGentish. "
            "It is generated by running `stepup build` in the UGentish repository."
        )
    path_dep = Path(dest) / f"{path_inp.stem}-dep.svg"
    path_prov = Path(dest) / f"{path_inp.stem}-prov.svg"
    amend(inp=path_rc, out=[path_dep, path_prov])

    with open(path_inp) as fh:
        data = json.load(fh)
    num_nodes = len(data["nodes"])
    dep = nx.DiGraph()
    dep.add_nodes_from(range(num_nodes))
    dep.add_edges_from(data["dependency"])
    prov = nx.DiGraph()
    prov.add_nodes_from(range(num_nodes))
    prov.add_edges_from(data["provenance"])
    classes = [
        "terminal_output"
        if node["class"] == "built_file" and dep.out_degree(i) == 0
        else node["class"]
        for i, node in enumerate(data["nodes"])
    ]

    labels = [node["label"] for node in data["nodes"]]
    highlights = find_highlights(settings.highlight, labels, classes)

    layout = dot_layout(dep, prov, settings)
    dep_nodes = [i for i in dep if classes[i] not in PROV_ONLY or dep.degree(i) > 0]
    draw(dep, dep_nodes, classes, highlights, layout, settings, path_dep)
    draw(prov, list(prov), classes, highlights, layout, settings, path_prov)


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


def dot_layout(dep: nx.DiGraph, prov: nx.DiGraph, settings: Settings) -> dict:
    """Compute node positions and edge routes that work for both graphs.

    Both edge sets are merged into one graph, which is laid out by dot,
    after staggering the inputs of nodes with a large fan-in over multiple ranks.
    Provenance edges that would close a cycle do not constrain the ranks of the nodes.

    Returns
    -------
    layout
        A dictionary with the following items, all in points:

        - `pos`: the position of every node.
        - `routes`: for every edge in the merged graph, the control points
          of a piecewise cubic Bézier curve, from the center of the source to that of the sink.
        - `bbox`: the bounding box of the layout, (x0, y0, x1, y1).
    """
    # Dependency edges first: they are acyclic by construction in StepUp.
    combined = nx.DiGraph(dep)
    for creator, product in prov.edges:
        if not combined.has_edge(creator, product):
            constraint = not nx.has_path(combined, product, creator)
            combined.add_edge(creator, product, constraint=constraint)

    # Only the positions matter, so nodes have no labels and edges no arrowheads.
    # Edges run to the node centers, to be hidden behind the nodes drawn on top.
    graph = pydot.Dot(graph_type="digraph", **settings.graph_attrs)
    graph.set_node_defaults(
        shape="circle", fixedsize="true", width=settings.node_diameter, label=""
    )
    graph.set_edge_defaults(arrowhead="none", headclip="false", tailclip="false")
    for node in combined:
        graph.add_node(pydot.Node(f"n{node}"))
    for source, sink, attrs in combined.edges(data=True):
        edge = pydot.Edge(f"n{source}", f"n{sink}")
        if not attrs.get("constraint", True):
            edge.set("constraint", "false")
        graph.add_edge(edge)
    levels = {}
    for node in combined:
        if combined.in_degree(node) > settings.stagger_fanin:
            for parent in combined.predecessors(node):
                level = levels.setdefault(parent, len(levels) % settings.stagger)
                if level > 0:
                    graph.get_edge(f"n{parent}", f"n{node}")[0].set("minlen", 1 + level)

    unflattened = subprocess.run(
        ["unflatten", *settings.unflatten_args],
        input=graph.to_string(),
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    result = pydot.graph_from_dot_data(unflattened)[0].create(prog="dot", format="dot")
    laid_out = pydot.graph_from_dot_data(result.decode())[0]

    pos = {}
    bbox = None
    for node in laid_out.get_nodes():
        name = node.get_name().strip('"')
        if name.startswith("n") and name[1:].isdigit():
            pos[int(name[1:])] = parse_points(node.get("pos"))[0]
        elif name == "graph" and node.get("bb") is not None:
            bbox = tuple(float(word) for word in node.get("bb").strip('"').split(","))
    routes = {}
    for edge in laid_out.get_edges():
        source = int(edge.get_source().strip('"')[1:])
        sink = int(edge.get_destination().strip('"')[1:])
        routes[source, sink] = parse_points(edge.get("pos"))
    return {"pos": pos, "routes": routes, "bbox": bbox}


def parse_points(text: str) -> list[tuple[float, float]]:
    """Parse a pos attribute of Graphviz into a list of points."""
    words = text.strip('"').replace("\\\n", "").split()
    # Endpoints of arrowheads (prefixed by e or s) are not part of the spline.
    return [
        tuple(float(coord) for coord in word.split(","))
        for word in words
        if not word.startswith(("e,", "s,"))
    ]


def draw(
    graph: nx.DiGraph,
    nodes: list[int],
    classes: list[str],
    highlights: dict[int, Highlight],
    layout: dict,
    settings: Settings,
    path_svg: str,
):
    """Draw one graph, with fixed axes limits, so that all figures share node positions."""
    # The axes are placed manually, so the constrained layout from matplotlibrc is disabled.
    fig = Figure(figsize=FIGSIZE, layout="none")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_axis_off()
    scale = fit_axes(ax, layout["bbox"])
    # Node radius in the figure, in points.
    radius = 0.5 * max(settings.node_diameter * 72 * scale, settings.min_node_diameter)

    # Edges, drawn below the nodes, with an arrowhead halfway between the node borders.
    # Faded edges are drawn first, so they don't cover the others.
    selected = set(nodes)

    def is_shared(source: int) -> bool:
        return (
            settings.shared_out_degree > 0
            and classes[source] == "static_file"
            and graph.out_degree(source) >= settings.shared_out_degree
        )

    edges = [(source, sink) for source, sink in graph.edges if {source, sink} <= selected]
    edges.sort(key=lambda edge: not is_shared(edge[0]))
    for source, sink in edges:
        points = layout["routes"][source, sink]
        codes = [mpath.Path.MOVETO] + [mpath.Path.CURVE4] * (len(points) - 1)
        ax.add_patch(
            PathPatch(
                mpath.Path(points, codes),
                fill=False,
                linewidth=settings.edge_width,
                edgecolor=settings.edge_color,
                alpha=settings.shared_alpha if is_shared(source) else settings.edge_alpha,
                zorder=1,
            )
        )
        if settings.arrow_size > 0:
            shrink_b = radius
            if classes[sink] == "terminal_output":
                shrink_b += 0.5 * settings.terminal_outline_width
            add_arrowhead(ax, points, radius, shrink_b, settings)

    # Nodes without outline, except for terminal outputs.
    terminal = [classes[i] == "terminal_output" for i in nodes]
    collection = nx.draw_networkx_nodes(
        graph,
        layout["pos"],
        ax=ax,
        nodelist=nodes,
        # Marker area, in points squared.
        node_size=(2 * radius) ** 2,
        node_color=[COLORS[classes[i]] for i in nodes],
        edgecolors=[TERMINAL_OUTLINE_COLOR if t else "none" for t in terminal],
        linewidths=[settings.terminal_outline_width if t else 0.0 for t in terminal],
    )
    collection.set_zorder(2)

    # Highlighted nodes, on top of the others, with a text label.
    for i, item in highlights.items():
        if i not in selected:
            continue
        x, y = layout["pos"][i]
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

    # A fixed salt and no date make the SVG reproducible.
    with mpl.rc_context({"svg.hashsalt": "draw-graph"}):
        fig.savefig(path_svg, format="svg", metadata={"Date": None})


def fit_axes(ax, bbox: tuple[float, float, float, float]) -> float:
    """Fit the bounding box of the layout in the axes, with equal aspect ratio.

    Returns
    -------
    scale
        The size in the figure (in points) of one point in the layout.
    """
    width = FIGSIZE[0] * 72
    height = FIGSIZE[1] * 72
    x0, y0, x1, y1 = bbox
    scale = min((width - 2 * MARGIN) / (x1 - x0), (height - 2 * MARGIN) / (y1 - y0))
    half_width = 0.5 * width / scale
    half_height = 0.5 * height / scale
    ax.set_xlim(0.5 * (x0 + x1) - half_width, 0.5 * (x0 + x1) + half_width)
    ax.set_ylim(0.5 * (y0 + y1) - half_height, 0.5 * (y0 + y1) + half_height)
    return scale


def add_arrowhead(
    ax,
    points: list[tuple[float, float]],
    shrink_a: float,
    shrink_b: float,
    settings: Settings,
):
    """Add an arrowhead halfway the visible part of a Bézier curve.

    The visible part excludes a length shrink_a at the start and shrink_b at the end (in points),
    i.e. the parts of the curve hidden behind the nodes.
    """
    # Sample the curve in display coordinates and compute the arc length.
    samples = []
    t = np.linspace(0, 1, 17)[:, None]
    for i in range(0, len(points) - 1, 3):
        p0, p1, p2, p3 = (np.array(p) for p in points[i : i + 4])
        samples.extend(
            (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t**2 * p2 + t**3 * p3
        )
    disp = ax.transData.transform(np.array(samples))
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(disp, axis=0), axis=1))])
    to_pixels = ax.figure.dpi / 72
    begin = shrink_a * to_pixels
    end = arc[-1] - shrink_b * to_pixels
    if end <= begin:
        return
    # The default head length of the -|> style is 0.4 times the mutation scale.
    half = 0.2 * settings.arrow_size * to_pixels
    middle = 0.5 * (begin + end)
    tail, tip = (
        (np.interp(s, arc, disp[:, 0]), np.interp(s, arc, disp[:, 1]))
        for s in (middle - half, middle + half)
    )
    tail, tip = ax.transData.inverted().transform([tail, tip])
    ax.add_patch(
        FancyArrowPatch(
            tail,
            tip,
            arrowstyle="-|>",
            mutation_scale=settings.arrow_size,
            shrinkA=0,
            shrinkB=0,
            linewidth=settings.edge_width,
            color=settings.edge_color,
            alpha=settings.edge_alpha,
            zorder=1,
        )
    )


if __name__ == "__main__":
    driver()
