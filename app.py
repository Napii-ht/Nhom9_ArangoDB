import time
from collections import Counter
import streamlit as st
import ip_aql
import ip_data
import ip_detectors as dt
import ip_viz

try:
    import config
except Exception:
    config = None


def mac_dinh(ten, gia_tri):
    return getattr(config, ten, gia_tri) if config else gia_tri


st.set_page_config(page_title="Phát hiện gian lận SHTT", layout="wide")
for k, v in {"db": None, "nut": {}, "canh": [], "log": [], "kq": {}}.items():
    st.session_state.setdefault(k, v)


def ghi_log(msg):
    st.session_state["log"].append(f"[{time.strftime('%H:%M:%S')}] {msg}")


def tai_lai():
    nut, canh = ip_data.doc_tu_db(st.session_state["db"])
    st.session_state["nut"], st.session_state["canh"] = nut, canh
    st.session_state["kq"] = {}
    ghi_log(f"Đọc từ ArangoDB bằng AQL: {len(nut)} đỉnh, {len(canh)} cạnh")


def hien(khoa):
    kq = st.session_state["kq"].get(khoa)
    if not kq:
        st.caption("Chưa chạy. Bấm nút phía trên.")
        return
    c1, c2, c3 = st.columns(3)
    c1.metric("Python (ms)", f'{kq["ms_py"]:.2f}')
    c2.metric("AQL (ms)", "—" if kq["ms_aql"] is None else f'{kq["ms_aql"]:.2f}')
    c3.metric(kq.get("nhan_khop", "Đối chiếu AQL"),
              {True: "KHỚP", False: "KHÁC", None: "—"}[kq["khop"]])
    st.markdown(kq["ket_luan"])
    if kq.get("loi_aql"):
        st.warning("Phần AQL gặp lỗi (Python vẫn chạy bình thường): " + kq["loi_aql"])
    st.graphviz_chart(kq["dot"])
    if kq["bang"]:
        st.dataframe(kq["bang"])
    if kq.get("query"):
        with st.expander("Câu AQL đối chiếu"):
            st.code(kq["query"], language="sql")
            st.json(kq["bind"])
        with st.expander("EXPLAIN"):
            st.json(kq["explain"])


def chay_aql(kq, ham, so_khop):
    try:
        r = ham()
        kq.update(ms_aql=r["elapsed_ms"], khop=so_khop(r), query=r["query"], bind=r["bind"],
                  explain=ip_aql.explain(st.session_state["db"], r["query"], r["bind"]))
        ghi_log(f'AQL xong trong {r["elapsed_ms"]} ms, đối chiếu: '
                f'{"KHỚP" if kq["khop"] else "KHÁC"}')
    except Exception as ex:
        kq["loi_aql"] = str(ex)
        ghi_log("AQL lỗi: " + str(ex)[:200])


with st.sidebar:
    st.header("Kết nối ArangoDB")
    url = st.text_input("URL", mac_dinh("ARANGO_URL", "http://localhost:8529"))
    user = st.text_input("Tài khoản", mac_dinh("ARANGO_USER", "root"))
    mat_khau = st.text_input("Mật khẩu", mac_dinh("ARANGO_PASSWORD", ""), type="password")
    ten_db = st.text_input("Database", mac_dinh("DB_NAME", "nhom9_graph"))
    if st.button("Kết nối"):
        try:
            db = ip_data.ket_noi(url, user, mat_khau, ten_db)
            ip_data.khoi_tao(db)
            st.session_state["db"] = db
            ghi_log(f"Kết nối thành công tới {ten_db}")
            tai_lai()
        except Exception as ex:
            st.error(f"Không kết nối được: {ex}")
            ghi_log("Kết nối lỗi: " + str(ex)[:200])
    st.write("Trạng thái:", "đã kết nối" if st.session_state["db"] else "chưa kết nối")

    st.divider()
    st.subheader("Dữ liệu giả lập")
    st.caption(f"Ghi vào collection {ip_data.IP_VERTEX} và {ip_data.IP_EDGE}.")
    xac_nhan = st.checkbox("Đồng ý xóa dữ liệu cũ của 2 collection này")
    if st.button("Nạp dữ liệu giả lập", disabled=not (xac_nhan and st.session_state["db"])):
        nut_l, canh_l, _ = ip_data.tao_du_lieu()
        ip_data.ghi_vao_db(st.session_state["db"], nut_l, canh_l)
        ghi_log(f"Đã ghi {len(nut_l)} đỉnh, {len(canh_l)} cạnh (có cài sẵn 3 mẫu gian lận)")
        tai_lai()
    if st.session_state["db"] and st.button("Tải lại từ ArangoDB"):
        tai_lai()

