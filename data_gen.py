import random
from typing import Dict, List, Set, Tuple
from arango.database import StandardDatabase
import config
from models import PlantedPatterns

def generate(
    co_so_du_lieu: StandardDatabase,
    so_nut_binh_thuong: int = 200,
    so_canh_nen: int = 600,
    hat_giong: int = 42,
) -> Tuple[Dict[str, object], PlantedPatterns]:
    bo_ngau_nhien = random.Random(hat_giong)

    tap_dinh = co_so_du_lieu.collection(config.VERTEX_COL)
    tap_canh = co_so_du_lieu.collection(config.EDGE_COL)
    tap_dinh.truncate()
    tap_canh.truncate()

    danh_sach_nut: List[dict] = []
    danh_sach_canh: List[dict] = []
    cap_canh_da_co: Set[Tuple[str, str]] = set()

    def them_canh(dinh_nguon: str, dinh_dich: str, trong_so: float) -> None:
        canh_moi = {
            "_from": f"{config.VERTEX_COL}/{dinh_nguon}",
            "_to": f"{config.VERTEX_COL}/{dinh_dich}",
            config.WEIGHT_FIELD: trong_so,
        }
        danh_sach_canh.append(canh_moi)

    # 1. Tạo các nút bình thường
    for chi_so in range(so_nut_binh_thuong):
        nut_thuong = {
            "_key": f"N{chi_so}",
            "is_shell": False,
        }
        danh_sach_nut.append(nut_thuong)

    # 2. Tạo các cạnh nền ngẫu nhiên (không tạo chu trình vì chỉ số nguồn < chỉ số đích)
    so_lan_thu = 0
    so_canh_da_tao = 0
    while so_canh_da_tao < so_canh_nen and so_lan_thu < so_canh_nen * 5:
        so_lan_thu += 1
        hai_nut = bo_ngau_nhien.sample(range(so_nut_binh_thuong), 2)
        hai_nut.sort()
        chi_so_nguon = hai_nut[0]
        chi_so_dich = hai_nut[1]

        nut_nguon = f"N{chi_so_nguon}"
        nut_dich = f"N{chi_so_dich}"
        if (nut_nguon, nut_dich) in cap_canh_da_co:
            continue

        cap_canh_da_co.add((nut_nguon, nut_dich))
        trong_so_nen = round(bo_ngau_nhien.uniform(10.0, 1000.0), 2)
        them_canh(nut_nguon, nut_dich, trong_so_nen)
        so_canh_da_tao += 1

    # 3. Cài chu trình trích dẫn/giao dịch vòng tròn: R0 -> R1 -> R2 -> R3 -> R4 -> R0
    danh_sach_vong: List[str] = []
    for chi_so in range(5):
        ten_nut_vong = f"R{chi_so}"
        danh_sach_vong.append(ten_nut_vong)
        danh_sach_nut.append({
            "_key": ten_nut_vong,
            "is_shell": False,
        })

    for chi_so in range(len(danh_sach_vong)):
        nut_hien_tai = danh_sach_vong[chi_so]
        nut_ke_tiep = danh_sach_vong[(chi_so + 1) % len(danh_sach_vong)]
        trong_so_vong = round(bo_ngau_nhien.uniform(9000.0, 10000.0), 2)
        them_canh(nut_hien_tai, nut_ke_tiep, trong_so_vong)

    if so_nut_binh_thuong > 3:
        them_canh("N3", "R0", 500.0)

    # 4. Cài chuỗi chuyển nhượng qua công ty bình phong: SRC -> S0 -> S1 -> S2 -> DST
    danh_sach_nut.append({"_key": "SRC", "is_shell": False})
    danh_sach_nut.append({"_key": "DST", "is_shell": False})

    cac_cong_ty_binh_phong = ["S0", "S1", "S2"]
    for ten_binh_phong in cac_cong_ty_binh_phong:
        danh_sach_nut.append({
            "_key": ten_binh_phong,
            "is_shell": True,
        })

    chuoi_chuyen_nhuong = ["SRC"]
    for ten_binh_phong in cac_cong_ty_binh_phong:
        chuoi_chuyen_nhuong.append(ten_binh_phong)
    chuoi_chuyen_nhuong.append("DST")

    so_tien_hien_tai = 50000.0
    for chi_so in range(len(chuoi_chuyen_nhuong) - 1):
        nut_nguon = chuoi_chuyen_nhuong[chi_so]
        nut_dich = chuoi_chuyen_nhuong[chi_so + 1]
        so_tien_hien_tai = round(so_tien_hien_tai * 0.98, 2)
        them_canh(nut_nguon, nut_dich, so_tien_hien_tai)

    if so_nut_binh_thuong > 5:
        them_canh("N5", "SRC", 800.0)

    tap_dinh.insert_many(danh_sach_nut)
    tap_canh.insert_many(danh_sach_canh)

    mau_gian_lan = PlantedPatterns(
        cycles=[danh_sach_vong + [danh_sach_vong[0]]],
        shell_chains=[chuoi_chuyen_nhuong],
        hidden_links=[],
        shell_nodes=set(cac_cong_ty_binh_phong),
    )

    thong_ke = {
        "so_nut": len(danh_sach_nut),
        "so_canh": len(danh_sach_canh),
        "ring": set(danh_sach_vong),
        "shell_chain": chuoi_chuyen_nhuong,
    }
    return thong_ke, mau_gian_lan
