from typing import Dict, List, Tuple
from arango import ArangoClient
from arango.database import StandardDatabase
import config

DoThiKe = Dict[str, List[Tuple[str, float]]]


def get_db() -> StandardDatabase:
    bo_ket_noi = ArangoClient(hosts=config.ARANGO_URL)
    db_he_thong = bo_ket_noi.db(
        "_system",
        username=config.ARANGO_USER,
        password=config.ARANGO_PASSWORD,
    )

    if not db_he_thong.has_database(config.DB_NAME):
        db_he_thong.create_database(config.DB_NAME)

    return bo_ket_noi.db(
        config.DB_NAME,
        username=config.ARANGO_USER,
        password=config.ARANGO_PASSWORD,
    )


def init_schema(co_so_du_lieu: StandardDatabase) -> None:
    if not co_so_du_lieu.has_collection(config.VERTEX_COL):
        co_so_du_lieu.create_collection(config.VERTEX_COL)

    if not co_so_du_lieu.has_collection(config.EDGE_COL):
        co_so_du_lieu.create_collection(config.EDGE_COL, edge=True)

    if not co_so_du_lieu.has_graph(config.GRAPH_NAME):
        do_thi_arangodb = co_so_du_lieu.create_graph(config.GRAPH_NAME)
        do_thi_arangodb.create_edge_definition(
            edge_collection=config.EDGE_COL,
            from_vertex_collections=[config.VERTEX_COL],
            to_vertex_collections=[config.VERTEX_COL],
        )


def _lay_khoa_dinh(gia_tri_dinh: str) -> str:
    if "/" in gia_tri_dinh:
        return gia_tri_dinh.split("/")[-1]
    return gia_tri_dinh


def load_graph(co_so_du_lieu: StandardDatabase) -> Tuple[Dict[str, dict], DoThiKe]:
    """Đọc DB -> (nodes, adj) trong bộ nhớ.
    nodes: {key: document}
    adj:   {key: [(neighbor_key, weight), ...]}
    """
    cac_nut: Dict[str, dict] = {}
    for tai_lieu in co_so_du_lieu.aql.execute("FOR v IN @@col RETURN v",bind_vars={"@@col": config.VERTEX_COL},):
        khoa = tai_lieu["_key"]
        cac_nut[khoa] = tai_lieu

    danh_sach_ke: DoThiKe = {}
    for khoa in cac_nut:
        danh_sach_ke[khoa] = []

    for canh in co_so_du_lieu.aql.execute("FOR e IN @@col RETURN { _from: e._from, _to: e._to, weight: e[@w] }",bind_vars={"@@col": config.EDGE_COL, "w": config.WEIGHT_FIELD},):
        dinh_nguon = _lay_khoa_dinh(str(canh.get("_from", "")))
        dinh_dich = _lay_khoa_dinh(str(canh.get("_to", "")))

        trong_so_raw = canh.get("weight", 1.0)
        if trong_so_raw is None:
            trong_so = 1.0
        else:
            trong_so = float(trong_so_raw)

        if dinh_nguon in danh_sach_ke:
            danh_sach_ke[dinh_nguon].append((dinh_dich, trong_so))

    return cac_nut, danh_sach_ke
