import time

import db
import data_gen
from algorithms.traversal import bfs, dfs, find_cycles
from algorithms.mst import kruskal, prim, graph_to_weighted_edges
from algorithms.special import (greedy_coloring, check_euler, find_hamiltonian_path,
                                graph_to_edges)

def do_thoi_gian(ten, ham, *args, **kwargs):
    t0 = time.perf_counter()
    kq = ham(*args, **kwargs)
    print(f"[{ten}] {time.perf_counter() - t0:.4f}s")
    return kq


def phat_hien_binh_phong(g, shell_nodes, max_depth=6, max_results=1000):
    """Chuỗi: nút thường -> (1+ công ty bình phong) -> nút thường."""
    shell_nodes = set(shell_nodes)
    ket_qua = []

    def di(duong_di):
        if len(ket_qua) >= max_results or len(duong_di) > max_depth:
            return
        for ke, _ in g.get(duong_di[-1], []):
            if ke in duong_di:
                continue
            if ke in shell_nodes:
                di(duong_di + [ke])
            elif len(duong_di) >= 2:
                ket_qua.append(duong_di + [ke])

    for dinh in g:
        if dinh not in shell_nodes:
            di([dinh])
    return ket_qua


def main():
    co_so = db.get_db()
    db.init_schema(co_so)
    thong_ke, mau = data_gen.generate(co_so, so_nut_binh_thuong=200,
                                      so_canh_nen=600, hat_giong=42)
    print("Đã ghi:", thong_ke["so_nut"], "đỉnh,", thong_ke["so_canh"], "cạnh")

    # 2. Đọc lại từ DB thành danh sách kề
    nodes, g = do_thoi_gian("load_graph", db.load_graph, co_so)

    # 3. Duyệt
    order, depth, _ = do_thoi_gian("BFS", bfs, g, "N0")
    print("  BFS thăm", len(order), "đỉnh, tầng sâu nhất:", max(depth.values()))
    order, _ = do_thoi_gian("DFS", dfs, g, "N0")
    print("  DFS thăm", len(order), "đỉnh")
    cycles = do_thoi_gian("find_cycles", find_cycles, g)
    print("  Số chu trình:", len(cycles), "->", cycles[:2])

    # 4. Cây khung nhỏ nhất (đồ thị vô hướng)
    vs, es = graph_to_weighted_edges(g)
    kr = do_thoi_gian("Kruskal", kruskal, vs, es)
    pr = do_thoi_gian("Prim", prim, vs, es)
    print("  Kruskal:", round(kr["total_weight"], 2), "liên thông:", kr["connected"])
    print("  Prim   :", round(pr["total_weight"], 2), "liên thông:", pr["connected"])

    # 5. Tô màu, Euler
    vs2, es2 = graph_to_edges(g)
    mau_dinh = do_thoi_gian("Greedy coloring", greedy_coloring, vs2, es2)
    print("  Số màu dùng:", max(mau_dinh.values()) + 1)
    print("  Euler:", check_euler(vs2, es2))

    # 6. Hamilton: chỉ chạy trên đồ thị con nhỏ (vòng R0..R4), không chạy trên cả đồ thị
    vong = sorted(thong_ke["ring"])
    es_vong = [(u, v) for u in vong for v, _ in g[u] if v in vong]
    print("  Hamilton (vòng R):",
          find_hamiltonian_path(vong, es_vong, directed=True, cycle=True))

    # 7. Mẫu gian lận đã gài
    chuoi = phat_hien_binh_phong(g, mau.shell_nodes)
    print("Chuỗi bình phong tìm được:", chuoi)
    print("Có chuỗi đã gài:", mau.shell_chains[0] in chuoi)


if __name__ == "__main__":
    main()
