#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0
"""Draw the dependency and provenance graphs of a StepUp workflow with shared node positions.

The inputs are:

1. a JSON file written by export-graph.py (in the root of this repository),
2. the JSON output of Graphviz dot, prepared by layout-graph.py, and
3. a TOML file with settings that differ from the defaults in `Settings`,
   e.g. `edge_width = 0.3` or `[[highlight]]` tables, see `Highlight`.

The colors are taken from the matplotlibrc of UGentish, which must be set with MATPLOTLIBRC.
Both graphs are drawn with the same layout, computed for the union of both edge sets,
so that the two figures can be alternated on slides.
If the layout was computed without the provenance edges,
i.e. with `provenance = false` in the layout settings, only the dependency graph is drawn.
Edges point upwards, from inputs and creators at the bottom to outputs and products at the top.
"""

import json
import re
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

# Node classes in the exported JSON.
# The colors refer to the color cycle of UGentish, in which the palette has the following order:
# C0 blue, C1 red, C2 green, C3 purple, C4 brown, C5 teal, C6 pink, C7 gray, C8 orange, C9 yellow.
COLORS = {
    "static_file": "C8",
    "built_file": "C9",
    "step": "C0",
    "root": "C7",
    "static_tree": "C1",
}
# Node classes that are only drawn in the provenance graph.
PROV_ONLY = {"root", "static_tree"}

