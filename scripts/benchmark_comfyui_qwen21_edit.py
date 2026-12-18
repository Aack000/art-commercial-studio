from __future__ import annotations
import argparse, json, random, time, urllib.request, urllib.error, uuid

BASE = "http://127.0.0.1:8188"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default="qwen21_edit_src.png")
    ap.add_argument("--prompt", default="把背景改为夜晚的城市街景，霓虹灯光，人物和构图保持不变")
    ap.add_argument("--unet", default="qwen_image_2.1_Q4_K_M.gguf")
    ap.add_argument("--clip", default="qwen3vl_8b_w4a8.safetensors")
    ap.add_argument("--vae", default="qwen_image_2.1_vae_bf16.safetensors")
    ap.add_argument("--lora", default="p_q_image_2.1_8_steps_v0.1_comfyui_bf16.safetensors")
    ap.add_argument("--width", type=int, default=768)
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--cfg", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=-1, help="随机种子（-1 表示自动生成新种子；编辑任务严禁复用原图种子，否则会产生过曝/油炸伪影）")
    ap.add_argument("--prefix", default="bench_qwen21_edit")
    ap.add_argument("--key-style", default="flat", choices=["flat", "nested"])
    a = ap.parse_args()
    if a.seed < 0:
        a.seed = random.SystemRandom().randint(1, 2**31 - 1)

    te_inputs = {"clip": ["2", 0], "prompt": a.prompt, "negative_prompt": "", "vae": ["3", 0], "resolution": a.width}
    if a.key_style == "flat":
        te_inputs["images.image_1"] = ["11", 0]
    else:
        te_inputs["images"] = {"image_1": ["11", 0]}

    wf = {
        "11": {"class_type": "LoadImage", "inputs": {"image": a.image}},
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": a.unet}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": a.clip, "type": "qwen_image"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": a.vae}},
        "4": {"class_type": "TextEncodeQwenImage21", "inputs": te_inputs},
        "5": {"class_type": "KSampler", "inputs": {
            "model": ["10", 0], "positive": ["4", 0], "negative": ["4", 1], "latent_image": ["4", 2],
            "seed": a.seed, "steps": a.steps, "cfg": a.cfg, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["3", 0]}},
        "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": a.prefix}},
    }
    if a.lora:
        wf["10"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": a.lora, "strength_model": 1.0}}
    else:
        wf["5"]["inputs"]["model"] = ["1", 0]

    payload = json.dumps({"prompt": wf, "client_id": "qwen21edit-" + uuid.uuid4().hex}).encode()
    t0 = time.perf_counter()
    req = urllib.request.Request(BASE + "/prompt", data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode()[:1200]); return 2
    if "prompt_id" not in resp:
        print(json.dumps(resp, ensure_ascii=False)[:1500]); return 2
    pid = resp["prompt_id"]
    while True:
        with urllib.request.urlopen(f"{BASE}/history/{pid}", timeout=20) as r:
            hist = json.loads(r.read().decode())
        if pid in hist:
            h = hist[pid]
            files = [img.get("filename") for out in h.get("outputs", {}).values() for img in out.get("images", [])]
            print(json.dumps({"prompt_id": pid, "wall_s": round(time.perf_counter() - t0, 2),
                              "status": h.get("status", {}).get("status_str"), "files": files}, ensure_ascii=False))
            return 0 if h.get("status", {}).get("status_str") == "success" else 2
        if time.perf_counter() - t0 > 1800:
            print("timeout"); return 3
        time.sleep(0.5)

if __name__ == "__main__":
    raise SystemExit(main())
