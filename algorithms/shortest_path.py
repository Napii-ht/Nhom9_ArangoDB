import heapq

VO_CUC = float("inf")


def _tat_ca_dinh(g):
    dinh = set(g)
    for ds in g.values():
        for v, _ in ds:
            dinh.add(v)
    return dinh


def truy_vet(prev, dich):
    """Dựng đường đi từ nguồn đến dich bằng bảng prev. Trả về None nếu không tới được."""
    if dich not in prev:
        return None
    duong = []
    while dich is not None:
        duong.append(dich)
        dich = prev[dich]
    duong.reverse()
    return duong


def dijkstra(g, source):
    """Dijkstra - đường đi ngắn nhất từ một nguồn, trọng số không âm.
    Nguyên lý: luôn chốt đỉnh chưa chốt có khoảng cách nhỏ nhất, rồi nới lỏng
               (relax) các cạnh đi ra từ nó. """
    for u in g:
        for _, w in g[u]:
            if w < 0:
                raise ValueError("Dijkstra không dùng được với trọng số âm, hãy dùng Bellman-Ford")

    dist = {v: VO_CUC for v in _tat_ca_dinh(g)}
    prev = {source: None}
    dist[source] = 0
    hang_uu_tien = [(0, source)]

    while hang_uu_tien:
        d, u = heapq.heappop(hang_uu_tien)
        if d > dist[u]:
            continue  # bản ghi cũ, đã có khoảng cách tốt hơn
        for v, w in g.get(u, []):
            if d + w < dist[v]:
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(hang_uu_tien, (dist[v], v))

    return dist, prev


def bellman_ford(g, source):
    """Bellman-Ford - đường đi ngắn nhất, cho phép trọng số âm.
    Nguyên lý: nới lỏng toàn bộ cạnh V-1 vòng. Nếu vòng thứ V vẫn còn cải thiện
               được thì có chu trình âm đi tới được từ nguồn.  """
    cac_dinh = _tat_ca_dinh(g)
    cac_canh = [(u, v, w) for u in g for v, w in g[u]]

    dist = {v: VO_CUC for v in cac_dinh}
    prev = {source: None}
    dist[source] = 0

    for _ in range(len(cac_dinh) - 1):
        co_doi = False
        for u, v, w in cac_canh:
            if dist[u] != VO_CUC and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u
                co_doi = True
        if not co_doi:
            break  # không còn cải thiện, dừng sớm

    co_chu_trinh_am = False
    for u, v, w in cac_canh:
        if dist[u] != VO_CUC and dist[u] + w < dist[v]:
            co_chu_trinh_am = True
            break

    return dist, prev, co_chu_trinh_am


# Đồ thị nhỏ để kiểm thử, độc lập với dữ liệu gian lận
DO_THI_THU = {
    "A": [("B", 1), ("C", 4)],
    "B": [("D", 2)],
    "C": [("D", 1), ("E", 3)],
    "D": [("F", 5)],
    "E": [("F", 2)],
    "F": [],
}

DO_THI_AM = {
    "A": [("B", 4), ("C", 5)],
    "B": [("C", -3)],
    "C": [("D", 2)],
    "D": [],
}

DO_THI_CHU_TRINH_AM = {
    "A": [("B", 1)],
    "B": [("C", -2)],
    "C": [("A", 0)],
}


def kiem_tra(ten, ket_qua, mong_doi):
    if ket_qua == mong_doi:
        print("ĐÚNG:", ten, "=", ket_qua)
    else:
        print("SAI :", ten, "- được", ket_qua, "- mong đợi", mong_doi)


if __name__ == "__main__":
    dist, prev = dijkstra(DO_THI_THU, "A")
    kiem_tra("Dijkstra dist F", dist["F"], 8)
    kiem_tra("Dijkstra đường đi F", truy_vet(prev, "F"), ["A", "B", "D", "F"])

    dist, prev, am = bellman_ford(DO_THI_THU, "A")
    kiem_tra("Bellman-Ford dist F (bằng Dijkstra)", dist["F"], 8)

    dist, prev, am = bellman_ford(DO_THI_AM, "A")
    kiem_tra("Bellman-Ford dist C (cạnh âm)", dist["C"], 1)
    kiem_tra("Bellman-Ford đường đi D", truy_vet(prev, "D"), ["A", "B", "C", "D"])

    kiem_tra("Chu trình âm", bellman_ford(DO_THI_CHU_TRINH_AM, "A")[2], True)

    try:
        dijkstra(DO_THI_AM, "A")
        print("SAI : Dijkstra phải báo lỗi với cạnh âm")
    except ValueError:
        print("ĐÚNG: Dijkstra báo lỗi với cạnh âm")