HIGHLIGHT_OUTLINE_COLOR = "k"
# Width of the figure, in inches. The height follows from the aspect ratio of the layout.
FIG_WIDTH = 12.0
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

    In the TOML file, every highlight is a table with the fields below, e.g.

        [[highlight]]
        node = "./plan.py"
        text = "plan"
        side = "left"
    """

    # The label of the node in the exported JSON: a file name or a step command.
    # A `*` matches any sequence of characters, e.g. "static/draw-graph.py work *".
    # The pattern should match exactly one node: a warning is printed otherwise.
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
    """Drawing settings of one graph, all sizes in points.

    All defaults can be overridden in the TOML file.
    """

    # Nodes smaller than this diameter in the scaled layout are enlarged.
    # This keeps the nodes of large graphs visible, even if they overlap with their neighbors.
    min_node_diameter: float = 0.0
    edge_color: str = "k"
    edge_width: float = 1.0
    edge_alpha: float = 0.5
    # Size of the arrowheads, 0 to omit them, e.g. in large graphs where they hide the nodes.
    # Edges always point upwards, so the arrowheads are not essential.
    arrow_size: float = 12.0
    # Highlighted nodes, drawn on top of the others, with a text label.
    # The marker of highlighted nodes is at least as large as the other nodes.
    # With highlight_diameter = 0, highlighted nodes only get a text label.
    highlight: tuple[Highlight, ...] = ()
    highlight_diameter: float = 8.0
    highlight_outline_width: float = 1.5
    highlight_fontsize: float = 14.0

    @classmethod
    def from_toml(cls, path_toml: str) -> Settings:
        """Load the drawing settings of one graph from a TOML file."""
        with open(path_toml, "rb") as fh:
            config = tomllib.load(fh)
        unknown = set(config) - {field.name for field in fields(cls)}
        if len(unknown) > 0:
            raise ValueError(f"Unknown settings in {path_toml}: {sorted(unknown)}")
        config["highlight"] = tuple(Highlight(**item) for item in config.get("highlight", ()))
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


@dataclass(frozen=True)
class Layout:
    """Node positions and edge routes computed by Graphviz dot."""

    # The position of every node, in points.
    pos: dict[int, tuple[float, float]]
    # For every edge, the control points of a piecewise cubic Bézier curve,
    # from the center of the source to that of the sink, in points.
    routes: dict[tuple[int, int], list[tuple[float, float]]]
    # The bounding box of the layout, (x0, y0, x1, y1), in points.
    bbox: tuple[float, float, float, float]
    # The diameter of the nodes, in points.
    node_diameter: float
    # The aspect ratio (height / width) of the figure.
    ratio: float

    @classmethod
    def from_json(cls, path_layout: str) -> Layout:
        """Load the JSON output of Graphviz dot (`dot -Tjson0`)."""
        with open(path_layout) as fh:
            laid_out = json.load(fh)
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
        # All nodes have the same fixed width, in inches.
        widths = {obj["width"] for obj in laid_out["objects"]}
        if len(widths) != 1:
            raise ValueError(f"Expected one node width in {path_layout}, got {sorted(widths)}")
        node_diameter = 72 * float(widths.pop())
        return cls(pos, routes, bbox, node_diameter, float(laid_out["ratio"]))


def work(inp: list[str], dest: str = "output"):
    """Draw the dependency and provenance graphs.

    The inputs are a JSON file with the graphs, a JSON file with the layout computed by dot,
    and a TOML file with drawing settings.
    """
    path_json, path_layout, path_toml = (Path(path) for path in inp)
    if not (
        path_json.endswith(".json")
        and path_layout.endswith("-layout.json")
        and path_toml.endswith(".toml")
    ):
        raise ValueError(f"Expected a graph JSON, a layout JSON and a TOML file, got {inp}")
    settings = Settings.from_toml(path_toml)

    # Matplotlib loads this file when it is imported.
    # Without a check, it would silently fall back to its defaults if the file is missing.
    path_rc = getenv("MATPLOTLIBRC", path=True).relpath()
    if not path_rc.is_file():
        raise RuntimeError(
            "MATPLOTLIBRC must point to the matplotlibrc of UGentish. "
            "It is generated by running `stepup build` in the UGentish repository."
        )

    # Load the graphs into networkx datastructures, both with all nodes.
    with open(path_json) as fh:
        data = json.load(fh)
    dep, prov = (nx.empty_graph(len(data["nodes"]), nx.DiGraph) for _ in range(2))
    dep.add_edges_from(data["dependency"])
    prov.add_edges_from(data["provenance"])

    classes = [node["class"] for node in data["nodes"]]
    labels = [node["label"] for node in data["nodes"]]

    # The provenance graph can only be drawn if its edges were included in the layout.
    layout = Layout.from_json(path_layout)
    has_prov = all(edge in layout.routes for edge in prov.edges)

    # Declare additional dependencies
    path_dep = Path(dest) / f"{path_json.stem}-dep.svg"
    path_prov = Path(dest) / f"{path_json.stem}-prov.svg"
    amend(inp=path_rc, out=[path_dep, path_prov] if has_prov else [path_dep])

    # Determine the style of the nodes
    highlights = find_highlights(settings.highlight, labels, classes)

    # Draw the graphs with the layout computed by dot.
    # Isolated nodes of the provenance-only classes are left out of the dependency graph.
    dep.remove_nodes_from([i for i in dep if classes[i] in PROV_ONLY and dep.degree(i) == 0])
    draw(dep, classes, highlights, layout, settings, path_dep)
    if has_prov:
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
    highlights = {}
    for item in highlight:
        # Only `*` is a wildcard, so that brackets in commands need no escaping.
        regex = re.compile(".*".join(re.escape(part) for part in item.node.split("*")))
        matches = [i for i, label in enumerate(labels) if regex.fullmatch(label)]
        if len(matches) == 0:
            hint = get_close_matches(item.node, labels, n=3, cutoff=0.5)
            print(f"WARNING: Node to highlight not found: {item.node!r}. Close matches: {hint}")
        elif len(matches) > 1:
            print(
                f"WARNING: Node to highlight matches {len(matches)} nodes: {item.node!r}. "
                "All are highlighted."
            )
            for i in matches:
                print(f"  {labels[i]!r}")
        for i in matches:
            text = item.text
            if text == "":
                if classes[i] == "step":
                    text = labels[i].partition("  # wd=")[0]
                else:
                    text = labels[i].rstrip("/").rpartition("/")[2]
            highlights[i] = replace(item, text=text)
    return highlights


def parse_points(text: str) -> list[tuple[float, float]]:
    """Parse a pos attribute of Graphviz into a list of points."""
    return [tuple(float(coord) for coord in word.split(",")) for word in text.split()]


def draw(
    graph: nx.DiGraph,
    classes: list[str],
    highlights: dict[int, Highlight],
    layout: Layout,
    settings: Settings,
    path_svg: str,
):
    """Draw one graph, with fixed axes limits, so that all figures share node positions."""
    figsize = (FIG_WIDTH, FIG_WIDTH * layout.ratio)
    # The axes are placed manually, so the constrained layout from matplotlibrc is disabled.
    fig = Figure(figsize=figsize, layout="none")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_axis_off()
    scale = fit_axes(ax, layout.bbox, figsize)
    # Node radius in the figure, in points.
    radius = 0.5 * max(layout.node_diameter * scale, settings.min_node_diameter)

    for source, sink in graph.edges:
        points = layout.routes[source, sink]
        codes = [mpath.Path.MOVETO] + [mpath.Path.CURVE4] * (len(points) - 1)
        path = mpath.Path(points, codes)
        ax.add_patch(PathPatch(path, fill=False, **settings.edge_style))
        if settings.arrow_size > 0:
            add_arrowhead(ax, path, radius, scale, settings)

    # Nodes without outline.
    ax.scatter(
        *np.transpose([layout.pos[i] for i in graph]),
        # Marker area, in points squared.
        s=(2 * radius) ** 2,
        c=[COLORS[classes[i]] for i in graph],
        marker="o",
        edgecolors="none",
        zorder=2,
    )

    # Highlighted nodes, on top of the others, with a text label.
    for i, item in highlights.items():
        if i not in graph:
            continue
        x, y = layout.pos[i]
        diameter = 2 * radius
        if settings.highlight_diameter > 0:
            diameter = max(diameter, settings.highlight_diameter)
            ax.plot(
                [x],
                [y],
                marker="o",
                markersize=diameter,
                markerfacecolor=COLORS[classes[i]],
                markeredgecolor=HIGHLIGHT_OUTLINE_COLOR,
                markeredgewidth=settings.highlight_outline_width,
                zorder=3,
            )
        (dx, dy), halign, valign = SIDES[item.side]
        # A gap of 4 points between the node and the text.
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
            path_effects=[patheffects.withStroke(linewidth=5, foreground="white")],
            zorder=4,
        )

    fig.savefig(path_svg, format="svg")


def fit_axes(ax, bbox: tuple[float, float, float, float], figsize: tuple[float, float]) -> float:
    """Fit the bounding box of the layout in the axes, with equal aspect ratio.

    Returns
    -------
    scale
        The size in the figure (in points) of one point in the layout.
    """
    width, height = (72 * size for size in figsize)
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
    shrink: float,
    scale: float,
    settings: Settings,
):
    """Add an arrowhead halfway the visible part of a path of cubic Bézier curves.

    The visible part excludes a length shrink at both ends (in points),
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
    if arc[-1] <= 2 * shrink:
        return
    # The default head length of the -|> style is 0.4 times the mutation scale.
    half = 0.2 * settings.arrow_size
    middle = 0.5 * arc[-1]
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
