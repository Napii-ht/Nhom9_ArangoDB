from algorithms.shortest_path import dijkstra, bellman_ford, truy_vet, VO_CUC


def test_dijkstra_basic():
    g = {"A": [("B", 1), ("C", 4)], "B": [("C", 2)], "C": []}
    dist, prev = dijkstra(g, "A")
    assert dist["C"] == 3
    assert truy_vet(prev, "C") == ["A", "B", "C"]


def test_dijkstra_unreachable():
    g = {"A": [("B", 1)], "B": [], "C": []}
    dist, prev = dijkstra(g, "A")
    assert dist["C"] == VO_CUC
    assert truy_vet(prev, "C") is None


def test_dijkstra_rejects_negative():
    g = {"A": [("B", -1)], "B": []}
    try:
        dijkstra(g, "A")
        assert False
    except ValueError:
        pass


def test_bellman_ford_negative_edge():
    g = {"A": [("B", 4), ("C", 5)], "B": [("C", -3)], "C": []}
    dist, prev, am = bellman_ford(g, "A")
    assert dist["C"] == 1
    assert am is False


def test_bellman_ford_negative_cycle():
    g = {"A": [("B", 1)], "B": [("C", -2)], "C": [("A", 0)]}
    _, _, am = bellman_ford(g, "A")
    assert am is True


def test_same_result_without_negative():
    g = {"A": [("B", 2), ("C", 5)], "B": [("C", 1)], "C": []}
    d1, _ = dijkstra(g, "A")
    d2, _, _ = bellman_ford(g, "A")
    assert d1 == d2
