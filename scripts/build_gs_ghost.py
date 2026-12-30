"""Build GS Ghost v3: refined pill visor, reference-faithful proportions, plump 3-point zigzag hem,
crisp 3-band cel shading matching Blue Scarf Stickman, 10 expression shape keys, 14-bone rig.
"""
import bpy
import bmesh
import math
from mathutils import Vector

OUT_DIR = "/workspace/characters/gs-ghost"
BLEND_WORK = OUT_DIR + "/wip/gs_ghost_work.blend"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 24

Z_BASE = 0.22
H_BODY = 1.06
Z_TOP = Z_BASE + H_BODY  # 1.28
R_MAX = 0.50

def body_rz(u):
    """Smooth C2 dome arc transitioning seamlessly into gentle outward bell flare."""
    u = max(0.0, min(1.0, u))
    if u <= 0.42:
        a = (u / 0.42) * (math.pi * 0.5)
        r = R_MAX * 0.88 * math.sin(a)
        z = Z_TOP - (H_BODY * 0.44) * (1.0 - math.cos(a))
    else:
        s = (u - 0.42) / 0.58
        flare = 0.88 + 0.120 * math.sin(s * math.pi * 0.64)
        r = R_MAX * flare
        z = (Z_TOP - H_BODY * 0.44) - (H_BODY * 0.56) * s
    return r, z

def hem_z(phi):
    """Crisp 4-lobe jagged zigzag hem around 360 deg (phi=0 is front -Y).
    Uses a slightly-rounded triangle wave (acos(0.96*cos(4*phi))) so the front (-Y)
    silhouette shows three distinct pointed tips with crisp V-notches between them,
    matching the reference graphic closely while keeping clean normals for the outline.
    """
    k = 0.96
    tri = math.acos(k * math.cos(4.0 * phi))
    t_min = math.acos(k)
    t_max = math.acos(-k)
    zigzag = (tri - t_min) / (t_max - t_min)  # 0 at pointed tips, 1 at V-notches
    valley_amp = 0.175
    front_dip = -0.032 * (0.5 * (1.0 + math.cos(2.0 * phi)))
    return Z_BASE + 0.032 + front_dip + valley_amp * zigzag

def surface_point(u, phi):
    r, z_lin = body_rz(u)
    z_h = hem_z(phi)
    w = max(0.0, (u - 0.54) / 0.46)
    w = w * w * (3.0 - 2.0 * w)
    z = (1.0 - w) * z_lin + w * (Z_TOP - u * (Z_TOP - z_h))
    tip_flare = 0.010 * w * (0.5 * (1.0 + math.cos(4.0 * phi)))
    r_eff = r + tip_flare
    x = r_eff * math.sin(phi)
    y = -r_eff * math.cos(phi)
    return Vector((x, y, z))

def surface_normal(u, phi):
    du = 0.004
    dp = 0.008
    u0, u1 = max(0.005, u - du), min(0.995, u + du)
    p_u = surface_point(u1, phi) - surface_point(u0, phi)
    p_p = surface_point(u, phi + dp) - surface_point(u, phi - dp)
    n = p_u.cross(p_p)
    if n.length < 1e-8:
        return Vector((0, 0, 1))
    return n.normalized()

