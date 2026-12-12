"""
EM PEER:LY 임시 모형(placeholder) 생성기
- 단위 m, Y축 위, 정면 +Z
- peerly-cart.glb : 원점 = 바퀴 접지면 중앙
- peerly-body.glb : 원점 = 본체 받침발 바닥 중앙
- 같은 형상을 USDZ(iOS Quick Look)로도 저장
사진의 실루엣만 참고한 '크기 참고용 시안'이며, 아스의 최종 GLB로 교체 예정.
"""
import sys, os
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
from shapely.geometry import box, Polygon

OUT = sys.argv[1] if len(sys.argv) > 1 else "models"
os.makedirs(OUT, exist_ok=True)

# ---- 치수 변수 (START_HERE 기준, 미확정 값은 여기서만 수정) ----
FOOT_W, FOOT_D = 0.45, 0.50          # 바퀴 포함 하단 가로 x 깊이
COL_W, COL_D = 0.27, 0.22            # 카트 몸통 (가정)
PLATE_W, PLATE_D, PLATE_T = 0.40, 0.30, 0.010  # 상판 (깊이·두께는 추정)
PLATE_TOP = 0.84                     # 바닥~상판 윗면 (후보값)
BODY_W, BODY_D, BODY_H = 0.315, 0.361, 0.245   # 본체
WHEEL_R, WHEEL_T = 0.035, 0.030

MAT = {
    "pearl":  PBRMaterial(name="pearl_white", baseColorFactor=[236, 237, 240, 255], metallicFactor=0.05, roughnessFactor=0.28),
    "silver": PBRMaterial(name="silver", baseColorFactor=[188, 192, 198, 255], metallicFactor=0.85, roughnessFactor=0.32),
    "chrome": PBRMaterial(name="chrome", baseColorFactor=[220, 222, 226, 255], metallicFactor=1.0, roughnessFactor=0.12),
    "black":  PBRMaterial(name="black_base", baseColorFactor=[28, 29, 31, 255], metallicFactor=0.0, roughnessFactor=0.55),
    "wheel":  PBRMaterial(name="wheel_blue_grey", baseColorFactor=[70, 82, 110, 255], metallicFactor=0.0, roughnessFactor=0.45),
    "acryl":  PBRMaterial(name="acrylic_clear", baseColorFactor=[225, 238, 245, 90], metallicFactor=0.0, roughnessFactor=0.05, alphaMode="BLEND", doubleSided=True),
    "screen": PBRMaterial(name="screen_off", baseColorFactor=[18, 22, 28, 255], metallicFactor=0.2, roughnessFactor=0.08),
}


def rrect(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=8)


def extrude_xy(poly, z0, z1):
    """XY 평면(정면에서 본 모양)을 Z(깊이) 방향으로 돌출."""
    m = trimesh.creation.extrude_polygon(poly, z1 - z0)
    m.apply_translation([0, 0, z0])
    return m


def extrude_zy(poly, x0, x1):
    """(z, y) 평면(옆에서 본 모양)을 X(가로) 방향으로 돌출."""
    m = trimesh.creation.extrude_polygon(poly, x1 - x0)
    # local x -> world z, local y -> world y, local z -> world -x  (det=+1)
    R = np.eye(4)
    R[:3, :3] = [[0, 0, -1], [0, 1, 0], [1, 0, 0]]
    m.apply_transform(R)
    m.apply_translation([x1, 0, 0])
    return m


def boxm(cx, cy, cz, sx, sy, sz):
    m = trimesh.creation.box(extents=[sx, sy, sz])
    m.apply_translation([cx, cy, cz])
    return m


