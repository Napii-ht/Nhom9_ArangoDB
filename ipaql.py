import time

from ip_data import IP_VERTEX, IP_EDGE

Q_VONG = """
FOR s IN @@v
    FILTER s.type == 'patent'
    FOR v, e, p IN 1..6 OUTBOUND s._id @@e
        FILTER p.edges[*].rel ALL == 'cites'
        FILTER v._id == s._id
        FILTER s._key == MIN(p.vertices[*]._key)
        FILTER LENGTH(UNIQUE(p.vertices[*]._key)) == LENGTH(p.edges)
        RETURN p.vertices[*]._key
"""

Q_CHUYEN_NHUONG = """
FOR s IN @@v
    FILTER s.type == 'org' AND s.is_shell == false
    FOR v, e, p IN 2..6 OUTBOUND s._id @@e
        FILTER p.edges[*].rel ALL == 'assigned_to'
        FILTER v.type == 'org' AND v.is_shell == false AND v._id != s._id
        LET trung_gian = (
            FOR i IN 1..(LENGTH(p.vertices) - 2) RETURN p.vertices[i].is_shell
        )
        FILTER trung_gian ALL == true
        RETURN p.vertices[*]._key
"""

Q_LIEN_KET_AN = """
FOR v, e IN ANY SHORTEST_PATH @a TO @b @@e
    OPTIONS { weightAttribute: 'weight', defaultWeight: 1 }
    RETURN { vertex: v._key, weight: e.weight }
"""


def _chay(db, query, bind):
    t0 = time.perf_counter()
    dong = list(db.aql.execute(query, bind_vars=bind))
    ms = (time.perf_counter() - t0) * 1000
    return {"results": dong, "elapsed_ms": round(ms, 3), "query": query.strip(), "bind": bind}


def aql_vong(db):
    return _chay(db, Q_VONG, {"@v": IP_VERTEX, "@e": IP_EDGE})


def aql_chuyen_nhuong(db):
    return _chay(db, Q_CHUYEN_NHUONG, {"@v": IP_VERTEX, "@e": IP_EDGE})


def aql_lien_ket(db, a, b):
    kq = _chay(db, Q_LIEN_KET_AN,
               {"a": f"{IP_VERTEX}/{a}", "b": f"{IP_VERTEX}/{b}", "@e": IP_EDGE})
    dong = kq["results"]
    kq["duong"] = [r["vertex"] for r in dong]
    kq["tong_trong_so"] = round(sum((r["weight"] or 0) for r in dong[1:]), 6) if dong else None
    return kq


def explain(db, query, bind):
    """EXPLAIN: chi phí ước lượng, các node của kế hoạch, luật tối ưu đã áp dụng."""
    res = db.aql.explain(query, bind_vars=bind)
    ke_hoach = res.get("plan", res) if isinstance(res, dict) else res[0]
    return {
        "estimatedCost": ke_hoach.get("estimatedCost"),
        "estimatedNrItems": ke_hoach.get("estimatedNrItems"),
        "cac_node": [n.get("type") for n in ke_hoach.get("nodes", [])],
        "luat_toi_uu": ke_hoach.get("rules", []),
    }
