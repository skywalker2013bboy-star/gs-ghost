"""Run NVIDIA Nemotron VLM critique (streaming) with side-by-side comparison strip."""
import base64, io, json, os, sys, urllib.request, urllib.error
from PIL import Image

out_txt = sys.argv[1]
ref_path = sys.argv[2]
render_paths = sys.argv[3:]
key = os.environ.get("NVIDIA_API_KEY", "").strip()
if not key:
    print("ERROR: NVIDIA_API_KEY not set", file=sys.stderr)
    sys.exit(1)

# Build a clean side-by-side comparison image (Ref | Render 1 | Render 2)
imgs = [Image.open(p).convert('RGB') for p in [ref_path] + render_paths]
H = 384
resized = []
for im in imgs:
    w = max(1, int(im.width * (H / im.height)))
    resized.append(im.resize((w, H), Image.LANCZOS))
total_w = sum(im.width for im in resized) + 12 * (len(resized) - 1)
strip = Image.new('RGB', (total_w, H), (235, 235, 240))
x = 0
for im in resized:
    strip.paste(im, (x, 0))
    x += im.width + 12
buf = io.BytesIO()
strip.save(buf, format='JPEG', quality=88)
data_uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

prompt = (
    "You are a senior 3D game character art director reviewing our cel-shaded 3D model of GS Ghost. "
    "This side-by-side image shows: LEFT = 2D reference design; MIDDLE = our 3D front render; RIGHT = our 3D 3/4 hero render. "
    "Compare the 3D renders closely against the LEFT reference and critique: "
    "1) Silhouette & dome proportions, 2) 3-point zigzag bottom hem, 3) Black rounded-rectangle visor band, "
    "4) White vertical oval eyes, 5) Cel shading, lighting, and black outline thickness. "
    "End with 3-5 concrete fixes to make the 3D model match the reference even better."
)

MODELS = [
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
]

for model in MODELS:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": data_uri}},
        ]}],
        "max_tokens": 1024,
        "temperature": 0.2,
        "stream": True,
    }
    req = urllib.request.Request(
        "https://integrate.api.nvidia.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "Accept": "text/event-stream"},
        method="POST",
    )
    try:
        content_parts = []
        reason_parts = []
        with urllib.request.urlopen(req, timeout=90) as resp:
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"): continue
                d = line[5:].strip()
                if d == "[DONE]": break
                try:
                    chunk = json.loads(d)
                    delta = chunk["choices"][0].get("delta", {})
                    if delta.get("content"): content_parts.append(delta["content"])
                    if delta.get("reasoning_content"): reason_parts.append(delta["reasoning_content"])
                except Exception:
                    pass
        text = "".join(content_parts).strip() or "".join(reason_parts).strip()
        if not text:
            print("EMPTY_RESP:", model)
            continue
        with open(out_txt, "w") as f:
            f.write("MODEL: " + model + chr(10))
            f.write("REF: " + ref_path + chr(10))
            f.write("RENDERS: " + ", ".join(render_paths) + chr(10))
            f.write("=" * 60 + chr(10))
            f.write(text + chr(10))
        print(f"VLM_OK model={model} chars={len(text)} saved={out_txt}")
        print(text[:2500])
        sys.exit(0)
    except urllib.error.HTTPError as e:
        print("FAIL:", model, e.code, e.read().decode("utf-8", errors="replace")[:250])
    except Exception as e:
        print("FAIL:", model, e)

sys.exit(1)
