from ipdata import tao_du_lieu, doi_sang_bo_nho
import ipdetectors as dt
import ipviz


def _du_lieu():
    nut_l, canh_l, planted = tao_du_lieu(seed=7)
    nut, canh = doi_sang_bo_nho(nut_l, canh_l)
    return nut, canh, planted


def test_trich_dan_vong():
    nut, canh, planted = _du_lieu()
    cycles = dt.phat_hien_trich_dan_vong(nut, canh)
    assert len(cycles) == 1
    assert set(cycles[0][:-1]) == set(planted["vong"])


def test_chuyen_nhuong_binh_phong():
    nut, canh, planted = _du_lieu()
    chuoi = dt.phat_hien_chuyen_nhuong(nut, canh)
    assert chuoi == [planted["chuyen_nhuong"]]


def test_lien_ket_an():
    nut, canh, planted = _du_lieu()
    a, b = planted["lien_ket_an"]
    kq = dt.lien_ket_an(nut, canh, a, 4.0)
    assert [r["dich"] for r in kq] == [b]
    assert kq[0]["duong"] == planted["duong_an"]
    assert kq[0]["khoang_cach"] == 3.1
    cap = dt.khoang_cach_cap(nut, canh, a, b)
    assert cap["truc_tiep"] is False


def test_khong_co_lien_ket_an_gia():
    nut, canh, planted = _du_lieu()
    tat_ca = []
    for p in [k for k, d in nut.items() if d["type"] == "person"]:
        for r in dt.lien_ket_an(nut, canh, p, 4.0):
            tat_ca.append(frozenset((p, r["dich"])))
    assert set(tat_ca) == {frozenset(planted["lien_ket_an"])}


def test_bo_khung_prim_bang_kruskal():
    nut, canh, planted = _du_lieu()
    nghi = dt.thu_thap_nghi_van(nut, canh)
    tap = nghi["vong"] | nghi["chuyen_nhuong"] | nghi["lien_ket_an"]
    kr = dt.bo_khung(nut, canh, tap, "Kruskal")
    pr = dt.bo_khung(nut, canh, tap, "Prim")
    assert abs(kr["tong"] - pr["tong"]) < 1e-6
    assert len(kr["canh"]) <= len(tap) - 1


def test_ve_dot():
    nut, canh, planted = _du_lieu()
    tap = set(planted["vong"])
    dot = ip_viz.ve_dot(nut, canh, ip_viz.lan_can(canh, tap), nut_do=tap,
                        canh_do=list(zip(planted["vong"], planted["vong"][1:])))
    assert dot.startswith("digraph G {") and dot.endswith("}")
    assert 'color="red"' in dot
