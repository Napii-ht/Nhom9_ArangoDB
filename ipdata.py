import random

IP_VERTEX = "ip_entities"
IP_EDGE = "ip_relations"
IP_GRAPH = "ip_graph"

KHOANG_TRONG_SO = {
    "invented": (2.0, 5.0),
    "owns": (2.0, 5.0),
    "cites": (3.0, 8.0),
    "assigned_to": (3.0, 8.0),
}

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi"]
DEM = ["Văn", "Thị", "Minh", "Quốc", "Hữu", "Thanh"]
TEN = ["An", "Bình", "Cường", "Dũng", "Hà", "Khoa", "Lan", "Mai", "Nam",
       "Phúc", "Quang", "Sơn", "Trang", "Việt"]
TEN_CTY = ["Alpha", "Beta", "Gamma", "Delta", "Sigma", "Omega", "Nova",
           "Vertex", "Helix", "Orion", "Titan", "Zenith"]


def tao_du_lieu(seed=7, so_ca_nhan=40, so_to_chuc=12, so_bang=80):
    rd = random.Random(seed)
    nut, canh = [], []

    def them_nut(key, loai, ten, is_shell=False):
        nut.append({"_key": key, "type": loai, "name": ten, "is_shell": is_shell})

    def them_canh(u, v, rel, w=None, **them):
        if w is None:
            lo, hi = KHOANG_TRONG_SO[rel]
            w = round(rd.uniform(lo, hi), 2)
        d = {"_from": f"{IP_VERTEX}/{u}", "_to": f"{IP_VERTEX}/{v}",
             "rel": rel, "weight": w}
        d.update(them)
        canh.append(d)

    # Dữ liệu thường
    ca_nhan = []
    for i in range(1, so_ca_nhan + 1):
        k = f"CN{i}"
        ca_nhan.append(k)
        them_nut(k, "person", f"{rd.choice(HO)} {rd.choice(DEM)} {rd.choice(TEN)}")
    to_chuc = []
    for i in range(1, so_to_chuc + 1):
        k = f"TC{i}"
        to_chuc.append(k)
        them_nut(k, "org", f"Công ty {TEN_CTY[(i - 1) % len(TEN_CTY)]}")

    def gan_chu_va_tac_gia(bs, toi_da=3):
        them_canh(rd.choice(to_chuc), bs, "owns")
        for p in rd.sample(ca_nhan, rd.randint(1, toi_da)):
            them_canh(p, bs, "invented")

    bang = []
    for i in range(1, so_bang + 1):
        k = f"BS{i}"
        them_nut(k, "patent", f"Sáng chế {k}")
        gan_chu_va_tac_gia(k)
        for j in rd.sample(range(1, i), min(i - 1, rd.randint(0, 3))):
            them_canh(k, f"BS{j}", "cites")         
        bang.append(k)

    da = set()
    while len(da) < 4:                                
        a, b = rd.sample(to_chuc, 2)
        if (a, b) not in da:
            da.add((a, b))
            them_canh(a, b, "assigned_to", patent=rd.choice(bang))

    # Mẫu gian lận 1: trích dẫn vòng tròn
    vong = []
    for k in range(1, 5):
        key = f"BS_VONG{k}"
        them_nut(key, "patent", f"Sáng chế vòng {k}")
        gan_chu_va_tac_gia(key, 2)
        vong.append(key)
    for k in range(4):
        them_canh(vong[k], vong[(k + 1) % 4], "cites")

    # Mẫu gian lận 2: chuyển nhượng qua công ty
    chuoi = ["TC_NGUON", "TC_BP1", "TC_BP2", "TC_BP3", "TC_DICH"]
    them_nut("TC_NGUON", "org", "Tập đoàn Nguồn")
    them_nut("TC_DICH", "org", "Tập đoàn Đích")
    for k in (1, 2, 3):
        them_nut(f"TC_BP{k}", "org", f"Công ty bình phong {k}", True)
    them_nut("BS_CHUYEN", "patent", "Sáng chế bị chuyển nhượng")
    them_canh("TC_NGUON", "BS_CHUYEN", "owns")
    them_canh(rd.choice(ca_nhan), "BS_CHUYEN", "invented")
    for a, b in zip(chuoi, chuoi[1:]):
        them_canh(a, b, "assigned_to", patent="BS_CHUYEN")

    # Mẫu gian lận 3: liên kết ẩn giữa hai cá nhân (không có cạnh trực tiếp)
    them_nut("CN_AN", "person", "Nguyễn Văn An")
    them_nut("CN_BAO", "person", "Trần Minh Bảo")
    them_nut("TC_TRUNG_GIAN", "org", "Công ty Trung Gian")
    them_nut("BS_AN", "patent", "Sáng chế của An")
    them_nut("BS_BAO", "patent", "Sáng chế của Bảo")
    them_canh("CN_AN", "BS_AN", "invented", 0.8)
    them_canh("TC_TRUNG_GIAN", "BS_AN", "owns", 0.9)
    them_canh("TC_TRUNG_GIAN", "BS_BAO", "owns", 0.6)
    them_canh("CN_BAO", "BS_BAO", "invented", 0.8)

    planted = {
        "vong": vong,
        "chuyen_nhuong": chuoi,
        "lien_ket_an": ("CN_AN", "CN_BAO"),
        "duong_an": ["CN_AN", "BS_AN", "TC_TRUNG_GIAN", "BS_BAO", "CN_BAO"],
    }
    return nut, canh, planted