# Trang chính 
st.title("Phát hiện gian lận trong sở hữu trí tuệ")
st.caption("Demo mô phỏng minh họa trên dữ liệu giả lập, không phải dữ liệu thật.")
nut, canh = st.session_state["nut"], st.session_state["canh"]
if not nut:
    st.info("Kết nối ArangoDB và nạp dữ liệu giả lập ở thanh bên để bắt đầu.")
    st.stop()

dem_nut = Counter(d["type"] for d in nut.values())
dem_canh = Counter(e["rel"] for e in canh)
cot = st.columns(7)
for c, (ten, n) in zip(cot, [("Cá nhân", dem_nut["person"]), ("Tổ chức", dem_nut["org"]),
                             ("Bằng sáng chế", dem_nut["patent"]), ("invented", dem_canh["invented"]),
                             ("owns", dem_canh["owns"]), ("cites", dem_canh["cites"]),
                             ("assigned_to", dem_canh["assigned_to"])]):
    c.metric(ten, n)

tab1, tab2, tab3, tab4 = st.tabs(["1. Trích dẫn vòng tròn (DFS)",
                                  "2. Chuyển nhượng (BFS)",
                                  "3. Liên kết ẩn (Dijkstra)",
                                  "4. Bộ khung quan hệ (Prim/Kruskal)"])
db = st.session_state["db"]

# Tab 1: DFS 
with tab1:
    st.markdown("Mẫu: các bằng sáng chế trích dẫn lẫn nhau theo vòng để nâng cao giá trị.  \n"
                "Thuật toán: DFS trên các cạnh `cites`; gặp đỉnh đang xám là có vòng.")
    if st.button("Phát hiện trích dẫn vòng tròn", key="b1"):
        t0 = time.perf_counter()
        cycles = [c for c in dt.phat_hien_trich_dan_vong(nut, canh) if len(c) - 1 <= 6]
        ms_py = (time.perf_counter() - t0) * 1000
        ghi_log(f"DFS: {len(cycles)} vòng trích dẫn, {ms_py:.2f} ms")
        tap = {n for c in cycles for n in c}
        do = [p for c in cycles for p in zip(c, c[1:])]
        kq = dict(ms_py=ms_py, ms_aql=None, khop=None, loi_aql=None, query=None,
                  ket_luan=("Phát hiện **%d** vòng: " % len(cycles)
                            + "; ".join(" → ".join(c) for c in cycles)) if cycles
                  else "Không phát hiện vòng trích dẫn.",
                  dot=ip_viz.ve_dot(nut, canh, ip_viz.lan_can(canh, tap), tap, do),
                  bang=[{"vòng": " → ".join(c), "độ dài": len(c) - 1} for c in cycles])
        py_set = {frozenset(c[:-1]) for c in cycles}
        chay_aql(kq, lambda: ip_aql.aql_vong(db),
                 lambda r: {frozenset(x[:-1]) for x in r["results"]} == py_set)
        st.session_state["kq"]["vong"] = kq
    hien("vong")

