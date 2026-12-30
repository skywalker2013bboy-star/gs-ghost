# GS Ghost

![GS Ghost hero render](renders/hero.png)

**GS Ghost** is Johnny Allen's digital mentor mascot — a cel-shaded, rigged 3D game character with a smooth bullet-dome silhouette, bold inverted-hull black outline, a crisp three-point jagged zigzag hem, a curved black digital visor, and **10 minimalistic expressions** driven by real glTF/FBX morph targets (shape keys). Built in Blender 5.3.1.

## 360° Turntable

![GS Ghost 360 turntable](renders/turntable_360.gif)

- Smooth 4-second looping video (72 frames @ 18 fps, H.264): [renders/turntable_360.mp4](renders/turntable_360.mp4)
- 8 still angles (every 45°, 1024 × 1024): [renders/turntable/](renders/turntable/) ([overview sheet](renders/turntable_sheet.png))
- Transparent 8-angle 360° sprite sheet (4096 × 512): [sprites/turntable_360_sheet.png](sprites/turntable_360_sheet.png)

## Expressions

![GS Ghost expressions](renders/expression_sheet.png)

Only the white eyes inside the black visor change, keeping the silhouette iconic and minimal. All 10 expressions are available as:
- **3D Morph Targets (Shape Keys)** on `GS_Ghost_Eyes` (exported natively to `.glb`, `.gltf`, and `.fbx`)
- **Rendered previews** (768 × 768) in [renders/expressions/](renders/expressions/)
- **Transparent 2D PNG sprites** (512 × 512) in [sprites/expressions/](sprites/expressions/)

| Expression | Morph Target Name | Description |
| --- | --- | --- |
| Neutral | `Basis` (all weights `0.0`) | Classic two vertical white ovals (reference look) |
| Happy | `Happy` | Cheerful curved `^ ^` upward arcs |
| Blink | `Blink` | Flat horizontal closed lines `- -` |
| Surprised | `Surprised` | Large round `O O` eyes |
| Thinking | `Thinking` | Skeptical / thinking — one eye narrowed, one alert oval |
| Sad | `Sad` | Soft drooping outer-angled ovals |
| Wink | `Wink` | Left eye vertical oval, right eye curved happy wink arc |
| Determined | `Determined` | Focused narrow angled slits |
| Love | `Love` | Minimalistic heart eyes |
| Confused | `Confused` | Asymmetric big/small mismatched eyes |

## Formats

| Format | Files | Contents |
| --- | --- | --- |
| Blender | [models/gs_ghost.blend](models/gs_ghost.blend) | Editable source with rig, animations, shape keys, and original EEVEE cel-shaded materials |
| GLB | [models/gs_ghost.glb](models/gs_ghost.glb) | Self-contained binary glTF 2.0 with mesh, 14-bone rig, 3 animations, and 9 morph targets (zero unwanted emission) |
| glTF | [models/gs_ghost.gltf](models/gs_ghost.gltf), [models/gs_ghost.bin](models/gs_ghost.bin) | Separate JSON + binary glTF 2.0; keep both files together |
| FBX | [models/gs_ghost.fbx](models/gs_ghost.fbx) | Rigged, animated model with blendshapes for Unity/Unreal/custom engines |
| OBJ | [models/gs_ghost.obj](models/gs_ghost.obj), [models/gs_ghost.mtl](models/gs_ghost.mtl) | Static rest-pose mesh; no rig or animation; keep both files together |
| Video / GIF | [renders/turntable_360.mp4](renders/turntable_360.mp4), [renders/turntable_360.gif](renders/turntable_360.gif) | 4-second seamless 360° hovering turntable loop |
| PNG | [renders/](renders/), [sprites/](sprites/) | Hero render, 8 turntable angles, 10 expression renders, and transparent 2D sprites |

## Geometry

The exported model contains **19,975 vertices** and **39,808 triangles** across three skinned meshes (including the baked inverted-hull outline shell on `GS_Ghost_Body`).