def body_parts(y0):
    """본체. y0 = 받침발 바닥 높이."""
    parts = []
    hw = BODY_W / 2
    hd = BODY_D / 2
    foot_h = 0.012
    # 받침발 4개
    for sx in (-1, 1):
        for sz in (-1, 1):
            c = trimesh.creation.cylinder(radius=0.018, height=foot_h, sections=24)
            c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
            c.apply_translation([sx * (hw - 0.04), y0 + foot_h / 2, sz * (hd - 0.05)])
            parts.append(("body_feet", c, "black"))
    b = y0 + foot_h            # 외장 바닥
    top = y0 + BODY_H          # 본체 최고점
    # 옆모습: 낮은 앞턱 -> 경사 화면 -> 뒤쪽 높은 머리
    sd, sw = hd - 0.002, hw - 0.002   # 외장은 은색 띠보다 2 mm 안쪽
    prof = Polygon([
        (sd, b), (sd, b + 0.075), (sd - 0.05, b + 0.095),
        (-sd + 0.11, top), (-sd + 0.02, top), (-sd, top - 0.06), (-sd, b),
    ]).buffer(-0.012).buffer(0.012, quad_segs=6)
    parts.append(("body_shell", extrude_zy(prof, -sw, sw), "pearl"))
    # 은색 띠
    band = Polygon([(hd, b + 0.018), (hd, b + 0.030), (-hd, b + 0.030), (-hd, b + 0.018)])
    parts.append(("body_band", extrude_zy(band, -hw, hw), "silver"))
    # 경사 화면 (꺼진 상태)
    p0 = np.array([hd - 0.05, b + 0.095])
    p1 = np.array([-hd + 0.11, top])
    d = p1 - p0
    L = np.linalg.norm(d)
    n = np.array([d[1], -d[0]]) / L   # 바깥쪽 법선 (앞·위)
    if n[1] < 0:
        n = -n
    mid = (p0 + p1) / 2 + n * 0.0005
    scr = trimesh.creation.box(extents=[BODY_W * 0.68, 0.003, L * 0.72])
    ang = np.arctan2(d[1], -d[0])  # 경사각
    scr.apply_transform(trimesh.transformations.rotation_matrix(ang, [1, 0, 0]))
    scr.apply_translation([0, mid[1], mid[0]])
    parts.append(("body_screen", scr, "screen"))
    # 전원 버튼
    btn = trimesh.creation.cylinder(radius=0.009, height=0.004, sections=24)
    btn.apply_transform(trimesh.transformations.rotation_matrix(ang, [1, 0, 0]))
    q = p0 + d * 0.06 + n * 0.002
    btn.apply_translation([0, q[1], q[0]])
    parts.append(("body_button", btn, "chrome"))
    return parts


def cart_parts():
    parts = []
    # 바퀴 4개 (가로 0.45, 깊이 0.50 안에 정확히 들어오게)
    wx = FOOT_W / 2 - WHEEL_T / 2
    wz = FOOT_D / 2 - WHEEL_R
    for sx in (-1, 1):
        for sz in (-1, 1):
            w = trimesh.creation.cylinder(radius=WHEEL_R, height=WHEEL_T, sections=32)
            w.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
            w.apply_translation([sx * wx, WHEEL_R, sz * wz])
            parts.append(("cart_wheel", w, "wheel"))
            parts.append(("cart_caster", boxm(sx * wx, 2 * WHEEL_R + 0.012, sz * wz, WHEEL_T, 0.024, 0.05), "black"))
            # X자 받침 팔
            ax, az = sx * wx, sz * wz
            length = np.hypot(ax, az)
            arm = trimesh.creation.box(extents=[0.055, 0.032, length - 0.03])
            arm.apply_transform(trimesh.transformations.rotation_matrix(np.arctan2(ax, az), [0, 1, 0]))
            arm.apply_translation([ax * (0.5 - 0.015 / length), 2 * WHEEL_R + 0.024 + 0.016, az * (0.5 - 0.015 / length)])
            parts.append(("cart_base_arm", arm, "black"))
    hub_y = 2 * WHEEL_R + 0.024
    parts.append(("cart_base_hub", boxm(0, hub_y + 0.02, 0, 0.16, 0.04, 0.16), "black"))
    # 몸통: 정면에서 가운데가 뚫린 둥근 사각 프레임
    cy0, cy1 = hub_y + 0.04, PLATE_TOP - PLATE_T - 0.02
    hw, hd = COL_W / 2, COL_D / 2
    outer = rrect(-hw, cy0, hw, cy1, 0.045)
    hole = rrect(-hw + 0.035, cy0 + 0.05, hw - 0.035, cy1 - 0.035, 0.035)
    liner_in = rrect(-hw + 0.045, cy0 + 0.06, hw - 0.045, cy1 - 0.045, 0.03)
    parts.append(("cart_column_shell", extrude_xy(outer.difference(hole), -hd, hd), "pearl"))
    parts.append(("cart_column_liner", extrude_xy(hole.difference(liner_in), -hd + 0.012, hd - 0.012), "silver"))
    # 가로봉
    bar = trimesh.creation.cylinder(radius=0.006, height=COL_W - 0.07, sections=20)
    bar.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    bar.apply_translation([0, cy0 + 0.66 * (cy1 - cy0), hd - 0.02])
    parts.append(("cart_bar", bar, "chrome"))
    # 상판 받침 + 투명 상판
    parts.append(("cart_top_cap", boxm(0, (cy1 + PLATE_TOP - PLATE_T) / 2, 0, COL_W - 0.02, PLATE_TOP - PLATE_T - cy1, COL_D - 0.02), "silver"))
    parts.append(("cart_plate", boxm(0, PLATE_TOP - PLATE_T / 2, 0, PLATE_W, PLATE_T, PLATE_D), "acryl"))
    return parts