# Tab 2: BFS 
with tab2:
    st.markdown("Mẫu:quyền sáng chế được chuyển qua nhiều công ty để che giấu bên nhận cuối.  \n"
                "Thuật toán: BFS theo tầng trên cạnh `assigned_to`, chỉ mở rộng qua công ty trung gian.")
    toi_da = st.slider("Số bước tối đa", 2, 8, 6, key="s2")
    if st.button("Phát hiện chuyển nhượng qua công ty", key="b2"):
        t0 = time.perf_counter()
        chuoi = dt.phat_hien_chuyen_nhuong(nut, canh, toi_da)
        ms_py = (time.perf_counter() - t0) * 1000
        ghi_log(f"BFS: {len(chuoi)} chuỗi chuyển nhượng, {ms_py:.2f} ms")
        tap = {n for c in chuoi for n in c}
        do = [p for c in chuoi for p in zip(c, c[1:])]
        kq = dict(ms_py=ms_py, ms_aql=None, khop=None, loi_aql=None, query=None,
                  ket_luan=("Phát hiện **%d** chuỗi: " % len(chuoi)
                            + "; ".join(" → ".join(c) for c in chuoi)) if chuoi
                  else "Không phát hiện chuỗi chuyển nhượng.",
                  dot=ip_viz.ve_dot(nut, canh, ip_viz.lan_can(canh, tap, 10), tap, do),
                  bang=[{"nguồn": c[0], "đích": c[-1], "số bước": len(c) - 1,
                         "đường đi": " → ".join(c)} for c in chuoi])
        py_set = {(c[0], c[-1]) for c in chuoi}
        chay_aql(kq, lambda: ip_aql.aql_chuyen_nhuong(db),
                 lambda r: {(x[0], x[-1]) for x in r["results"]} == py_set)
        st.session_state["kq"]["bp"] = kq
    hien("bp")

#Tab 3: Dijkstra
with tab3:
    st.markdown("Mẫu: hai thực thể không có quan hệ trực tiếp nhưng nối với nhau qua chuỗi trung gian.  \n"
                "Thuật toán: Dijkstra trên đồ thị vô hướng, trọng số nhỏ = quan hệ chặt. "
                "Nghi vấn khi không có cạnh trực tiếp, đường đi ≥ 3 bước và tổng trọng số ≤ ngưỡng.")
    nguoi = sorted(k for k, d in nut.items() if d["type"] == "person")
    ca, cb, cn = st.columns(3)
    a = ca.selectbox("Cá nhân thứ nhất", nguoi,
                     index=nguoi.index("CN_AN") if "CN_AN" in nguoi else 0)
    b = cb.selectbox("Cá nhân thứ hai", nguoi,
                     index=nguoi.index("CN_BAO") if "CN_BAO" in nguoi else min(1, len(nguoi) - 1))
    nguong = cn.slider("Ngưỡng trọng số", 1.0, 10.0, 4.0, 0.5)
    if st.button("Tìm liên kết ẩn", key="b3"):
        t0 = time.perf_counter()
        cap = dt.khoang_cach_cap(nut, canh, a, b)
        ds = dt.lien_ket_an(nut, canh, a, nguong)
        ms_py = (time.perf_counter() - t0) * 1000
        duong = cap["duong"] or []
        an = (cap["duong"] is not None and cap["khoang_cach"] <= nguong
              and len(duong) - 1 >= 3 and not cap["truc_tiep"])
        ghi_log(f"Dijkstra {a}->{b}: {cap['khoang_cach']:.2f}, {ms_py:.2f} ms, nghi vấn={an}")
        if not duong:
            mo_ta = "Hai cá nhân không có đường nối."
        else:
            mo_ta = (f"Khoảng cách **{cap['khoang_cach']:.2f}** qua **{len(duong) - 1}** bước: "
                     + " → ".join(duong) + ("  \n Nghi vấn: liên kết ẩn." if an
                                           else "  \nKhông thỏa điều kiện nghi vấn."))
        kq = dict(ms_py=ms_py, ms_aql=None, khop=None, loi_aql=None, query=None, ket_luan=mo_ta,
                  dot=ip_viz.ve_dot(nut, canh, set(duong), set(duong) if an else (),
                                    list(zip(duong, duong[1:])) if an else ()),
                  bang=[{"đích": r["dich"], "khoảng cách": r["khoang_cach"],
                         "đường đi": " → ".join(r["duong"])} for r in ds])
        if duong:
            chay_aql(kq, lambda: ip_aql.aql_lien_ket(db, a, b),
                     lambda r: r["tong_trong_so"] is not None
                     and abs(r["tong_trong_so"] - cap["khoang_cach"]) < 1e-6)
        st.session_state["kq"]["an"] = kq
    hien("an")

