#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0
"""Export the workflow graph of a StepUp database (.stepup/graph.db) to JSON.

Run this script outside the workflow, i.e. not from plan.py.
It only depends on the Python standard library, not on StepUp,
so it relies on the following details of StepUp's SQLite schema (stepup-core 4.x):

- `node(i, kind, label, creator, detached)`:
  one row per node, where `creator -> i` is a provenance edge.
  The kinds are `root`, `file`, `step` and `st` (static tree).
  The root node is its own creator.
- `dependency(source, sink)`: one row per dependency edge.
- `file(node, state)`: the state of every file node.
  The states of the STATIC role are UNCONFIRMED (12), MISSING (13) and CONFIRMED (14).

To keep the graph readable, only the following nodes are exported:

- the root node,
- steps,
- built files (all files that are not static: outputs and volatile files),
- static files used as input by at least one step,
- static trees that create at least one of these static files.

Unused static files and static trees creating only unused files are excluded.
So are detached nodes (leftovers from earlier runs, no longer part of the workflow),
and all edges that touch an excluded node.
The self-loop of the root node (its own creator) is not exported as a provenance edge.

The JSON output has the following layout:

    {
      "nodes": [{"class": "static_file", "label": "plan.py"}, ...],
      "dependency": [[source, sink], ...],
      "provenance": [[creator, product], ...]
    }

The edges refer to nodes by their position in the `nodes` list,
so the indices can be used directly as graph-tool vertex indices.
The node classes are `root`, `static_file`, `built_file`, `step` and `static_tree`.
"""

import argparse
import json
import sqlite3
import sys

from stepup.core.enums import FileState

STATIC_FILE_STATES = (
    FileState.UNCONFIRMED.value,
    FileState.MISSING.value,
    FileState.CONFIRMED.value,
)
VOLATILE_STATE = FileState.VOLATILE.value

# Attached steps, attached files (except static files that no attached step uses),
# and attached static trees that create at least one of these files.
SELECT_NODES = f"""
WITH kept_file(i, is_static) AS (
    SELECT node.i, file.state IN {STATIC_FILE_STATES}
    FROM node JOIN file ON file.node = node.i
    WHERE NOT node.detached
        AND (
            file.state NOT IN {STATIC_FILE_STATES}
            OR EXISTS (
                SELECT 1 FROM dependency JOIN node AS sink ON sink.i = dependency.sink
                WHERE dependency.source = node.i AND NOT sink.detached
            )
        )
        AND file.state != {VOLATILE_STATE}
)
SELECT node.i, node.kind, node.label, IFNULL(kept_file.is_static, FALSE)
FROM node LEFT JOIN kept_file ON kept_file.i = node.i
WHERE NOT node.detached
    AND (
        node.kind IN ('root', 'step')
        OR kept_file.i IS NOT NULL
        OR (
            node.kind = 'st'
            AND EXISTS (
                SELECT 1 FROM kept_file JOIN node AS product ON product.i = kept_file.i
                WHERE product.creator = node.i
            )
        )
    )
ORDER BY node.i
"""

# Edges that touch excluded nodes are dropped later, when they are mapped to new node indices.
# The self-loop of the root node is excluded here.
SELECT_DEPENDENCY = "SELECT source, sink FROM dependency ORDER BY source, sink"
SELECT_PROVENANCE = (
    "SELECT creator, i FROM node WHERE creator IS NOT NULL AND creator != i ORDER BY creator, i"
)


def main(argv: list[str] | None = None):
    args = parse_args(argv)
    graph = load_graph(args.db)
    with open(args.output, "w") as fh:
        json.dump(graph, fh, indent=2)
        fh.write("\n")
    print(
        f"Wrote {len(graph['nodes'])} nodes, {len(graph['dependency'])} dependency edges "
        f"and {len(graph['provenance'])} provenance edges to {args.output}"
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export a StepUp workflow graph to JSON.")
    parser.add_argument(
        "db",
        nargs="?",
        default=".stepup/graph.db",
        help="The StepUp graph database. [default=%(default)s]",
    )
    parser.add_argument(
        "output",
        nargs="?",
        default="graph.json",
        help="The JSON output file. [default=%(default)s]",
    )
    return parser.parse_args(argv)


def load_graph(path_db: str) -> dict:
    """Load nodes, dependency edges and provenance edges from a StepUp database."""
    # Open read-only, so the database is never modified, even if StepUp is running.
    uri = f"file:{path_db}?mode=ro"
    try:
        con = sqlite3.connect(uri, uri=True)
    except sqlite3.OperationalError as exc:
        sys.exit(f"Could not open {path_db}: {exc}")
    try:
        nodes = []
        new_indices = {}
        for i, kind, label, is_static in con.execute(SELECT_NODES):
            new_indices[i] = len(nodes)
            nodes.append({"class": node_class(kind, is_static), "label": label})
        return {
            "nodes": nodes,
            "dependency": map_edges(con.execute(SELECT_DEPENDENCY), new_indices),
            "provenance": map_edges(con.execute(SELECT_PROVENANCE), new_indices),
        }
    finally:
        con.close()


def node_class(kind: str, is_static: int | None) -> str:
    """Translate a StepUp node kind (and the file state) into a node class."""
    match kind:
        case "root":
            return "root"
        case "file":
            return "static_file" if is_static else "built_file"
        case "step":
            return "step"
        case "st":
            return "static_tree"
    raise ValueError(f"Unknown node kind in StepUp database: {kind}")


def map_edges(rows, new_indices: dict[int, int]) -> list[list[int]]:
    """Map edges to new node indices, dropping those that touch excluded nodes."""
    return [
        [new_indices[source], new_indices[sink]]
        for source, sink in rows
        if source in new_indices and sink in new_indices
    ]


if __name__ == "__main__":
    main()
