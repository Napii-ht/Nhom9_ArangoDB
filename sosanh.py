"""Mục 3.6: so sánh kết quả Python với AQL và đo thời gian ở 3 mức dữ liệu."""
import time

import db
import data_gen
import aql_queries as aql
from algorithms.traversal import bfs, dfs, find_cycles
from algorithms.shortpath import dijkstra, bellman_ford

# (số nút thường, số cạnh nền). Không đặt mức quá lớn vì find_cycles Python dùng đệ quy.
CAC_MUC = [("Nhỏ", 200, 600), ("Vừa", 1000, 3000), ("Lớn", 5000, 15000)]
NGUON = "N0"
DO_SAU = 3


def do(ham, *args, **kwargs):
    t0 = time.perf_counter()
    kq = ham(*args, **kwargs)
    return kq, (time.perf_counter() - t0) * 1000  # mili giây


def so_sanh_muc(co_so, ten, so_nut, so_canh):
    print(f"\n===== Mức {ten}: {so_nut} nút, {so_canh} cạnh nền =====")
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

    # DFS: chỉ đo thời gian 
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
        print("Chu trình: bỏ qua AQL ở mức Lớn (quá chậm)")
        ket_qua["chu_trinh"] = (ms_py, None)
    return ket_qua


def in_bang(cac_ket_qua):
    print("\n===== BẢNG THỜI GIAN (ms): Python / AQL =====")
    print(f"{'Thuật toán':<12}" + "".join(f"{k['muc']:>22}" for k in cac_ket_qua))
    print(f"{'Nạp dữ liệu':<12}" + "".join(f"{k['nap_du_lieu']:>22.2f}" for k in cac_ket_qua))
    for khoa, ten in [("bfs", "BFS"), ("dfs", "DFS"), ("dijkstra", "Dijkstra"),
                      ("bellman", "Bellman-Ford"), ("chu_trinh", "Chu trình")]:
        dong = f"{ten:<12}"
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
