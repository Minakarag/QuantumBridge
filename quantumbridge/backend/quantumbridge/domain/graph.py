"""Infrastructure dependency graph operations (NetworkX).

Edge direction: ``source -> target`` means *source depends on target*. Therefore the
*dependents* of an asset (everything that would be affected if it were compromised or
unavailable) are its NetworkX ancestors.
"""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx

from .models import OrganizationSnapshot


def build_graph(org: OrganizationSnapshot) -> nx.DiGraph:
    g = nx.DiGraph()
    for asset in org.assets:
        g.add_node(asset.id, name=asset.name, asset_type=asset.asset_type.value)
    for dep in org.dependencies:
        if dep.source_id not in g or dep.target_id not in g:
            raise ValueError(f"Dependency {dep.id} references an asset outside the organisation")
        g.add_edge(dep.source_id, dep.target_id, id=dep.id, description=dep.description)
    return g


def validate_new_edge(org: OrganizationSnapshot, source_id: int, target_id: int) -> None:
    """Raise ``ValueError`` if adding ``source -> target`` would be invalid.

    Cycles are permitted (real infrastructure can contain mutual dependencies) and are
    reported by :func:`summarize`, but self-loops and duplicates are rejected.
    """
    ids = {a.id for a in org.assets}
    if source_id not in ids or target_id not in ids:
        raise ValueError("Both assets must belong to the same organisation")
    if source_id == target_id:
        raise ValueError("An asset cannot depend on itself")
    if any(d.source_id == source_id and d.target_id == target_id for d in org.dependencies):
        raise ValueError("This dependency already exists")


def transitive_dependents(g: nx.DiGraph) -> dict[int, int]:
    """Number of assets that directly or indirectly depend on each asset."""
    return {n: len(nx.ancestors(g, n)) for n in g.nodes}


def layered_layout(g: nx.DiGraph) -> dict[int, tuple[int, int]]:
    """Deterministic layered layout: returns ``{node: (column, layer)}``.

    Layer 0 holds assets nothing depends on (entry points); dependencies appear in
    deeper layers. Strongly connected components (cycles) share a layer. Within a layer
    nodes are ordered by name, then id, so the result is reproducible.
    """
    if g.number_of_nodes() == 0:
        return {}
    cond = nx.condensation(g)
    layer_of_scc: dict[int, int] = {}
    for scc in nx.topological_sort(cond):
        preds = list(cond.predecessors(scc))
        layer_of_scc[scc] = max((layer_of_scc[p] + 1 for p in preds), default=0)
    mapping = cond.graph["mapping"]
    layers: dict[int, list[int]] = {}
    for node in g.nodes:
        layers.setdefault(layer_of_scc[mapping[node]], []).append(node)
    positions: dict[int, tuple[int, int]] = {}
    for layer, nodes in layers.items():
        nodes.sort(key=lambda n: (g.nodes[n].get("name", ""), n))
        for col, node in enumerate(nodes):
            positions[node] = (col, layer)
    return positions


@dataclass
class GraphSummary:
    node_count: int
    edge_count: int
    is_acyclic: bool
    cycles: list[list[int]]
    entry_points: list[int]
    foundations: list[int]
    isolated: list[int]
    most_depended_on: list[tuple[int, int]]


def summarize(g: nx.DiGraph, max_cycles: int = 20) -> GraphSummary:
    cycles: list[list[int]] = []
    for cyc in nx.simple_cycles(g):
        cycles.append(sorted(cyc))
        if len(cycles) >= max_cycles:
            break
    dependents = transitive_dependents(g)
    ranked = sorted(
        ((n, c) for n, c in dependents.items() if c > 0), key=lambda t: (-t[1], t[0])
    )[:5]
    return GraphSummary(
        node_count=g.number_of_nodes(),
        edge_count=g.number_of_edges(),
        is_acyclic=nx.is_directed_acyclic_graph(g),
        cycles=sorted(cycles),
        entry_points=sorted(n for n in g.nodes if g.in_degree(n) == 0 and g.out_degree(n) > 0),
        foundations=sorted(n for n in g.nodes if g.out_degree(n) == 0 and g.in_degree(n) > 0),
        isolated=sorted(n for n in g.nodes if g.degree(n) == 0),
        most_depended_on=ranked,
    )
