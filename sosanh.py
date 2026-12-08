"""Mục 3.6: so sánh kết quả Python với AQL và đo thời gian ở 3 mức dữ liệu."""
import time

import db
import data_gen
import aql_queries as aql
from algorithms.traversal import bfs, dfs, find_cycles
from algorithms.shortest_path import dijkstra, bellman_ford
from algorithms.mst import kruskal, prim, graph_to_weighted_edges
from algorithms.special import (greedy_coloring, check_euler, find_hamiltonian_path,
                                graph_to_edges)

# (số nút thường, số cạnh nền). Không đặt mức quá lớn vì find_cycles Python dùng đệ quy.
CAC_MUC = [("Nhỏ", 200, 600), ("Vừa", 1000, 3000), ("Lớn", 5000, 15000)]
NGUON = "N0"
DO_SAU = 3


def do(ham, *args, **kwargs):
    t0 = time.perf_counter()
    kq = ham(*args, **kwargs)
    return kq, (time.perf_counter() - t0) * 1000  # mili giây


def so_sanh_muc(co_so, ten, so_nut, so_canh):
    print(f"\n Mức {ten}: {so_nut} nút, {so_canh} cạnh nền")
    thong_ke, _ = data_gen.generate(co_so, so_nut, so_canh, 42)
    print("Đã ghi", thong_ke["so_nut"], "đỉnh,", thong_ke["so_canh"], "cạnh")

    (nodes, g), ms_nap = do(db.load_graph, co_so)
    ket_qua = {"muc": ten, "nap_du_lieu": ms_nap}

    # BFS: so sánh tập đỉnh đạt tới trong DO_SAU bước 
    (order, depth, _), ms_py = do(bfs, g, NGUON, DO_SAU)
    tap_py = set(order) - {NGUON}
    r, ms_aql_wall = do(aql.aql_bfs, co_so, NGUON, DO_SAU)
    tap_aql = {x["vertex"] for x in r["results"]}
    print(f"BFS  : Python {len(tap_py)} đỉnh, AQL {len(tap_aql)} đỉnh -> "
          f"{'KHỚP' if tap_py == tap_aql else 'KHÁC'}")
    ket_qua["bfs"] = (ms_py, r["elapsed_ms"])

    # DFS: chỉ đo thời gian (thứ tự AQL không bảo đảm giống Python) 
    _, ms_py = do(dfs, g, NGUON)
    r = aql.aql_dfs(co_so, NGUON, DO_SAU)
    ket_qua["dfs"] = (ms_py, r["elapsed_ms"])

    # Đường đi ngắn nhất tới đỉnh xa nhất (theo BFS toàn phần)
    _, depth_full, _ = bfs(g, NGUON)
    dich = max(depth_full, key=depth_full.get)
    (dist, prev), ms_dj = do(dijkstra, g, NGUON)
    (dist_bf, _, am), ms_bf = do(bellman_ford, g, NGUON)
    r = aql.aql_shortest_path(co_so, NGUON, dich, use_weight=True)
    tong_py = dist[dich]
    tong_aql = r.get("total_weight")
    khop = tong_aql is not None and abs(tong_py - tong_aql) < 1e-6
    print(f"Dijkstra {NGUON}->{dich}: Python {tong_py:.2f}, AQL {tong_aql} -> "
          f"{'KHỚP' if khop else 'KHÁC'}")
    print(f"Bellman-Ford cùng kết quả Dijkstra: "
          f"{'KHỚP' if abs(dist_bf[dich] - tong_py) < 1e-6 else 'KHÁC'}")
    ket_qua["dijkstra"] = (ms_dj, r["elapsed_ms"])
    ket_qua["bellman"] = (ms_bf, None)

    # Chu trình (AQL rất chậm khi dữ liệu lớn nên bỏ qua mức Lớn)
    cyc_py, ms_py = do(find_cycles, g)
    cyc_py = [c for c in cyc_py if len(c) - 1 <= 5]
    if ten != "Lớn":
        r = aql.aql_find_cycles(co_so, 2, 5)
        a = {frozenset(x["cycle"][:-1]) for x in r["results"]}
        p = {frozenset(c[:-1]) for c in cyc_py}
        print(f"Chu trình: Python {len(p)}, AQL {len(a)} -> {'KHỚP' if a == p else 'KHÁC'}")
        ket_qua["chu_trinh"] = (ms_py, r["elapsed_ms"])
    else:
        print("Chu trình: bỏ qua AQL ở mức Lớn")
        ket_qua["chu_trinh"] = (ms_py, None)

    # MST (đồ thị vô hướng): tổng trọng số của Kruskal và Prim phải bằng nhau 
    vs, es = graph_to_weighted_edges(g)
    kr, ms_kr = do(kruskal, vs, es)
    pr, ms_pr = do(prim, vs, es)
    print(f"MST  : Kruskal {kr['total_weight']:.2f}, Prim {pr['total_weight']:.2f} -> "
          f"{'KHỚP' if abs(kr['total_weight'] - pr['total_weight']) < 1e-6 else 'KHÁC'}")
    ket_qua["kruskal"] = (ms_kr, None)
    ket_qua["prim"] = (ms_pr, None)

    # Tô màu và Euler
    vs2, es2 = graph_to_edges(g)
    mau, ms_mau = do(greedy_coloring, vs2, es2)
    hop_le = all(mau[u] != mau[v] for u, v in es2 if u != v)
    print(f"Tô màu: {max(mau.values()) + 1} màu, hợp lệ: {hop_le}")
    ket_qua["to_mau"] = (ms_mau, None)
    eu, ms_eu = do(check_euler, vs2, es2)
    print("Euler:", eu["type"])
    ket_qua["euler"] = (ms_eu, None)

    # Hamilton: chỉ chạy trên vòng R (5 đỉnh), không chạy trên cả đồ thị
    vong = sorted(thong_ke["ring"])
    es_vong = [(u, v) for u in vong for v, _ in g[u] if v in vong]
    ham, ms_ham = do(find_hamiltonian_path, vong, es_vong, directed=True, cycle=True)
    print("Hamilton (vòng R):", ham)
    ket_qua["hamilton"] = (ms_ham, None)
    return ket_qua


def in_bang(cac_ket_qua):
    print("\n Bảng thời gian (ms): Python / AQL")
    print(f"{'Thuật toán':<14}" + "".join(f"{k['muc']:>22}" for k in cac_ket_qua))
    print(f"{'Nạp dữ liệu':<14}" + "".join(f"{k['nap_du_lieu']:>22.2f}" for k in cac_ket_qua))
    for khoa, ten in [("bfs", "BFS"), ("dfs", "DFS"), ("dijkstra", "Dijkstra"),
                      ("bellman", "Bellman-Ford"), ("kruskal", "Kruskal"),
                      ("prim", "Prim"), ("to_mau", "Tô màu"), ("euler", "Euler"),
                      ("hamilton", "Hamilton"), ("chu_trinh", "Chu trình")]:
        dong = f"{ten:<14}"
        for k in cac_ket_qua:
            py, aq = k[khoa]
            dong += f"{py:>11.2f} /{'-' if aq is None else format(aq, '.2f'):>8}  "
        print(dong)


def main():
    co_so = db.get_db()
    db.init_schema(co_so)
    ket_qua = [so_sanh_muc(co_so, *muc) for muc in CAC_MUC]
    in_bang(ket_qua)


if __name__ == "__main__":
    main()
