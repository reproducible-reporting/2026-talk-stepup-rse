#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0

import contextlib
import copy
import re
import xml.etree.ElementTree as ET

from stepup.core.api import amend
from stepup.core.call import driver
from stepup.core.path import Path

INKSCAPE = "http://www.inkscape.org/namespaces/inkscape"
GROUPMODE = f"{{{INKSCAPE}}}groupmode"
LABEL = f"{{{INKSCAPE}}}label"


def _register_namespaces(path):
    """Reuse the namespace prefixes of the input file when writing the output."""
    prefixes = {}
    for _, (prefix, uri) in ET.iterparse(path, events=["start-ns"]):
        # The default namespace wins over an alias for the same URI, e.g. xmlns:svg.
        if uri not in prefixes or prefix == "":
            prefixes[uri] = prefix
    for uri, prefix in prefixes.items():
        # Prefixes of the form ns0, ns1, ... are reserved by ElementTree,
        # which silently assigns an equivalent prefix of its own instead.
        with contextlib.suppress(ValueError):
            ET.register_namespace(prefix, uri)


def _top_level_layers(root):
    """Return the labels of the top-level Inkscape layers, in document order."""
    labels = []
    for child in root:
        if child.get(GROUPMODE) == "layer":
            label = child.get(LABEL)
            if label is None:
                raise ValueError(f"Layer without a label: id={child.get('id')}")
            if not re.fullmatch(r"[\w.+-]+", label):
                raise ValueError(f"Layer label not usable in a filename: {label!r}")
            if label in labels:
                raise ValueError(f"Duplicate layer label: {label}")
            labels.append(label)
    return labels


def _show(layer):
    """Remove display:none from the style of a layer, if present."""
    style = layer.get("style")
    if style is None:
        return
    decls = [d for d in style.split(";") if d.strip() and d.replace(" ", "") != "display:none"]
    if decls:
        layer.set("style", ";".join(decls))
    else:
        del layer.attrib["style"]


def work(inp: list[str], dest: str = "output"):
    """Write one SVG file per top-level Inkscape layer."""
    path_src = Path(inp[0])
    if not path_src.endswith(".svg"):
        raise ValueError(f"Expected an SVG file, got {path_src}")
    prefix = path_src.stem
    _register_namespaces(path_src)
    tree = ET.parse(path_src, ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    labels = _top_level_layers(tree.getroot())
    if len(labels) == 0:
        raise ValueError(f"No top-level layers found in {path_src}")
    paths_dst = {label: Path(dest) / f"{prefix}-{label}.svg" for label in labels}
    amend(out=paths_dst.values())

    for label, path_dst in paths_dst.items():
        root = copy.deepcopy(tree.getroot())
        for child in list(root):
            if child.get(GROUPMODE) == "layer":
                if child.get(LABEL) == label:
                    _show(child)
                else:
                    root.remove(child)
        with open(path_dst, "wb") as fh:
            ET.ElementTree(root).write(fh, encoding="utf-8", xml_declaration=True)
            fh.write(b"\n")


if __name__ == "__main__":
    driver()