def ket_noi(url, user, mat_khau, ten_db):
    """Kết nối, tự tạo database nếu chưa có."""
    from arango import ArangoClient
    client = ArangoClient(hosts=url)
    he_thong = client.db("_system", username=user, password=mat_khau)
    if not he_thong.has_database(ten_db):
        he_thong.create_database(ten_db)
    return client.db(ten_db, username=user, password=mat_khau)


def khoi_tao(db):
    if not db.has_collection(IP_VERTEX):
        db.create_collection(IP_VERTEX)
    if not db.has_collection(IP_EDGE):
        db.create_collection(IP_EDGE, edge=True)
    if not db.has_graph(IP_GRAPH):
        db.create_graph(IP_GRAPH, edge_definitions=[{
            "edge_collection": IP_EDGE,
            "from_vertex_collections": [IP_VERTEX],
            "to_vertex_collections": [IP_VERTEX],
        }])


def ghi_vao_db(db, nut, canh):
    khoi_tao(db)
    db.collection(IP_VERTEX).truncate()
    db.collection(IP_EDGE).truncate()
    db.collection(IP_VERTEX).insert_many(nut)
    db.collection(IP_EDGE).insert_many(canh)


def doc_tu_db(db):
    nut = {}
    for d in db.aql.execute("FOR v IN @@c RETURN v", bind_vars={"@@c": IP_VERTEX}):
        nut[d["_key"]] = d
    canh = []
    truy_van = ("FOR e IN @@c RETURN { _from: e._from, _to: e._to, "
                "rel: e.rel, weight: e.weight, patent: e.patent }")
    for e in db.aql.execute(truy_van, bind_vars={"@@c": IP_EDGE}):
        canh.append({
            "u": e["_from"].split("/", 1)[1],
            "v": e["_to"].split("/", 1)[1],
            "rel": e["rel"],
            "weight": 1.0 if e.get("weight") is None else float(e["weight"]),
            "patent": e.get("patent"),
        })
    return nut, canh


def doi_sang_bo_nho(nut_list, canh_list):
    """Dạng trong bộ nhớ giống doc_tu_db (dùng để thử không cần DB)."""
    nut = {d["_key"]: d for d in nut_list}
    canh = [{"u": e["_from"].split("/", 1)[1], "v": e["_to"].split("/", 1)[1],
             "rel": e["rel"], "weight": e["weight"], "patent": e.get("patent")}
            for e in canh_list]
    return nut, canh