| Mesh | Vertices | Triangles | Materials |
| --- | ---: | ---: | --- |
| `GS_Ghost_Body` | 19,204 | 38,400 | `Toon_GhostWhite`, `Outline_Black` |
| `GS_Ghost_Visor` | 449 | 832 | `Toon_VisorBlack` |
| `GS_Ghost_Eyes` | 322 | 576 | `Toon_EyeWhite` |
| **Total** | **19,975** | **39,808** | |

All materials use flat/stepped colors with no external image textures required.

## Rig and animations

The armature `GSGhostRig` has **14 deform bones**, including 8 radial hem bones for smooth traveling skirt ripples:

```text
Root
└── Body
    ├── Dome
    ├── Visor
    │   ├── Eye_L
    │   └── Eye_R
    └── Hem_F, Hem_FR, Hem_R, Hem_BR, Hem_B, Hem_BL, Hem_L, Hem_FL
```

| Action | Blender frames | Description |
| --- | --- | --- |
| `Rest_Pose` | 1 | Clean hovering neutral pose |
| `Idle_Float` | 1–49 at 24 fps | 2.0-second seamless loop: vertical hover bob, gentle sway, dome breathing, and traveling hem ripple |
| `Blink` | 1–13 at 24 fps | Smooth eye blink using the `Blink` morph target |

The character stands about **1.12 meters** tall (hovering 0.22 m above `Z = 0`). Blender uses Z-up facing `-Y`; exported GLB/glTF/FBX/OBJ files are Y-up.

## Cel shading & glTF materials

- Open `models/gs_ghost.blend` and render with **EEVEE** to see the original 3-band cel shading (`Shader to RGB` + constant `ColorRamp` + subtle digital cyan-white Fresnel rim) and shadowless inverted-hull `Outline_Black` shell.
- In `models/gs_ghost.glb` and `models/gs_ghost.gltf`, all four materials use clean Principled BSDF PBR values with **no unwanted white emission** (`emissiveFactor` is omitted / zero) and backface culling enabled on `Outline_Black`.

## How to use

### Unity

1. Drag `models/gs_ghost.fbx` (or `.glb` via glTFast) into your `Assets/` folder.
2. In the **Rig** tab, select **Generic** animation type and apply.
3. Enable **Loop Time** on `Idle_Float`.
4. Drive expressions at runtime via `SkinnedMeshRenderer.SetBlendShapeWeight(index, 0..100)` on `GS_Ghost_Eyes`.
5. Keep backface culling enabled on `Outline_Black` (inverted-hull outline) and assign a toon/unlit shader to `Toon_GhostWhite` if desired.

### Godot

1. Copy `models/gs_ghost.glb` into your Godot 4 project — Godot imports meshes, skeleton, animations, and morph targets natively.
2. Play `Idle_Float` (set to Loop) and `Blink` on the imported `AnimationPlayer`.
3. Set expressions via `$GS_Ghost_Eyes.set("blend_shapes/Happy", 1.0)` (or any of the 9 morph target names).
4. Keep cull mode set to Back on `Outline_Black`. For 2D UI or sprites, use [sprites/expressions/](sprites/expressions/) or [sprites/turntable_360_sheet.png](sprites/turntable_360_sheet.png).

### three.js (web)

```js
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

const loader = new GLTFLoader();
loader.load("/models/gs_ghost.glb", (gltf) => {
  const ghost = gltf.scene;
  scene.add(ghost);

  // Play looping Idle_Float animation
  const mixer = new THREE.AnimationMixer(ghost);
  const idle = THREE.AnimationClip.findByName(gltf.animations, "Idle_Float");
  if (idle) mixer.clipAction(idle).play();

  // Switch expression via morph target name (e.g. "Happy", "Wink", "Love")
  const eyes = ghost.getObjectByName("GS_Ghost_Eyes");
  if (eyes?.morphTargetDictionary) {
    eyes.morphTargetInfluences[eyes.morphTargetDictionary["Happy"]] = 1.0;
  }
});
```

## Build scripts

The Blender build, render, and export scripts are included in [scripts/](scripts/) so GS Ghost can be regenerated or customized with Blender 5.3.1.