def build_body():
    bm = bmesh.new()
    N_PHI = 64
    N_U = 32

    v_top = bm.verts.new(Vector((0.0, 0.0, Z_TOP)))
    rings = []
    for j in range(1, N_U + 1):
        u = j / N_U
        ring = []
        for i in range(N_PHI):
            phi = (2.0 * math.pi * i) / N_PHI
            ring.append(bm.verts.new(surface_point(u, phi)))
        rings.append(ring)

    under_specs = [
        (0.955, -0.012, 0.05),
        (0.870,  0.008, 0.20),
        (0.720,  0.052, 0.45),
        (0.480,  0.100, 0.75),
        (0.220,  0.130, 0.94),
    ]
    z_cavity_center = Z_BASE + 0.155
    for r_sc, z_off, b_flat in under_specs:
        ring = []
        for i in range(N_PHI):
            phi = (2.0 * math.pi * i) / N_PHI
            p_hem = surface_point(1.0, phi)
            x = p_hem.x * r_sc
            y = p_hem.y * r_sc
            z = (1.0 - b_flat) * (p_hem.z + z_off) + b_flat * (z_cavity_center + z_off * 0.3)
            ring.append(bm.verts.new(Vector((x, y, z))))
        rings.append(ring)

    v_bot = bm.verts.new(Vector((0.0, 0.0, z_cavity_center + 0.045)))

    for i in range(N_PHI):
        ni = (i + 1) % N_PHI
        bm.faces.new((v_top, rings[0][i], rings[0][ni]))

    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        for i in range(N_PHI):
            ni = (i + 1) % N_PHI
            bm.faces.new((r0[i], r1[i], r1[ni], r0[ni]))

    last_ring = rings[-1]
    for i in range(N_PHI):
        ni = (i + 1) % N_PHI
        bm.faces.new((last_ring[i], v_bot, last_ring[ni]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("GS_Ghost_Body")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    ob = bpy.data.objects.new("GS_Ghost_Body", mesh)
    scene.collection.objects.link(ob)

    sub = ob.modifiers.new("Subsurf", 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 1
    dg = bpy.context.evaluated_depsgraph_get()
    new_m = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    ob.modifiers.clear()
    old_m = ob.data
    ob.data = new_m
    bpy.data.meshes.remove(old_m)
    for p in new_m.polygons:
        p.use_smooth = True
    return ob

# Sleeker pill-shaped visor matching reference proportions
VISOR_U_CENTER = 0.495
VISOR_U_HALF   = 0.106
VISOR_PHI_HALF = 0.68

def visor_surface_pt(u_v, v_v, lift=0.0):
    phi = u_v * VISOR_PHI_HALF
    u_body = VISOR_U_CENTER - v_v * VISOR_U_HALF
    p = surface_point(u_body, phi)
    n = surface_normal(u_body, phi)
    return p + n * lift

def rounded_rect_boundary(theta, aspect=2.68, corner_r=0.78):
    hw = aspect
    hh = 1.0
    cr = min(corner_r, 0.96)
    ix = hw - cr
    iy = hh - cr
    L_top = 2.0 * ix
    L_side = 2.0 * iy
    L_arc = 0.5 * math.pi * cr
    P_total = 2.0 * L_top + 2.0 * L_side + 4.0 * L_arc
    s = ((theta / (2.0 * math.pi)) % 1.0) * P_total

    segs = [
        ("line", (hw, 0.0), (hw, iy), iy),
        ("arc",  (ix, iy), 0.0, 0.5*math.pi, L_arc),
        ("line", (ix, hh), (-ix, hh), L_top),
        ("arc",  (-ix, iy), 0.5*math.pi, math.pi, L_arc),
        ("line", (-hw, iy), (-hw, -iy), L_side),
        ("arc",  (-ix, -iy), math.pi, 1.5*math.pi, L_arc),
        ("line", (-ix, -hh), (ix, -hh), L_top),
        ("arc",  (ix, -iy), 1.5*math.pi, 2.0*math.pi, L_arc),
        ("line", (hw, -iy), (hw, 0.0), iy),
    ]
    acc = 0.0
    for seg in segs:
        length = seg[-1]
        if s <= acc + length or seg is segs[-1]:
            f = max(0.0, min(1.0, (s - acc) / length if length > 1e-8 else 0.0))
            if seg[0] == "line":
                p0, p1 = seg[1], seg[2]
                px = p0[0] + f * (p1[0] - p0[0])
                py = p0[1] + f * (p1[1] - p0[1])
            else:
                cx, cy = seg[1]
                a = seg[2] + f * (seg[3] - seg[2])
                px = cx + cr * math.cos(a)
                py = cy + cr * math.sin(a)
            return (px / hw, py / hh)
        acc += length
    return (1.0, 0.0)

def build_visor():
    bm = bmesh.new()
    N_ANG = 64
    ring_specs = [
        (0.22, 0.015),
        (0.45, 0.015),
        (0.68, 0.015),
        (0.86, 0.014),
        (0.95, 0.011),
        (1.00, 0.005),
        (1.01, -0.016),
    ]
    v_center = bm.verts.new(visor_surface_pt(0.0, 0.0, 0.015))
    rings = []
    for sc, lift in ring_specs:
        ring = []
        for i in range(N_ANG):
            th = (2.0 * math.pi * i) / N_ANG
            bu, bv = rounded_rect_boundary(th, aspect=2.68, corner_r=0.78)
            ring.append(bm.verts.new(visor_surface_pt(bu * sc, bv * sc, lift)))
        rings.append(ring)

    for i in range(N_ANG):
        ni = (i + 1) % N_ANG
        bm.faces.new((v_center, rings[0][i], rings[0][ni]))

    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        for i in range(N_ANG):
            ni = (i + 1) % N_ANG
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("GS_Ghost_Visor")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    ob = bpy.data.objects.new("GS_Ghost_Visor", mesh)
    scene.collection.objects.link(ob)
    return ob

EYE_U_OFFSET = 0.39
EYE_N_ANG = 32
EYE_N_RAD = 5

EXPRESSIONS = [
    "Neutral",
    "Happy",
    "Blink",
    "Surprised",
    "Thinking",
    "Sad",
    "Wink",
    "Determined",
    "Love",
    "Confused",
]

def eye_point_for_expression(expr, side, r_norm, theta):
    cu = side * EYE_U_OFFSET
    cv = 0.0
    ct = math.cos(theta)
    st = math.sin(theta)
    ASP = 2.68

    if expr == "Neutral":
        du = 0.136 * r_norm * ct
        dv = 0.610 * r_norm * st

    elif expr == "Happy":
        s = r_norm * ct
        w = r_norm * st
        du = s * 0.220
        dv = 0.42 * (0.42 - s * s) + w * 0.175

    elif expr == "Blink":
        du = 0.215 * r_norm * ct
        dv = 0.105 * r_norm * st - 0.03

    elif expr == "Surprised":
        du = 0.225 * r_norm * ct
        dv = 0.720 * r_norm * st

    elif expr == "Thinking":
        if side < 0:
            du = 0.190 * r_norm * ct
            dv = 0.270 * r_norm * st - 0.08
            if dv > 0.12:
                dv = 0.12 + (dv - 0.12) * 0.15
        else:
            du = 0.165 * r_norm * ct
            dv = 0.680 * r_norm * st + 0.04

    elif expr == "Sad":
        du0 = 0.135 * r_norm * ct
        dv0 = 0.520 * r_norm * st
        ang = side * math.radians(-26.0)
        px, py = du0 * ASP, dv0
        du = (px * math.cos(ang) - py * math.sin(ang)) / ASP
        dv = (px * math.sin(ang) + py * math.cos(ang)) - 0.07

    elif expr == "Wink":
        if side < 0:
            du = 0.145 * r_norm * ct
            dv = 0.620 * r_norm * st
        else:
            s = r_norm * ct
            w = r_norm * st
            du = s * 0.215
            dv = 0.40 * (0.42 - s * s) + w * 0.175

    elif expr == "Determined":
        du0 = 0.200 * r_norm * ct
        dv0 = 0.200 * r_norm * st
        ang = side * math.radians(20.0)
        px, py = du0 * ASP, dv0
        du = (px * math.cos(ang) - py * math.sin(ang)) / ASP
        dv = (px * math.sin(ang) + py * math.cos(ang)) - 0.02

    elif expr == "Love":
        t_h = (0.5 * math.pi) - theta
        hx = (16.0 * (math.sin(t_h) ** 3)) / 16.0
        hy = (13.0 * math.cos(t_h) - 5.0 * math.cos(2*t_h) - 2.0 * math.cos(3*t_h) - math.cos(4*t_h)) / 15.0
        du = 0.205 * r_norm * hx
        dv = 0.640 * r_norm * (hy + 0.12)

    elif expr == "Confused":
        if side < 0:
            du = 0.210 * r_norm * ct
            dv = 0.700 * r_norm * st + 0.05
        else:
            du = 0.108 * r_norm * ct
            dv = 0.340 * r_norm * st - 0.14

    else:
        du = 0.136 * r_norm * ct
        dv = 0.610 * r_norm * st

    pillow = 0.004 * (1.0 - r_norm * r_norm)
    return (cu + du, cv + dv, 0.021 + pillow)

def build_eyes():
    bm = bmesh.new()
    vert_meta = []

    for side in (-1, 1):
        u, v, lift = eye_point_for_expression("Neutral", side, 0.0, 0.0)
        v_c = bm.verts.new(visor_surface_pt(u, v, lift))
        vert_meta.append((side, 0.0, 0.0))

        rings = []
        for r_i in range(1, EYE_N_RAD + 1):
            r_norm = r_i / EYE_N_RAD
            ring = []
            for a_i in range(EYE_N_ANG):
                th = (2.0 * math.pi * a_i) / EYE_N_ANG
                u, v, lift = eye_point_for_expression("Neutral", side, r_norm, th)
                ring.append(bm.verts.new(visor_surface_pt(u, v, lift)))
                vert_meta.append((side, r_norm, th))
            rings.append(ring)

        for a_i in range(EYE_N_ANG):
            na = (a_i + 1) % EYE_N_ANG
            bm.faces.new((v_c, rings[0][a_i], rings[0][na]))

        for r_idx in range(len(rings) - 1):
            r0 = rings[r_idx]
            r1 = rings[r_idx + 1]
            for a_i in range(EYE_N_ANG):
                na = (a_i + 1) % EYE_N_ANG
                bm.faces.new((r0[a_i], r0[na], r1[na], r1[a_i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("GS_Ghost_Eyes")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    ob = bpy.data.objects.new("GS_Ghost_Eyes", mesh)
    scene.collection.objects.link(ob)

    ob.shape_key_add(name="Basis", from_mix=False)
    mesh.shape_keys.use_relative = True

    for expr in EXPRESSIONS[1:]:
        sk = ob.shape_key_add(name=expr, from_mix=False)
        sk.value = 0.0
        for idx, (side, r_norm, th) in enumerate(vert_meta):
            u, v, lift = eye_point_for_expression(expr, side, r_norm, th)
            sk.data[idx].co = visor_surface_pt(u, v, lift)

    return ob

def make_toon_ghost_white():
    mat = bpy.data.materials.new("Toon_GhostWhite")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (800, 0)
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse'); dif.location = (-450, 100)
    dif.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
    s2r = nt.nodes.new('ShaderNodeShaderToRGB'); s2r.location = (-250, 100)

    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-20, 100)
    cr = ramp.color_ramp
    cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.70, 0.74, 0.84, 1.0)
    cr.elements[1].position = 0.38
    cr.elements[1].color = (0.92, 0.93, 0.97, 1.0)
    e2 = cr.elements.new(0.78)
    e2.color = (1.0, 1.0, 1.0, 1.0)

    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.location = (-250, -180)
    lw.inputs['Blend'].default_value = 0.14
    rim_ramp = nt.nodes.new('ShaderNodeValToRGB'); rim_ramp.location = (-20, -180)
    rim_ramp.color_ramp.interpolation = 'CONSTANT'
    rim_ramp.color_ramp.elements[0].position = 0.0
    rim_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_ramp.color_ramp.elements[1].position = 0.86
    rim_ramp.color_ramp.elements[1].color = (0.10, 0.10, 0.10, 1.0)

    mix_rim = nt.nodes.new('ShaderNodeMix'); mix_rim.location = (300, 40)
    mix_rim.data_type = 'RGBA'
    mix_rim.blend_type = 'ADD'
    mix_rim.inputs['B'].default_value = (0.65, 0.95, 1.0, 1.0)

    emit = nt.nodes.new('ShaderNodeEmission'); emit.location = (550, 40)
    emit.inputs['Strength'].default_value = 1.0

    nt.links.new(dif.outputs['BSDF'], s2r.inputs['Shader'])
    nt.links.new(s2r.outputs['Color'], ramp.inputs['Fac'])
    nt.links.new(lw.outputs['Facing'], rim_ramp.inputs['Fac'])
    nt.links.new(rim_ramp.outputs['Color'], mix_rim.inputs['Factor'])
    nt.links.new(ramp.outputs['Color'], mix_rim.inputs['A'])
    nt.links.new(mix_rim.outputs['Result'], emit.inputs['Color'])
    nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])

    mat.diffuse_color = (0.94, 0.95, 0.98, 1.0)
    return mat

def make_toon_visor_black():
    mat = bpy.data.materials.new("Toon_VisorBlack")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (600, 0)
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse'); dif.location = (-400, 0)
    dif.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
    s2r = nt.nodes.new('ShaderNodeShaderToRGB'); s2r.location = (-200, 0)
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (20, 0)
    cr = ramp.color_ramp
    cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.003, 0.004, 0.006, 1.0)
    cr.elements[1].position = 0.90
    cr.elements[1].color = (0.020, 0.026, 0.040, 1.0)
    emit = nt.nodes.new('ShaderNodeEmission'); emit.location = (350, 0)
    nt.links.new(dif.outputs['BSDF'], s2r.inputs['Shader'])
    nt.links.new(s2r.outputs['Color'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], emit.inputs['Color'])
    nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])
    mat.diffuse_color = (0.008, 0.010, 0.014, 1.0)
    return mat

