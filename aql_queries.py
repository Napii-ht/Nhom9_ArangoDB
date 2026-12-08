import inspect
import time
from typing import Any, Dict, Optional
import config


def _node_key(doc_id_or_key: str) -> str:
    return doc_id_or_key.split("/", 1)[1] if "/" in doc_id_or_key else doc_id_or_key


def _vertex_id(node_key: str) -> str:
    return node_key if "/" in node_key else f"{config.VERTEX_COLLECTION}/{node_key}"


def _normalize_direction(direction: str) -> str:
    direction = direction.upper()
    return direction if direction in {"OUTBOUND", "INBOUND", "ANY"} else "OUTBOUND"


def _run_timed_aql(
    db,
    query: str,
    bind_vars: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    start = time.perf_counter()
    cursor = db.aql.execute(query, bind_vars=bind_vars or {})
    results = list(cursor)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return {
        "results": results,
        "count": len(results),
        "elapsed_ms": round(elapsed_ms, 3),
    }


def explain_query(
    db,
    query: str,
    bind_vars: Optional[Dict[str, Any]] = None,
    profile: bool = False,
) -> Dict[str, Any]:
    """Chạy EXPLAIN hoặc PROFILE cho một câu truy vấn AQL."""
    return db.aql.explain(
        query,
        bind_vars=bind_vars or {},
        all_plans=False,
        profile=profile,
    )


def aql_bfs(
    db,
    start_key: str,
    max_depth: int = 3,
    direction: str = "OUTBOUND",
) -> Dict[str, Any]:
    """Duyệt đồ thị theo chiều rộng (BFS) bằng AQL TRAVERSAL."""
    direction = _normalize_direction(direction)
    max_depth = max(1, int(max_depth))
    query = f"""
        FOR v, e, p IN 1..@max_depth {direction} @start_id GRAPH @graph_name
            OPTIONS {{ bfs: true, uniqueVertices: 'global' }}
            RETURN {{
                vertex: v._key,
                name: v.name,
                is_shell: v.is_shell,
                depth: LENGTH(p.edges),
                path: p.vertices[*]._key,
                weights: p.edges[*].weight
            }}
    """
    return _run_timed_aql(
        db,
        query,
        {
            "start_id": _vertex_id(start_key),
            "max_depth": max_depth,
            "graph_name": config.GRAPH_NAME,
        },
    )


def aql_dfs(
    db,
    start_key: str,
    max_depth: int = 3,
    direction: str = "OUTBOUND",
) -> Dict[str, Any]:
    """Duyệt đồ thị theo chiều sâu (DFS) bằng AQL TRAVERSAL."""
    direction = _normalize_direction(direction)
    max_depth = max(1, int(max_depth))
    query = f"""
        FOR v, e, p IN 1..@max_depth {direction} @start_id GRAPH @graph_name
            OPTIONS {{ bfs: false, uniqueVertices: 'path' }}
            RETURN {{
                vertex: v._key,
                name: v.name,
                is_shell: v.is_shell,
                depth: LENGTH(p.edges),
                path: p.vertices[*]._key,
                weights: p.edges[*].weight
            }}
    """
    return _run_timed_aql(
        db,
        query,
        {
            "start_id": _vertex_id(start_key),
            "max_depth": max_depth,
            "graph_name": config.GRAPH_NAME,
        },
    )


def aql_find_cycles(
    db,
    min_length: int = 2,
    max_length: int = 5,
) -> Dict[str, Any]:
    """Tìm các chu trình đơn có độ dài trong [min_length, max_length] quay về chính đỉnh xuất phát."""
    min_length = max(1, int(min_length))
    max_length = max(min_length, int(max_length))
    query = """
        FOR start IN @@v_col
            FILTER LENGTH(FOR e IN 1..1 OUTBOUND start._id GRAPH @graph_name LIMIT 1 RETURN 1) > 0
            FILTER LENGTH(FOR e IN 1..1 INBOUND start._id GRAPH @graph_name LIMIT 1 RETURN 1) > 0
            FOR v, e, p IN @min_len..@max_len OUTBOUND start._id GRAPH @graph_name
                FILTER v._id == start._id
                FILTER start._key == MIN(p.vertices[*]._key)
                FILTER COUNT(UNIQUE(p.vertices[*]._key)) == LENGTH(p.edges)
                RETURN {
                    start: start._key,
                    length: LENGTH(p.edges),
                    cycle: p.vertices[*]._key,
                    weights: p.edges[*].weight
                }
    """
    return _run_timed_aql(
        db,
        query,
        {
            "@v_col": config.VERTEX_COLLECTION,
            "min_len": min_length,
            "max_len": max_length,
            "graph_name": config.GRAPH_NAME,
        },
    )


def aql_shortest_path(
    db,
    start_key: str,
    target_key: str,
    direction: str = "OUTBOUND",
    use_weight: bool = False,
) -> Dict[str, Any]:
    """Tìm đường đi ngắn nhất từ start_key tới target_key bằng AQL SHORTEST_PATH."""
    direction = _normalize_direction(direction)
    weight_opt = (
        "OPTIONS { weightAttribute: 'weight', defaultWeight: 1 }"
        if use_weight
        else ""
    )
    query = f"""
        FOR v, e IN {direction} SHORTEST_PATH @start_id TO @target_id GRAPH @graph_name
            {weight_opt}
            RETURN {{ vertex: v._key, weight: e.weight }}
    """
    kq = _run_timed_aql(
        db,
        query,
        {
            "start_id": _vertex_id(start_key),
            "target_id": _vertex_id(target_key),
            "graph_name": config.GRAPH_NAME,
        },
    )
    dong = kq["results"]
    kq["path"] = [r["vertex"] for r in dong]
    kq["hops"] = max(len(dong) - 1, 0)
    kq["total_weight"] = sum((r["weight"] or 0) for r in dong[1:])
    return kq


def aql_k_shortest_paths(
    db,
    start_key: str,
    target_key: str,
    k: int = 3,
    direction: str = "OUTBOUND",
    use_weight: bool = True,
) -> Dict[str, Any]:
    """Tìm tối đa k đường đi ngắn nhất bằng K_SHORTEST_PATHS."""
    direction = _normalize_direction(direction)
    weight_opt = (
        "OPTIONS { weightAttribute: 'weight', defaultWeight: 1 }"
        if use_weight
        else ""
    )
    query = f"""
        FOR p IN {direction} K_SHORTEST_PATHS @start_id TO @target_id GRAPH @graph_name
            {weight_opt}
            LIMIT @k
            RETURN {{
                path: p.vertices[*]._key,
                weights: p.edges[*].weight,
                total_weight: SUM(p.edges[*].weight),
                hops: LENGTH(p.edges)
            }}
    """
    return _run_timed_aql(
        db,
        query,
        {
            "start_id": _vertex_id(start_key),
            "target_id": _vertex_id(target_key),
            "graph_name": config.GRAPH_NAME,
            "k": k,
        },
    )


def aql_degrees(db) -> Dict[str, Any]:
    """Tính bậc vào, bậc ra và tổng bậc của từng đỉnh để phục vụ sắp thứ tự tô màu."""
    query = """
        LET out_map = MERGE(
            FOR e IN @@e_col
                COLLECT src = e._from WITH COUNT INTO cnt
                RETURN { [src]: cnt }
        )
        LET in_map = MERGE(
            FOR e IN @@e_col
                COLLECT dst = e._to WITH COUNT INTO cnt
                RETURN { [dst]: cnt }
        )
        FOR v IN @@v_col
            LET out_deg = out_map[v._id] || 0
            LET in_deg = in_map[v._id] || 0
            LET total_deg = in_deg + out_deg
            SORT total_deg DESC, v._key ASC
            RETURN {
                key: v._key,
                in_degree: in_deg,
                out_degree: out_deg,
                total_degree: total_deg,
                is_shell: v.is_shell
            }
    """
    return _run_timed_aql(
        db,
        query,
        {
            "@v_col": config.VERTEX_COLLECTION,
            "@e_col": config.EDGE_COLLECTION,
        },
    )


def aql_euler_check(db) -> Dict[str, Any]:
    """Thống kê bậc đỉnh và điều kiện bậc cơ bản (có hướng & vô hướng) ở tầng truy vấn (chưa kiểm tra tính liên thông)."""
    deg_info = aql_degrees(db)
    rows = deg_info["results"]

    odd_undirected = [r["key"] for r in rows if r["total_degree"] % 2 == 1]
    unbalanced_directed = [
        {
            "key": r["key"],
            "in_degree": r["in_degree"],
            "out_degree": r["out_degree"],
        }
        for r in rows
        if r["in_degree"] != r["out_degree"]
    ]

    start_nodes = [
        r for r in unbalanced_directed if r["out_degree"] - r["in_degree"] == 1
    ]
    end_nodes = [
        r for r in unbalanced_directed if r["in_degree"] - r["out_degree"] == 1
    ]
    has_directed_trail = (
        len(rows) > 0
        and len(unbalanced_directed) == 2
        and len(start_nodes) == 1
        and len(end_nodes) == 1
    )

    return {
        "elapsed_ms": deg_info["elapsed_ms"],
        "vertex_count": len(rows),
        "odd_degree_vertices_undirected": odd_undirected,
        "has_undirected_euler_circuit": len(rows) > 0 and len(odd_undirected) == 0,
        "has_undirected_euler_trail": len(odd_undirected) == 2,
        "unbalanced_vertices_directed": unbalanced_directed,
        "has_directed_euler_circuit": len(rows) > 0 and len(unbalanced_directed) == 0,
        "has_directed_euler_trail": has_directed_trail,
    }
def aql_hamilton_candidates(
    db,
    start_key: str,
    max_vertices: int = 10,
) -> Dict[str, Any]:
    """Tìm đường đi/chu trình đơn độ dài n-1 trên đồ thị con nhỏ (giới hạn <= max_vertices đỉnh)."""
    count_res = list(
        db.aql.execute(
            "RETURN COUNT(@@v_col)",
            bind_vars={"@v_col": config.VERTEX_COLLECTION},
        )
    )
    n = count_res[0] if count_res else 0

    if n <= 1 or n > max_vertices:
        return {
            "results": [],
            "count": 0,
            "elapsed_ms": 0.0,
            "skipped_reason": f"Số đỉnh hiện tại ({n}) không hợp lệ hoặc vượt giới hạn ({max_vertices}).",
        }

    target_edges = n - 1
    query = """
        FOR v, e, p IN @target_edges..@target_edges OUTBOUND @start_id GRAPH @graph_name
            OPTIONS { uniqueVertices: 'path' }
            LET has_return = LENGTH(
                FOR x IN @@e_col
                    FILTER x._from == v._id AND x._to == @start_id
                    LIMIT 1
                    RETURN 1
            ) > 0
            RETURN {
                path: p.vertices[*]._key,
                is_hamilton_cycle: has_return,
                total_weight: SUM(p.edges[*].weight)
            }
    """
    return _run_timed_aql(
        db,
        query,
        {
            "start_id": _vertex_id(start_key),
            "target_edges": target_edges,
            "graph_name": config.GRAPH_NAME,
            "@e_col": config.EDGE_COLLECTION,
        },
    )


def run_pregel_pagerank(
    db,
    max_gss: int = 20,
    threshold: float = 0.0001,
    store: bool = False,
    timeout_sec: float = 30.0,
) -> Dict[str, Any]:
    """Chạy thử nghiệm Pregel PageRank trên named graph của ArangoDB."""
    start = time.perf_counter()
    sig = inspect.signature(db.pregel.create_job).parameters
    if "params" in sig:
        job_id = db.pregel.create_job(
            graph=config.GRAPH_NAME,
            algorithm="pagerank",
            params={
                "maxGSS": max_gss,
                "threshold": threshold,
                "store": store,
                "resultField": "pagerank",
            },
        )
    else:
        kwargs: Dict[str, Any] = {
            "store": store,
            "max_gss": max_gss,
            }
        if "algorithm_params" in sig:
            kwargs["algorithm_params"] = {"threshold": threshold}
        if "result_field" in sig:
            kwargs["result_field"] = "pagerank"
        elif "extra_params" in sig:
            kwargs["extra_params"] = {"resultField": "pagerank"}
        job_id = db.pregel.create_job(config.GRAPH_NAME, "pagerank", **kwargs)

    status = db.pregel.job(job_id)
    while status.get("state") in {"running", "scheduled", "pending"}:
        if (time.perf_counter() - start) > timeout_sec:
            break
        time.sleep(0.05)
        status = db.pregel.job(job_id)

    top_vertices = []
    if store and status.get("state") == "done":
        top_vertices = list(
            db.aql.execute(
                """
                FOR v IN @@v_col
                    FILTER v.pagerank != null
                    SORT v.pagerank DESC
                    LIMIT 10
                    RETURN {
                        key: v._key,
                        pagerank: v.pagerank,
                        is_shell: v.is_shell
                    }
                """,
                bind_vars={"@v_col": config.VERTEX_COLLECTION},
            )
        )

    elapsed_ms = (time.perf_counter() - start) * 1000
    return {
        "job_id": job_id,
        "state": status.get("state"),
        "gss": status.get("gss"),
        "elapsed_ms": round(elapsed_ms, 3),
        "top_vertices": top_vertices,
    }

