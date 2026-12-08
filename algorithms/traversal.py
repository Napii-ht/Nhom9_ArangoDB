import sys
from collections import deque

sys.setrecursionlimit(20000)  # cho phép đệ quy sâu hơn (mặc định chỉ ~1000)


def bfs(g, start, max_depth=None):
    """BFS - duyệt theo tầng"""
    order = []
    depth = {start: 0}
    parent = {start: None}
    hang_doi = deque([start])

    while hang_doi:
        dinh = hang_doi.popleft()
        order.append(dinh)
        if max_depth is not None and depth[dinh] >= max_depth:
            continue
        for ke, _ in g.get(dinh, []):
            if ke not in depth:
                depth[ke] = depth[dinh] + 1
                parent[ke] = dinh
                hang_doi.append(ke)

    return order, depth, parent


def dfs(g, start):
    """DFS - duyệt theo chiều sâu."""
    order = []
    parent = {}
    visited = set()
    ngan_xep = [(start, None)]

    while ngan_xep:
        dinh, cha = ngan_xep.pop()
        if dinh in visited:
            continue
        visited.add(dinh)
        parent[dinh] = cha
        order.append(dinh)
        for ke, _ in reversed(g.get(dinh, [])):
            if ke not in visited:
                ngan_xep.append((ke, dinh))

    return order, parent


def find_cycles(g):
    """Tìm chu trình (đồ thị có hướng) bằng DFS ba màu.
    Nguyên lý: 0 = chưa thăm, 1 = đang đi, 2 = xong"""
    mau = {}
    duong_di = []
    ket_qua = []

    def tham(dinh):
        mau[dinh] = 1
        duong_di.append(dinh)
        for ke, _ in g.get(dinh, []):
            if mau.get(ke, 0) == 0:
                tham(ke)
            elif mau[ke] == 1:
                vi_tri = duong_di.index(ke)
                ket_qua.append(duong_di[vi_tri:] + [ke])
        duong_di.pop()
        mau[dinh] = 2

    for dinh in list(g):
        if mau.get(dinh, 0) == 0:
            tham(dinh)

    return ket_qua


# Đồ thị nhỏ để kiểm thử, độc lập với dữ liệu gian lận
DO_THI_THU = {
    "A": [("B", 1), ("C", 4)],
    "B": [("D", 2)],
    "C": [("D", 1), ("E", 3)],
    "D": [("F", 5)],
    "E": [("F", 2)],
    "F": [],
}

DO_THI_CHU_TRINH = {
    "A": [("B", 1)],
    "B": [("C", 1)],
    "C": [("A", 1), ("D", 1)],
    "D": [("E", 1)],
    "E": [("D", 1)],
}


def kiem_tra(ten, ket_qua, mong_doi):
    if ket_qua == mong_doi:
        print("ĐÚNG:", ten, "=", ket_qua)
    else:
        print("SAI :", ten, "- được", ket_qua, "- mong đợi", mong_doi)


if __name__ == "__main__":
    kiem_tra("BFS", bfs(DO_THI_THU, "A")[0], ["A", "B", "C", "D", "E", "F"])
    kiem_tra("DFS", dfs(DO_THI_THU, "A")[0], ["A", "B", "D", "F", "C", "E"])
    kiem_tra("Chu trình (không có)", find_cycles(DO_THI_THU), [])
    kiem_tra("Chu trình (có)", find_cycles(DO_THI_CHU_TRINH),
             [["A", "B", "C", "A"], ["D", "E", "D"]])