def make_flat_material(name, color, backface_cull=False, no_shadow=False):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    emit = nt.nodes.new('ShaderNodeEmission')
    emit.inputs['Color'].default_value = (*color, 1.0)
    if no_shadow:
        lp = nt.nodes.new('ShaderNodeLightPath')
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs['Fac'])
        nt.links.new(emit.outputs['Emission'], mx.inputs[1])
        nt.links.new(tr.outputs['BSDF'], mx.inputs[2])
        nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    else:
        nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])
    mat.diffuse_color = (*color, 1.0)
    mat.use_backface_culling = backface_cull
    return mat

HEM_BONES = [
    ("Hem_F",  0.0),
    ("Hem_FR", math.pi * 0.25),
    ("Hem_R",  math.pi * 0.50),
    ("Hem_BR", math.pi * 0.75),
    ("Hem_B",  math.pi * 1.00),
    ("Hem_BL", math.pi * 1.25),
    ("Hem_L",  math.pi * 1.50),
    ("Hem_FL", math.pi * 1.75),
]

def build_armature():
    arm_data = bpy.data.armatures.new("GSGhostRig")
    arm = bpy.data.objects.new("GSGhostRig", arm_data)
    scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent_name=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent_name:
            b.parent = eb[parent_name]
        b.use_deform = True
        return b

    add_bone("Root",  (0, 0, 0.00), (0, 0, 0.25))
    add_bone("Body",  (0, 0, 0.55), (0, 0, 0.95), "Root")
    add_bone("Dome",  (0, 0, 0.95), (0, 0, 1.28), "Body")
    add_bone("Visor", (0, -0.35, 0.75), (0, -0.53, 0.75), "Body")
    add_bone("Eye_L", (-0.14, -0.44, 0.75), (-0.14, -0.55, 0.75), "Visor")
    add_bone("Eye_R", ( 0.14, -0.44, 0.75), ( 0.14, -0.55, 0.75), "Visor")

    for hname, phi in HEM_BONES:
        r_h = 0.44
        hx = r_h * math.sin(phi)
        hy = -r_h * math.cos(phi)
        zh = hem_z(phi)
        add_bone(hname, (hx * 0.85, hy * 0.85, 0.52), (hx, hy, zh), "Body")

    bpy.ops.object.mode_set(mode='OBJECT')
    arm["Expression"] = "Neutral"
    arm["Expressions_Available"] = ",".join(EXPRESSIONS)
    return arm

