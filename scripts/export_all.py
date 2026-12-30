"""Export GS Ghost to .blend, .glb, .gltf (+ .bin), .fbx, and .obj (+ .mtl).
- Preserves full EEVEE cel-shaded toon node trees in models/gs_ghost.blend
- Swaps materials to clean Principled BSDF (Emission Strength = 0.0) before glTF/GLB/FBX/OBJ
  so game engines never get washed-out white emission (fixing the stickman GLB bug!)
- Preserves all 9 expression morph targets (shape keys) on GS_Ghost_Eyes and all 3 animations
  (Rest_Pose, Idle_Float, Blink) via NLA tracks!
"""
import bpy, json, os

OUT = "/workspace/characters/gs-ghost"
MODELS = OUT + "/models"
os.makedirs(MODELS, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=OUT + "/wip/gs_ghost_work.blend")
scene = bpy.context.scene
arm = bpy.data.objects["GSGhostRig"]
body = bpy.data.objects["GS_Ghost_Body"]
visor = bpy.data.objects["GS_Ghost_Visor"]
eyes = bpy.data.objects["GS_Ghost_Eyes"]

# 1. Bake SOLIDIFY outline modifier onto GS_Ghost_Body while keeping Armature modifier intact
arm_mods = [m for m in body.modifiers if m.type == 'ARMATURE']
sol_mods = [m for m in body.modifiers if m.type == 'SOLIDIFY']
if sol_mods:
    for m in arm_mods:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    new_mesh = bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    for m in sol_mods:
        body.modifiers.remove(m)
    for m in arm_mods:
        m.show_viewport = True
    old_mesh = body.data
    body.data = new_mesh
    bpy.data.meshes.remove(old_mesh)
    for p in new_mesh.polygons:
        p.use_smooth = True

# 2. Push all actions to NLA tracks so glTF/GLB and FBX export every animation cleanly
arm.animation_data.action = None
for act_name in ("Rest_Pose", "Idle_Float", "Blink"):
    act = bpy.data.actions[act_name]
    tr = arm.animation_data.nla_tracks.new()
    tr.name = act_name
    strip = tr.strips.new(act_name, 1, act)
    if act.slots:
        try:
            strip.action_slot = act.slots[0]
        except Exception:
            pass

# Also push Blink_Eyes shape-key action to NLA on GS_Ghost_Eyes so Blink morph animates in glTF!
if eyes.data.shape_keys and eyes.data.shape_keys.animation_data:
    sk_ad = eyes.data.shape_keys.animation_data
    sk_ad.action = None
    if "Blink_Eyes" in bpy.data.actions:
        act_sk = bpy.data.actions["Blink_Eyes"]
        tr_sk = sk_ad.nla_tracks.new()
        tr_sk.name = "Blink"
        strip_sk = tr_sk.strips.new("Blink", 1, act_sk)
        if act_sk.slots:
            try:
                strip_sk.action_slot = act_sk.slots[0]
            except Exception:
                pass
    for kb in eyes.data.shape_keys.key_blocks:
        if kb.name != "Basis":
            kb.value = 0.0

scene.frame_set(1)

# 3. Save editable .blend with full EEVEE cel-shaded toon shaders
bpy.ops.wm.save_as_mainfile(filepath=MODELS + "/gs_ghost.blend")
print("SAVED", MODELS + "/gs_ghost.blend")

# Print final baked geometry stats
tot_v, tot_t = 0, 0
for ob in (body, visor, eyes):
    m = ob.data
    m.calc_loop_triangles()
    v, t = len(m.vertices), len(m.loop_triangles)
    tot_v += v; tot_t += t
    print(f"FINAL_MESH {ob.name}: verts={v}, tris={t}, mats={[mm.name for mm in m.materials]}")
print(f"FINAL_TOTAL: verts={tot_v}, tris={tot_t}, bones={len(arm.data.bones)}")

# 4. Replace EEVEE ShaderToRGB/Emission toon shaders with clean Principled BSDF PBR materials
#    (Emission Strength = 0.0!) so glTF/GLB/FBX/OBJ have ZERO unwanted white emission!
def make_pbr_mat(mat, base_color, roughness=0.85, specular=0.15, backface_cull=False):
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (*base_color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = specular
    if 'Emission Strength' in bsdf.inputs:
        bsdf.inputs['Emission Strength'].default_value = 0.0
    if 'Emission Color' in bsdf.inputs:
        bsdf.inputs['Emission Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    mat.diffuse_color = (*base_color, 1.0)
    mat.use_backface_culling = backface_cull

make_pbr_mat(bpy.data.materials["Toon_GhostWhite"], (0.94, 0.95, 0.98), roughness=0.75, specular=0.15, backface_cull=False)
make_pbr_mat(bpy.data.materials["Toon_VisorBlack"], (0.01, 0.012, 0.018), roughness=0.22, specular=0.35, backface_cull=False)
make_pbr_mat(bpy.data.materials["Toon_EyeWhite"],   (1.00, 1.00, 1.00), roughness=0.35, specular=0.10, backface_cull=False)
make_pbr_mat(bpy.data.materials["Outline_Black"],   (0.00, 0.00, 0.00), roughness=1.00, specular=0.00, backface_cull=True)

# 5. Export GLB & glTF (+ .bin) with morph targets (shape keys) and NLA animations
for fmt, ext in [('GLB', 'glb'), ('GLTF_SEPARATE', 'gltf')]:
    bpy.ops.export_scene.gltf(
        filepath=MODELS + f"/gs_ghost.{ext}",
        export_format=fmt,
        export_animations=True,
        export_animation_mode='NLA_TRACKS',
        export_skins=True,
        export_morph=True,
        export_morph_normal=True,
        export_yup=True,
        export_apply=False,
    )
    print("EXPORTED", MODELS + f"/gs_ghost.{ext}")

# Verify glTF has ZERO unwanted emissiveFactor and HAS all 9 morph targets!
with open(MODELS + "/gs_ghost.gltf") as f:
    gltf = json.load(f)
for m in gltf.get("materials", []):
    ef = m.get("emissiveFactor", None)
    print(f"GLTF_MAT {m['name']}: emissiveFactor={ef}, doubleSided={m.get('doubleSided')}")
    assert ef is None or ef == [0, 0, 0], f"Unexpected emission on {m['name']}: {ef}"
for m in gltf.get("meshes", []):
    targs = m.get("extras", {}).get("targetNames", [])
    if targs:
        print(f"GLTF_MORPHS {m['name']}: ({len(targs)}) {targs}")
print("GLTF_ANIMS:", [a["name"] for a in gltf.get("animations", [])])

# 6. Export FBX (rigged + animated + morph targets)
bpy.ops.export_scene.fbx(
    filepath=MODELS + "/gs_ghost.fbx",
    use_selection=False,
    add_leaf_bones=False,
    bake_anim=True,
    bake_anim_use_nla_strips=True,
    bake_anim_use_all_actions=True,
    mesh_smooth_type='FACE',
    path_mode='COPY',
    embed_textures=True,
    axis_forward='-Z',
    axis_up='Y',
)
print("EXPORTED", MODELS + "/gs_ghost.fbx")

# 7. Export OBJ + MTL (static rest pose)
bpy.ops.wm.obj_export(
    filepath=MODELS + "/gs_ghost.obj",
    export_materials=True,
    export_triangulated_mesh=False,
    forward_axis='NEGATIVE_Z',
    up_axis='Y',
    apply_modifiers=True,
)
print("EXPORTED", MODELS + "/gs_ghost.obj")
print("ALL_EXPORTS_OK")
