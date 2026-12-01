# 카페 공간 자동 생성 스크립트 (1주차 실습)
# 사용법: Blender 상단 [Scripting] 탭 → [New] → 이 내용 붙여넣기 → [▶ Run Script]
# 주의: 실행하면 현재 장면의 모든 오브젝트가 지워집니다.
# Blender 4.2 이상 / 5.x에서 동작합니다.

import bpy
import math

# ── 설정값: 숫자를 바꿔 가며 실험해 보세요 ──────────────────
ROOM_W = 5.0      # 방 가로 (m)
ROOM_D = 4.0      # 방 세로 (m)
ROOM_H = 3.0      # 천장 높이 (m)
WALL_T = 0.15     # 벽 두께 (m)
FPS = 16          # 초당 프레임 (나중에 ComfyUI 영상 모델에 맞춤)
SECONDS = 10      # 영상 길이 (초)
LENS_MM = 24      # 카메라 렌즈 (mm): 작을수록 넓게 보임

# ── 1. 장면 비우기 ─────────────────────────────────────
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    for item in list(block):
        if item.users == 0:
            block.remove(item)

# ── 2. 재질(색) 만들기 ─────────────────────────────────
def material(name, rgb, roughness=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return m

M_WALL = material("벽_크림", (0.85, 0.80, 0.72))
M_FLOOR = material("바닥_나무", (0.35, 0.22, 0.12), 0.5)
M_WOOD = material("가구_나무", (0.50, 0.32, 0.18), 0.45)
M_METAL = material("다리_금속", (0.08, 0.08, 0.08), 0.3)
M_COUNTER = material("카운터", (0.20, 0.30, 0.25), 0.4)

# ── 3. 상자 하나 만드는 도우미 ─────────────────────────
def box(name, center, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj

def cylinder(name, center, radius, depth, mat):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=center, vertices=32)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj

hw, hd = ROOM_W / 2, ROOM_D / 2

# ── 4. 바닥 · 천장 · 벽 ────────────────────────────────
box("바닥", (0, 0, -0.05), (ROOM_W, ROOM_D, 0.1), M_FLOOR)
box("천장", (0, 0, ROOM_H + 0.05), (ROOM_W, ROOM_D, 0.1), M_WALL)
box("뒷벽", (0, hd, ROOM_H / 2), (ROOM_W, WALL_T, ROOM_H), M_WALL)
box("왼쪽벽", (-hw, 0, ROOM_H / 2), (WALL_T, ROOM_D, ROOM_H), M_WALL)

# 오른쪽 벽: 창문 구멍을 남기고 4조각으로 (창문 2m × 1.4m, 바닥에서 0.9m)
win_w, win_h, win_z = 2.0, 1.4, 0.9
side = (ROOM_D - win_w) / 2
box("오른쪽벽_아래", (hw, 0, win_z / 2), (WALL_T, ROOM_D, win_z), M_WALL)
top_h = ROOM_H - win_z - win_h
box("오른쪽벽_위", (hw, 0, ROOM_H - top_h / 2), (WALL_T, ROOM_D, top_h), M_WALL)
box("오른쪽벽_앞", (hw, -hd + side / 2, win_z + win_h / 2), (WALL_T, side, win_h), M_WALL)
box("오른쪽벽_뒤", (hw, hd - side / 2, win_z + win_h / 2), (WALL_T, side, win_h), M_WALL)

# ── 5. 가구: 카운터 + 원형 테이블 3개 + 의자 ───────────
box("카운터", (-0.6, hd - 0.5, 0.5), (2.6, 0.6, 1.0), M_COUNTER)
box("카운터_상판", (-0.6, hd - 0.5, 1.02), (2.7, 0.7, 0.04), M_WOOD)

for i, (x, y) in enumerate([(1.3, 0.6), (1.3, -0.9), (-1.2, -0.6)], start=1):
    cylinder(f"테이블{i}_상판", (x, y, 0.75), 0.4, 0.04, M_WOOD)
    cylinder(f"테이블{i}_다리", (x, y, 0.37), 0.04, 0.74, M_METAL)
    for j, (dx, dy) in enumerate([(-0.6, 0), (0.6, 0)], start=1):
        cx, cy = x + dx, y + dy
        if abs(cx) > hw - 0.3:  # 벽에 박히는 의자는 건너뜀
            continue
        box(f"테이블{i}_의자{j}_좌석", (cx, cy, 0.45), (0.4, 0.4, 0.05), M_WOOD)
        box(f"테이블{i}_의자{j}_등받이", (cx + (0.18 if dx > 0 else -0.18), cy, 0.7), (0.04, 0.4, 0.45), M_WOOD)
        cylinder(f"테이블{i}_의자{j}_다리", (cx, cy, 0.22), 0.03, 0.44, M_METAL)

# ── 6. 조명: 창문으로 들어오는 햇빛 + 천장 조명 ─────────
bpy.ops.object.light_add(type="SUN", location=(4, 0, 4))
sun = bpy.context.active_object
sun.name = "햇빛"
sun.data.energy = 4.0
sun.data.color = (1.0, 0.85, 0.65)          # 따뜻한 오후 햇빛
sun.rotation_euler = (math.radians(60), 0, math.radians(90))

bpy.ops.object.light_add(type="AREA", location=(0, 0, ROOM_H - 0.1))
ceiling = bpy.context.active_object
ceiling.name = "천장조명"
ceiling.data.energy = 150
ceiling.data.size = 2.0
ceiling.data.color = (1.0, 0.9, 0.8)

world = bpy.context.scene.world or bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.7, 0.85, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4

# ── 7. 카메라: 입구에서 카운터 쪽으로 천천히 전진 ────────
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = FPS * SECONDS

# 앞쪽 왼쪽 구석에서 창가 쪽 대각선을 바라봄
bpy.ops.object.camera_add(location=(-hw + 0.4, -hd + 0.3, 1.6))
cam = bpy.context.active_object
cam.name = "카메라"
cam.data.lens = LENS_MM
cam.rotation_euler = (math.radians(80), 0, math.radians(-50))  # 살짝 아래, 오른쪽으로 50도
scene.camera = cam

cam.keyframe_insert("location", frame=scene.frame_start)
cam.location = (-hw + 1.6, -hd + 1.3, 1.5)  # 1.5m 정도 전진
cam.keyframe_insert("location", frame=scene.frame_end)

# ── 8. 렌더 설정: 가벼운 EEVEE, 832×480 ────────────────
for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = engine
        break
    except TypeError:
        continue
scene.render.resolution_x = 832
scene.render.resolution_y = 480

print("카페 공간 완성! 숫자패드 0으로 카메라 시점, F12로 렌더하세요.")
