import pytest

from quantumbridge.domain import graph as g
from quantumbridge.domain.enums import CryptoPurpose as P

from .conftest import asset, org, usage


def _org(deps):
    return org([asset(i, f"n{i}", [usage(i, P.HASHING, "SHA-256")]) for i in range(1, 6)], deps)


def test_build_graph_and_dependents():
    o = _org([(1, 2), (2, 3), (4, 3)])
    graph = g.build_graph(o)
    assert graph.number_of_nodes() == 5 and graph.number_of_edges() == 3
    deps = g.transitive_dependents(graph)
    assert deps[3] == 3  # 1 (via 2), 2, 4
    assert deps[1] == 0


def test_layered_layout_is_deterministic_and_ordered():
    o = _org([(1, 2), (2, 3), (4, 3)])
    graph = g.build_graph(o)
    layout = g.layered_layout(graph)
    assert layout == g.layered_layout(g.build_graph(o))
    assert layout[1][1] == 0 and layout[2][1] == 1 and layout[3][1] == 2
    assert layout[3][1] > layout[4][1]


def test_layout_handles_cycles():
    graph = g.build_graph(_org([(1, 2), (2, 1), (2, 3)]))
    layout = g.layered_layout(graph)
    assert layout[1][1] == layout[2][1]
    assert layout[3][1] > layout[1][1]


def test_summary_reports_cycles_and_roles():
    s = g.summarize(g.build_graph(_org([(1, 2), (2, 1), (3, 4)])))
    assert not s.is_acyclic
    assert s.cycles == [[1, 2]]
    assert 3 in s.entry_points and 4 in s.foundations and 5 in s.isolated


def test_validate_new_edge():
    o = _org([(1, 2)])
    with pytest.raises(ValueError, match="itself"):
        g.validate_new_edge(o, 1, 1)
    with pytest.raises(ValueError, match="already exists"):
        g.validate_new_edge(o, 1, 2)
    with pytest.raises(ValueError, match="same organisation"):
        g.validate_new_edge(o, 1, 99)
    g.validate_new_edge(o, 2, 1)  # cycles are permitted


def test_dependency_outside_org_rejected():
    o = _org([])
    from quantumbridge.domain.models import Dependency
    o.dependencies.append(Dependency(1, 1, 42))
    with pytest.raises(ValueError):
        g.build_graph(o)
