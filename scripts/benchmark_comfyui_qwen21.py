"""Qwen-Image-2.1 本地 ComfyUI API 压测（GGUF 主模型 + Qwen3-VL-8B GGUF 文本编码器，可选 8 步 Turbo LoRA）。"""
from __future__ import annotations

import argparse, json, time, urllib.request, uuid

BASE = "http://127.0.0.1:8188"

def build_workflow(a):
    wf = {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": a.unet}},
        "2": {"class_type": "CLIPLoaderGGUF" if a.clip.endswith(".gguf") else "CLIPLoader",
              "inputs": {"clip_name": a.clip, "type": "qwen_image"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": a.vae}},
        "4": {"class_type": "TextEncodeQwenImage21", "inputs": {
            "clip": ["2", 0], "prompt": a.prompt, "negative_prompt": a.negative_prompt,
            "vae": ["3", 0], "resolution": a.width}},
        "5": {"class_type": "KSampler", "inputs": {
            "model": ["1", 0], "positive": ["4", 0], "negative": ["4", 1], "latent_image": ["4", 2],
            "seed": a.seed, "steps": a.steps, "cfg": a.cfg, "sampler_name": a.sampler,
            "scheduler": a.scheduler, "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["3", 0]}},
        "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": a.prefix}},
    }
    if a.lora:
        wf["10"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": ["1", 0], "lora_name": a.lora, "strength_model": a.lora_strength}}
        wf["5"]["inputs"]["model"] = ["10", 0]
    return wf

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unet", default="qwen_image_2.1_Q4_K_M.gguf")
    ap.add_argument("--clip", default="qwen3vl_8b_w4a8.safetensors")
    ap.add_argument("--vae", default="qwen_image_2.1_vae_bf16.safetensors")
    ap.add_argument("--lora", default="")
    ap.add_argument("--lora-strength", type=float, default=1.0)
    ap.add_argument("--prompt", default="二次元商业插画风格，一位戴着贝雷帽的少女画师正在阳光明媚的画室里给画稿上色，精细线稿，柔和赛璐璐光影")
    ap.add_argument("--negative-prompt", default="")
    ap.add_argument("--width", type=int, default=768)
    ap.add_argument("--height", type=int, default=768)
    ap.add_argument("--steps", type=int, default=25)
    ap.add_argument("--cfg", type=float, default=1.0)
    ap.add_argument("--sampler", default="euler")
    ap.add_argument("--scheduler", default="simple")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--prefix", default="bench_qwen21")
    a = ap.parse_args()

    wf = build_workflow(a)
    payload = json.dumps({"prompt": wf, "client_id": "qwen21-" + uuid.uuid4().hex}).encode("utf-8")
    t0 = time.perf_counter()
    req = urllib.request.Request(BASE + "/prompt", data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.loads(r.read().decode("utf-8"))
    if "prompt_id" not in resp:
        print(json.dumps({"submit_error": resp}, ensure_ascii=False)); return 2
    pid = resp["prompt_id"]
    submit_s = time.perf_counter() - t0
    while True:
        with urllib.request.urlopen(f"{BASE}/history/{pid}", timeout=20) as r:
            hist = json.loads(r.read().decode("utf-8"))
        if pid in hist:
            h = hist[pid]
            files = []
            for out in h.get("outputs", {}).values():
                for img in out.get("images", []):
                    files.append(img.get("filename"))
            print(json.dumps({"prompt_id": pid, "submit_s": round(submit_s, 2),
                              "wall_s_after_submit": round(time.perf_counter() - t0, 2),
                              "status": h.get("status", {}).get("status_str"), "files": files}, ensure_ascii=False), flush=True)
            return 0 if h.get("status", {}).get("status_str") == "success" else 2
        if time.perf_counter() - t0 > 1800:
            print(json.dumps({"prompt_id": pid, "status": "timeout"})); return 3
        time.sleep(0.5)

if __name__ == "__main__":
    raise SystemExit(main())