def to_scene(parts):
    sc = trimesh.Scene()
    for i, (name, m, mk) in enumerate(parts):
        m = m.copy()
        m.visual = trimesh.visual.TextureVisuals(material=MAT[mk])
        sc.add_geometry(m, node_name=f"{name}_{i:02d}", geom_name=f"{name}_{i:02d}")
    return sc


# ---------- USDZ ----------
def write_usdz(parts, path):
    from pxr import Usd, UsdGeom, UsdShade, Sdf, Gf, UsdUtils
    usda = path.replace(".usdz", ".usdc")
    stage = Usd.Stage.CreateNew(usda)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    root = UsdGeom.Xform.Define(stage, "/Root")
    stage.SetDefaultPrim(root.GetPrim())
    mats = {}
    for k, pm in MAT.items():
        mp = f"/Root/Materials/{k}"
        mat = UsdShade.Material.Define(stage, mp)
        sh = UsdShade.Shader.Define(stage, mp + "/PBR")
        sh.CreateIdAttr("UsdPreviewSurface")
        c = np.array(pm.baseColorFactor, dtype=float)
        c = c / 255.0 if c.max() > 1 else c
        sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*[float(v) for v in c[:3]]))
        sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(float(pm.metallicFactor or 0))
        sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(float(pm.roughnessFactor if pm.roughnessFactor is not None else 0.5))
        if len(c) > 3 and c[3] < 1:
            sh.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(float(c[3]))
        mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
        mats[k] = mat
    for i, (name, m, mk) in enumerate(parts):
        mesh = UsdGeom.Mesh.Define(stage, f"/Root/{name}_{i:02d}")
        mesh.CreatePointsAttr([Gf.Vec3f(*map(float, v)) for v in m.vertices])
        mesh.CreateFaceVertexCountsAttr([3] * len(m.faces))
        mesh.CreateFaceVertexIndicesAttr([int(x) for x in m.faces.flatten()])
        mesh.CreateSubdivisionSchemeAttr("none")
        mesh.CreateDoubleSidedAttr(mk == "acryl")
        lo, hi = m.bounds
        mesh.CreateExtentAttr([Gf.Vec3f(*map(float, lo)), Gf.Vec3f(*map(float, hi))])
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mats[mk])
    stage.GetRootLayer().Save()
    if os.path.exists(path):
        os.remove(path)
    UsdUtils.CreateNewARKitUsdzPackage(usda, path)
    os.remove(usda)


def report(tag, parts):
    allv = np.vstack([m.vertices for _, m, _ in parts])
    lo, hi = allv.min(0), allv.max(0)
    print(f"{tag}: X {lo[0]:+.3f}..{hi[0]:+.3f}  Y {lo[1]:+.3f}..{hi[1]:+.3f}  Z {lo[2]:+.3f}..{hi[2]:+.3f}"
          f"  -> {hi[0]-lo[0]:.3f} x {hi[2]-lo[2]:.3f} x {hi[1]-lo[1]:.3f} m (W x D x H)")


cart = cart_parts() + body_parts(PLATE_TOP)
body = body_parts(0.0)
for fname, parts in (("peerly-cart", cart), ("peerly-body", body)):
    to_scene(parts).export(os.path.join(OUT, fname + ".glb"))
    write_usdz(parts, os.path.join(OUT, fname + ".usdz"))
    report(fname, parts)
