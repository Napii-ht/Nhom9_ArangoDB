MAU_LOAI = {"person": ("ellipse", "#d6e9ff"), "org": ("box", "#d9f2d9"),
            "patent": ("note", "#fff6cc")}
def _esc(s):
    return str(s).replace('"', "'").replace("\\", "/")


def lan_can(canh, tap, toi_da=40):
    them = []
    for e in canh:
        if e["u"] in tap and e["v"] not in tap and e["v"] not in them:
            them.append(e["v"])
        elif e["v"] in tap and e["u"] not in tap and e["u"] not in them:
            them.append(e["u"])
    return set(tap) | set(them[:toi_da])


def ve_dot(nut, canh, nut_hien, nut_do=(), canh_do=()):
    dong = ["digraph G {", "rankdir=LR;",
            'node [fontname="Arial", fontsize=10, style=filled];',
            'edge [fontname="Arial", fontsize=9, color="#888888"];']
    for k in nut_hien:
        if k not in nut:
            continue
        d = nut[k]
        hinh, mau = MAU_LOAI.get(d["type"], ("ellipse", "#eeeeee"))
        if d.get("is_shell"):
            mau = "#ffd9a8"
        thuoc = f'shape={hinh}, fillcolor="{mau}"'
        if k in nut_do:
            thuoc = f'shape={hinh}, fillcolor="#ffb3b3", color="red", penwidth=3'
        nhan = f'{_esc(d.get("name", k))}\\n{_esc(k)}'
        dong.append(f'"{_esc(k)}" [label="{nhan}", {thuoc}];')
    do = {frozenset(p) for p in canh_do}
    for e in canh:
        if e["u"] not in nut_hien or e["v"] not in nut_hien:
            continue
        nhan = f'{e["rel"]} {e["weight"]}'
        if frozenset((e["u"], e["v"])) in do:
            thuoc = f'color="red", fontcolor="red", penwidth=3, label="{nhan}"'
        elif canh_do:
            thuoc = f'style=dashed, color="#cccccc", label="{nhan}"'
        else:
            thuoc = f'label="{nhan}"'
        dong.append(f'"{_esc(e["u"])}" -> "{_esc(e["v"])}" [{thuoc}];')
    dong.append("}")
    return "\n".join(dong)