# Tab 4: Prim / Kruskal
with tab4:
    st.markdown("Mục đích: rút ra bộ khung quan hệ mạnh nhất của cụm nghi vấn (trọng số nhỏ = chặt).  \n"
                "Thuật toán: Kruskal (Union-Find) hoặc Prim (min-heap) trên đồ thị con vô hướng. "
                "AQL không có hàm cây khung nhỏ nhất nên không có đối chiếu AQL; "
                "thay vào đó đối chiếu Prim với Kruskal.")
    chon = st.multiselect("Gộp đỉnh nghi vấn từ",
                          ["Trích dẫn vòng tròn", "Chuyển nhượng bình phong", "Liên kết ẩn"],
                          default=["Trích dẫn vòng tròn", "Chuyển nhượng bình phong", "Liên kết ẩn"])
    c1, c2, c3 = st.columns(3)
    mo_rong = c1.checkbox("Mở rộng thêm 1 bước lân cận")
    thuat = c2.radio("Thuật toán hiển thị", ["Kruskal", "Prim"], horizontal=True)
    nguong4 = c3.slider("Ngưỡng liên kết ẩn", 1.0, 10.0, 4.0, 0.5, key="s4")
    if st.button("Dựng bộ khung quan hệ", key="b4"):
        nghi = dt.thu_thap_nghi_van(nut, canh, nguong4)
        khoa = {"Trích dẫn vòng tròn": "vong", "Chuyển nhượng bình phong": "chuyen_nhuong",
                "Liên kết ẩn": "lien_ket_an"}
        tap_do = set().union(*[nghi[khoa[c]] for c in chon]) if chon else set()
        tap = dt.mo_rong(canh, tap_do) if mo_rong else set(tap_do)
        if not tap:
            st.session_state["kq"].pop("mst", None)
            st.warning("Không có đỉnh nghi vấn nào để dựng bộ khung.")
        else:
            t0 = time.perf_counter()
            kr = dt.bo_khung(nut, canh, tap, "Kruskal")
            ms_kr = (time.perf_counter() - t0) * 1000
            t0 = time.perf_counter()
            pr = dt.bo_khung(nut, canh, tap, "Prim")
            ms_pr = (time.perf_counter() - t0) * 1000
            ch, ms = (kr, ms_kr) if thuat == "Kruskal" else (pr, ms_pr)
            ghi_log(f"{thuat}: {len(tap)} đỉnh, {len(ch['canh'])} cạnh, tổng {ch['tong']:.2f}, {ms:.2f} ms")
            kq = dict(ms_py=ms, ms_aql=None, loi_aql=None, query=None,
                      khop=abs(kr["tong"] - pr["tong"]) < 1e-6, nhan_khop="Prim = Kruskal",
                      ket_luan=(f"Cụm **{len(tap)}** thực thể ({kr['so_thanh_phan']} thành phần liên thông), "
                                f"bộ khung **{len(ch['canh'])}** cạnh, tổng trọng số **{ch['tong']:.2f}** "
                                f"(Kruskal {kr['tong']:.2f} / {ms_kr:.2f} ms; Prim {pr['tong']:.2f} / {ms_pr:.2f} ms)."),
                      dot=ip_viz.ve_dot(nut, canh, tap, tap_do, [(a_, b_) for a_, b_, _ in ch["canh"]]),
                      bang=[{"từ": a_, "đến": b_, "trọng số": w_}
                            for a_, b_, w_ in sorted(ch["canh"], key=lambda x: x[2])])
            st.session_state["kq"]["mst"] = kq
    hien("mst")

with st.expander("Nhật ký (log)", expanded=True):
    st.code("\n".join(st.session_state["log"][-60:]) or "(trống)")
