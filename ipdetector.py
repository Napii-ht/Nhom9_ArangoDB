from algorithms.traversal import bfs, find_cycles
from algorithms.shortestpath import dijkstra, truy_vet
from algorithms.mst import kruskal, prim, graph_to_weighted_edges


def xay_ke(nut, canh, rels=None, vo_huong=False):
    g = {k: [] for k in nut}
    for e in canh:
        if rels is not None and e["rel"] not in rels:
            continue
        u, v, w = e["u"], e["v"], e["weight"]
        if u in g and v in g:
            g[u].append((v, w))
            if vo_huong:
                g[v].append((u, w))
    return g


def phat_hien_trich_dan_vong(nut, canh):
    return find_cycles(xay_ke(nut, canh, {"cites"}))


def phat_hien_chuyen_nhuong(nut, canh, toi_da_buoc=6):
    g = xay_ke(nut, canh, {"assigned_to"})
    shell = {k for k, d in nut.items() if d.get("is_shell")}
    ket_qua = []
    for nguon, ds in g.items():
        if nguon in shell or not any(v in shell for v, _ in ds):
            continue
        con = {u: g[u] for u in shell}
        con[nguon] = ds
        order, depth, parent = bfs(con, nguon, toi_da_buoc)
        for dich in order:
            if dich == nguon or dich in shell or depth[dich] < 2:
                continue
            duong, x = [], dich
            while x is not None:
                duong.append(x)
                x = parent[x]
            ket_qua.append(duong[::-1])
    return ket_qua


def khoang_cach_cap(nut, canh, a, b):
    g = xay_ke(nut, canh, None, True)
    dist, prev = dijkstra(g, a)
    truc_tiep = any(v == b for v, _ in g[a])
    d = dist.get(b, float("inf"))
    return {"khoang_cach": d, "truc_tiep": truc_tiep,
            "duong": truy_vet(prev, b) if d != float("inf") else None}


def lien_ket_an(nut, canh, nguon, nguong=4.0):
    g = xay_ke(nut, canh, None, True)
    dist, prev = dijkstra(g, nguon)
    ke = {v for v, _ in g[nguon]}
    loai = nut[nguon]["type"]
    kq = []
    for dich, d in dist.items():
        if dich == nguon or d > nguong or dich in ke or nut[dich]["type"] != loai:
            continue
        duong = truy_vet(prev, dich)
        if len(duong) - 1 < 3:
            continue
        kq.append({"dich": dich, "khoang_cach": round(d, 2), "duong": duong})
    return sorted(kq, key=lambda r: r["khoang_cach"])


def thu_thap_nghi_van(nut, canh, nguong=4.0):
    vong = {n for c in phat_hien_trich_dan_vong(nut, canh) for n in c}
    cn = {n for c in phat_hien_chuyen_nhuong(nut, canh) for n in c}
    an = set()
    for p in [k for k, d in nut.items() if d["type"] == "person"]:
        for r in lien_ket_an(nut, canh, p, nguong):
            an.update(r["duong"])
    return {"vong": vong, "chuyen_nhuong": cn, "lien_ket_an": an}


def mo_rong(canh, tap):
    moi = set(tap)
    for e in canh:
        if e["u"] in tap:
            moi.add(e["v"])
        if e["v"] in tap:
            moi.add(e["u"])
    return moi


def _thanh_phan(con):
    da_tham, ds = set(), []
    for goc in con:
        if goc in da_tham:
            continue
        order, _, _ = bfs(con, goc)
        da_tham.update(order)
        ds.append(order)
    return ds


def bo_khung(nut, canh, tap_nut, thuat_toan="Kruskal"):
    g = xay_ke(nut, canh, None, True)
    con = {u: [(v, w) for v, w in g[u] if v in tap_nut] for u in tap_nut if u in g}
    vs, es = graph_to_weighted_edges(con)
    if thuat_toan == "Kruskal":
        kq = kruskal(vs, es)
        ds, tong = [(a, b, w) for a, b, w in kq["mst_edges"]], kq["total_weight"]
    else:
        ds, tong = [], 0.0
        for tp in _thanh_phan(con):
            tp_set = set(tp)
            es_tp = [e for e in es if e[0] in tp_set and e[1] in tp_set]
            kq = prim(tp, es_tp)
            ds += [(a, b, w) for a, b, w in kq["mst_edges"]]
            tong += kq["total_weight"]
    return {"canh": ds, "tong": tong,
            "so_thanh_phan": len(_thanh_phan(con)),
            "lien_thong": len(ds) == len(vs) - 1}
