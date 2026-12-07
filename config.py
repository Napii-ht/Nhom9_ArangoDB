import os

# Cấu hình kết nối ArangoDB
ARANGO_URL = os.getenv("ARANGO_URL", "http://localhost:8529")
ARANGO_USER = os.getenv("ARANGO_USER", "root")
ARANGO_PASSWORD = os.getenv("ARANGO_PASSWORD", "123456")

# Tên database, named graph và các collection
DB_NAME = os.getenv("ARANGO_DB_NAME", "nhom9_graph")
GRAPH_NAME = os.getenv("ARANGO_GRAPH_NAME", "fraud_graph")
VERTEX_COLLECTION = os.getenv("ARANGO_VERTEX_COLLECTION", "accounts")
EDGE_COLLECTION = os.getenv("ARANGO_EDGE_COLLECTION", "transfers")

# Bí danh giữ tương thích nếu có file cũ gọi VERTEX_COL hoặc EDGE_COL
VERTEX_COL = VERTEX_COLLECTION
EDGE_COL = EDGE_COLLECTION

# Thuộc tính trọng số trên cạnh
WEIGHT_FIELD = "weight"

# Cấu hình sinh dữ liệu giả lập và mẫu gian lận
SO_LUONG_NUT_MAC_DINH = 30
SO_LUONG_CANH_NGAU_NHIEN = 60
SO_LUONG_CHU_TRINH_VONG_TRON = 2
SO_LUONG_CHUOI_BINH_PHONG = 2
