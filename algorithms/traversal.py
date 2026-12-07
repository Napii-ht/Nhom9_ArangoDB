from collections import deque


def bfs(g, start, max_depth=None):
    """Duyệt BFS từ start. Trả về (order, depth, parent).
    """
    order = []
    depth = {start: 0}
    parent = {start: None}
    hangdoi = deque([start])

    while hangdoi:
        dinh = hangdoi.popleft()
        order.append(dinh)

        if max_depth is not None and depth[dinh] >= max_depth:
            continue

        for ke, _ in g.get(dinh, []):
            if ke not in depth:
                depth[ke] = depth[dinh] + 1
                parent[ke] = dinh
                hangdoi.append(ke)

    return order, depth, parent


def dfs(g, start):
    """Duyệt DFS từ start. Trả về (order, parent)."""
    order = []
    parent = {}
    visited = set()
    nganxep = [(start, None)]

    while nganxep:
        dinh, cha = nganxep.pop()
        if dinh in visited:
            continue

        visited.add(dinh)
        parent[dinh] = cha
        order.append(dinh)

        for ke, _ in reversed(g.get(dinh, [])):
            if ke not in visited:
                nganxep.append((ke, dinh))

    return order, parent


def find_cycles(g):
    """Tìm các chu trình trong đồ thị có hướng bằng DFS ba màu.
    0 (Trắng): chưa thăm; 1 (Xám): đang duyệt; 2 (Đen): đã duyệt xong.
    """
    CHUA_THAM = 0
    DANG_DUYET = 1
    DA_XONG = 2

    mau = {}
    danh_sach_chu_trinh = []
    chu_trinh_da_co = set()

    tap_dinh = set(g)
    for danh_sach_ke in g.values():
        for dinh_ke, _ in danh_sach_ke:
            tap_dinh.add(dinh_ke)

    def tham_dinh(dinh_hien_tai, duong_di):
        mau[dinh_hien_tai] = DANG_DUYET
        duong_di.append(dinh_hien_tai)

        for dinh_ke, _ in g.get(dinh_hien_tai, []):
            trang_thai = mau.get(dinh_ke, CHUA_THAM)

            if trang_thai == CHUA_THAM:
                tham_dinh(dinh_ke, duong_di)
            elif trang_thai == DANG_DUYET and dinh_ke in duong_di:
                vi_tri_bat_dau = duong_di.index(dinh_ke)
                doan_vong = duong_di[vi_tri_bat_dau:]
                chu_trinh = list(doan_vong) + [dinh_ke]

                # Tìm dạng chuẩn nhỏ nhất theo thứ tự từ điển để chống trùng chu trình
                cac_cach_xoay = []
                for buoc_xoay in range(len(doan_vong)):
                    mang_xoay = tuple(doan_vong[buoc_xoay:] + doan_vong[:buoc_xoay])
                    cac_cach_xoay.append(mang_xoay)

                khoa_chuan = min(cac_cach_xoay)
                if khoa_chuan not in chu_trinh_da_co:
                    chu_trinh_da_co.add(khoa_chuan)
                    danh_sach_chu_trinh.append(chu_trinh)

        duong_di.pop()
        mau[dinh_hien_tai] = DA_XONG

    for dinh in tap_dinh:
        if mau.get(dinh, CHUA_THAM) == CHUA_THAM:
            tham_dinh(dinh, [])

    return danh_sach_chu_trinh


def find_shell_transfers(
    g, source, target, shell_nodes, max_depth=5, min_weight=0
):
    """BFS tìm các đường đi từ source đến target chỉ đi qua các nút trong shell_nodes."""
    hangdoi = deque([(source, [source])])
    ket_qua = []

    while hangdoi:
        dinh_hien_tai, duong_di = hangdoi.popleft()
        so_buoc_da_di = len(duong_di) - 1

        if so_buoc_da_di >= max_depth:
            continue

        for dinh_ke, trong_so in g.get(dinh_hien_tai, []):
            if trong_so < min_weight:
                continue
            if dinh_ke in duong_di:
                continue

            if dinh_ke == target:
                # Chỉ nhận đường đi có đi qua ít nhất 1 công ty bình phong trung gian
                if len(duong_di) > 1:
                    ket_qua.append(duong_di + [dinh_ke])
                continue

            if dinh_ke in shell_nodes:
                hangdoi.append((dinh_ke, duong_di + [dinh_ke]))

    return ket_qua
