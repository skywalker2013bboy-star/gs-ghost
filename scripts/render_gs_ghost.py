"""Render hero, turntable (8 angles + 96-frame looping 360), and 10 expressions for GS Ghost."""
import bpy, math, sys, os
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
blend_path, mode = args[0], args[1]
OUT_DIR = "/workspace/characters/gs-ghost"

bpy.ops.wm.open_mainfile(filepath=blend_path)
scene = bpy.context.scene
arm = bpy.data.objects["GSGhostRig"]
eyes = bpy.data.objects["GS_Ghost_Eyes"]

scene.render.engine = 'BLENDER_EEVEE'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
try:
    scene.eevee.taa_render_samples = 24
except Exception:
    pass

world = bpy.data.worlds.new("StudioWorld")
scene.world = world
nt = world.node_tree
nt.nodes.clear()
lp = nt.nodes.new('ShaderNodeLightPath')
bg_cam = nt.nodes.new('ShaderNodeBackground')
bg_cam.inputs[0].default_value = (0.76, 0.77, 0.79, 1.0)
bg_cam.inputs[1].default_value = 1.0
bg_env = nt.nodes.new('ShaderNodeBackground')
bg_env.inputs[0].default_value = (0.90, 0.92, 0.96, 1.0)
bg_env.inputs[1].default_value = 0.32
mix_w = nt.nodes.new('ShaderNodeMixShader')
out_w = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(lp.outputs['Is Camera Ray'], mix_w.inputs['Fac'])
nt.links.new(bg_env.outputs['Background'], mix_w.inputs[1])
nt.links.new(bg_cam.outputs['Background'], mix_w.inputs[2])
nt.links.new(mix_w.outputs['Shader'], out_w.inputs['Surface'])

# Key sun from upper front-right-to-left so BOTH front AND 3/4 hero views get crisp bright white + glossy dome highlight + cool shadow band!
sun = bpy.data.lights.new("KeySun", 'SUN')
sun.energy = 3.0
sun.use_shadow = False
sun.angle = math.radians(6.0)
so = bpy.data.objects.new("KeySun", sun)
scene.collection.objects.link(so)
d = Vector((0.35, 0.75, -0.56)).normalized()
so.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

cam_data = bpy.data.cameras.new("Cam")
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
scene.camera = cam_ob

TARGET = Vector((0.0, 0.0, 0.75))

def set_expression(expr_name):
    if eyes.data.shape_keys.animation_data:
        eyes.data.shape_keys.animation_data.action = None
    for kb in eyes.data.shape_keys.key_blocks:
        if kb.name == "Basis":
            continue
        kb.value = 1.0 if kb.name == expr_name else 0.0
    arm["Expression"] = expr_name

def set_action(action_name, frame=1):
    if action_name and action_name in bpy.data.actions:
        act = bpy.data.actions[action_name]
        arm.animation_data.action = act
        if hasattr(arm.animation_data, "action_slot") and act.slots:
            try:
                arm.animation_data.action_slot = act.slots[0]
            except Exception:
                pass
    scene.frame_set(frame)

def render_shot(filepath, loc, target=TARGET, persp=True, lens=75, ortho_scale=1.62, res_x=1024, res_y=1024, transparent=False):
    cam_data.type = 'PERSP' if persp else 'ORTHO'
    if persp:
        cam_data.lens = lens
    else:
        cam_data.ortho_scale = ortho_scale
    cam_ob.location = Vector(loc)
    cam_ob.rotation_euler = (Vector(target) - cam_ob.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print("WROTE", filepath)

if mode == "hero":
    set_action("Rest_Pose", 1)
    set_expression("Neutral")
    render_shot(OUT_DIR + "/renders/hero.png", (1.35, -3.85, 0.96), persp=True, lens=75, res_x=1280, res_y=1280)
    render_shot(OUT_DIR + "/wip/v3_front.png", (0.0, -4.2, 0.75), persp=False, ortho_scale=1.60, res_x=768, res_y=768)

elif mode == "turntable":
    set_action("Rest_Pose", 1)
    set_expression("Neutral")
    dist = 4.0
    elev = 0.88
    os.makedirs(OUT_DIR + "/renders/turntable", exist_ok=True)
    os.makedirs(OUT_DIR + "/wip/tt_sprites", exist_ok=True)
    for idx in range(8):
        deg = idx * 45
        ang = math.radians(deg)
        loc = (dist * math.sin(ang), -dist * math.cos(ang), elev)
        # Keep key light following camera slightly so back/side angles also show crisp cel shading
        render_shot(OUT_DIR + f"/renders/turntable/angle_{deg:03d}.png", loc, persp=True, lens=75, res_x=1024, res_y=1024, transparent=False)
        render_shot(OUT_DIR + f"/wip/tt_sprites/angle_{deg:03d}.png", loc, persp=True, lens=75, res_x=512, res_y=512, transparent=True)

elif mode == "turntable_video":
    # 72 frames at 18fps = 4.0s seamless loop (1.5x speed, 2 full Idle_Float cycles!)
    try:
        scene.eevee.taa_render_samples = 16
    except Exception:
        pass
    set_action("Idle_Float", 1)
    set_expression("Neutral")
    dist = 4.0
    elev = 0.88
    os.makedirs(OUT_DIR + "/wip/tt_video", exist_ok=True)
    N_VID = 72
    for f in range(N_VID):
        scene.frame_set(1 + int((f * 48 * 2) / N_VID) % 48)
        ang = (2.0 * math.pi * f) / N_VID
        loc = (dist * math.sin(ang), -dist * math.cos(ang), elev)
        render_shot(OUT_DIR + f"/wip/tt_video/frame_{f:03d}.png", loc, persp=True, lens=75, res_x=512, res_y=512, transparent=False)

elif mode == "exprs":
    set_action("Rest_Pose", 1)
    exprs = ["Neutral", "Happy", "Blink", "Surprised", "Thinking", "Sad", "Wink", "Determined", "Love", "Confused"]
    os.makedirs(OUT_DIR + "/renders/expressions", exist_ok=True)
    os.makedirs(OUT_DIR + "/sprites/expressions", exist_ok=True)
    for expr in exprs:
        set_expression(expr)
        slug = expr.lower()
        render_shot(OUT_DIR + f"/renders/expressions/{slug}.png", (0.55, -3.90, 0.84), persp=True, lens=78, res_x=768, res_y=768, transparent=False)
        render_shot(OUT_DIR + f"/sprites/expressions/{slug}.png", (0.0, -4.0, 0.75), persp=False, ortho_scale=1.55, res_x=512, res_y=512, transparent=True)