def skin_meshes(arm, body_ob, visor_ob, eyes_ob):
    for ob in (body_ob, visor_ob, eyes_ob):
        ob.parent = arm
        mod = ob.modifiers.new("Armature", 'ARMATURE')
        mod.object = arm

    for bname in ["Body", "Dome"] + [h[0] for h in HEM_BONES]:
        body_ob.vertex_groups.new(name=bname)

    for v in body_ob.data.vertices:
        co = v.co
        z_norm = max(0.0, min(1.0, (co.z - Z_BASE) / H_BODY))
        w_dome = max(0.0, min(1.0, (z_norm - 0.65) / 0.30))
        w_dome = w_dome * w_dome * (3.0 - 2.0 * w_dome) * 0.65
        w_hem_total = max(0.0, min(1.0, (0.36 - z_norm) / 0.34))
        w_hem_total = w_hem_total * w_hem_total * (3.0 - 2.0 * w_hem_total) * 0.85
        w_body = max(0.05, 1.0 - w_dome - w_hem_total)

        weights = {"Body": w_body}
        if w_dome > 1e-4:
            weights["Dome"] = w_dome
        if w_hem_total > 1e-4:
            phi = math.atan2(co.x, -co.y) % (2.0 * math.pi)
            hem_raw = {}
            s_raw = 0.0
            for hname, hphi in HEM_BONES:
                dphi = math.atan2(math.sin(phi - hphi), math.cos(phi - hphi))
                k = max(0.0, math.cos(dphi)) ** 4
                if k > 1e-4:
                    hem_raw[hname] = k
                    s_raw += k
            if s_raw > 1e-6:
                for hname, k in hem_raw.items():
                    weights[hname] = w_hem_total * (k / s_raw)

        tot = sum(weights.values())
        for gname, w in weights.items():
            body_ob.vertex_groups[gname].add([v.index], w / tot, 'REPLACE')

    vg_v = visor_ob.vertex_groups.new(name="Visor")
    vg_v.add([v.index for v in visor_ob.data.vertices], 1.0, 'REPLACE')

    vg_el = eyes_ob.vertex_groups.new(name="Eye_L")
    vg_er = eyes_ob.vertex_groups.new(name="Eye_R")
    for v in eyes_ob.data.vertices:
        if v.co.x < 0.0:
            vg_el.add([v.index], 1.0, 'REPLACE')
        else:
            vg_er.add([v.index], 1.0, 'REPLACE')

def build_animations(arm, eyes_ob):
    arm.animation_data_create()
    eyes_ob.data.shape_keys.animation_data_create()

    def make_action(name):
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        if hasattr(arm.animation_data, "action_slot") and act.slots:
            try:
                arm.animation_data.action_slot = act.slots[0]
            except Exception:
                pass
        return act

    def reset_pose():
        for pb in arm.pose.bones:
            pb.rotation_mode = 'XYZ'
            pb.location = (0, 0, 0)
            pb.rotation_euler = (0, 0, 0)
            pb.scale = (1, 1, 1)

    act_rest = make_action("Rest_Pose")
    reset_pose()
    scene.frame_set(1)
    for pb in arm.pose.bones:
        pb.keyframe_insert("location", frame=1)
        pb.keyframe_insert("rotation_euler", frame=1)
        pb.keyframe_insert("scale", frame=1)

    act_idle = make_action("Idle_Float")
    reset_pose()
    N_FRAMES = 48
    for f_idx in range(N_FRAMES + 1):
        frame = 1 + f_idx
        phase = (2.0 * math.pi * f_idx) / N_FRAMES

        pb_body = arm.pose.bones["Body"]
        pb_body.location = (0.0, 0.0, 0.055 * math.sin(phase))
        pb_body.rotation_euler = (
            math.radians(2.2 * math.cos(phase)),
            math.radians(2.8 * math.sin(phase)),
            math.radians(1.5 * math.sin(phase + 0.7)),
        )
        pb_body.keyframe_insert("location", frame=frame)
        pb_body.keyframe_insert("rotation_euler", frame=frame)

        pb_dome = arm.pose.bones["Dome"]
        breath = 0.022 * math.sin(phase - 0.5)
        pb_dome.scale = (1.0 - breath * 0.5, 1.0 - breath * 0.5, 1.0 + breath)
        pb_dome.keyframe_insert("scale", frame=frame)

        for idx, (hname, hphi) in enumerate(HEM_BONES):
            pb_h = arm.pose.bones[hname]
            wave_p = phase - hphi * 2.0
            pb_h.rotation_euler = (
                math.radians(6.5 * math.sin(wave_p)),
                math.radians(4.5 * math.cos(wave_p)),
                0.0,
            )
            pb_h.keyframe_insert("rotation_euler", frame=frame)

    act_blink_arm = make_action("Blink")
    reset_pose()
    for fr in (1, 6, 13):
        pb_v = arm.pose.bones["Visor"]
        pb_v.location = (0, 0, -0.008 if fr == 6 else 0.0)
        pb_v.keyframe_insert("location", frame=fr)

    act_blink_sk = bpy.data.actions.new("Blink_Eyes")
    act_blink_sk.use_fake_user = True
    sk_ad = eyes_ob.data.shape_keys.animation_data
    sk_ad.action = act_blink_sk
    kb_blink = eyes_ob.data.shape_keys.key_blocks["Blink"]
    for fr, val in [(1, 0.0), (4, 0.0), (6, 1.0), (8, 1.0), (11, 0.0), (13, 0.0)]:
        kb_blink.value = val
        kb_blink.keyframe_insert("value", frame=fr)
    kb_blink.value = 0.0

    arm.animation_data.action = act_rest
    scene.frame_set(1)

body_ob = build_body()
visor_ob = build_visor()
eyes_ob = build_eyes()

M_GHOST = make_toon_ghost_white()
M_VISOR = make_toon_visor_black()
M_EYES  = make_flat_material("Toon_EyeWhite", (1.0, 1.0, 1.0), backface_cull=False)
M_OUTLINE = make_flat_material("Outline_Black", (0.0, 0.0, 0.0), backface_cull=True, no_shadow=True)

body_ob.data.materials.append(M_GHOST)
body_ob.data.materials.append(M_OUTLINE)
visor_ob.data.materials.append(M_VISOR)
eyes_ob.data.materials.append(M_EYES)

sol = body_ob.modifiers.new("Outline", 'SOLIDIFY')
sol.thickness = 0.048
sol.offset = 1.0
sol.use_flip_normals = True
sol.use_rim = False
sol.material_offset = 1
sol.material_offset_rim = 1
sol.use_quality_normals = True

arm = build_armature()
skin_meshes(arm, body_ob, visor_ob, eyes_ob)
build_animations(arm, eyes_ob)

scene.render.engine = 'BLENDER_EEVEE'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'

bpy.ops.wm.save_as_mainfile(filepath=BLEND_WORK)

for ob in (body_ob, visor_ob, eyes_ob):
    dg = bpy.context.evaluated_depsgraph_get()
    em = ob.evaluated_get(dg).to_mesh()
    em.calc_loop_triangles()
    print(f"MESH {ob.name}: verts={len(em.vertices)}, tris={len(em.loop_triangles)}")
    ob.evaluated_get(dg).to_mesh_clear()
print("SAVED", BLEND_WORK)
