#!/usr/bin/env python3
"""
Minimal client for the flux-face-swap serverless endpoint.

Usage:
    export RUNPOD_API_KEY=xxxxx
    export RUNPOD_ENDPOINT_ID=xxxxx
    python client.py image1.png image2.jpg [--prompt "..."] [--seed 123]

image1.png -> "Load Image 1" slot   (node 16)
image2.jpg -> "Load Image 2" slot   (node 11, also sets output resolution)
"""
import argparse
import base64
import json
import os
import sys
import time
from pathlib import Path
from urllib import request as urlrequest

API_KEY = os.environ.get("RUNPOD_API_KEY")
ENDPOINT_ID = os.environ.get("RUNPOD_ENDPOINT_ID")
WORKFLOW_PATH = Path(__file__).parent / "workflow" / "flux_faceswap_api.json"


def b64(path: str) -> str:
    return base64.b64encode(Path(path).read_bytes()).decode()


def post(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode()
    req = urlrequest.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
    )
    with urlrequest.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def main() -> None:
    if not API_KEY or not ENDPOINT_ID:
        sys.exit("Set RUNPOD_API_KEY and RUNPOD_ENDPOINT_ID env vars first.")

    ap = argparse.ArgumentParser()
    ap.add_argument("image1")
    ap.add_argument("image2")
    ap.add_argument("--prompt", default=None, help="Override the positive prompt")
    ap.add_argument("--seed", type=int, default=None, help="Override the KSampler seed")
    args = ap.parse_args()

    wf = json.loads(WORKFLOW_PATH.read_text())
    if args.prompt is not None:
        wf["13"]["inputs"]["text"] = args.prompt
    if args.seed is not None:
        wf["31"]["inputs"]["seed"] = args.seed

    payload = {
        "input": {
            "workflow": wf,
            "images": [
                {"name": "image1.png", "image": b64(args.image1)},
                {"name": "image2.jpg", "image": b64(args.image2)},
            ],
        }
    }

    base = f"https://api.runpod.ai/v2/{ENDPOINT_ID}"
    print("Submitting job (runsync)...")
    t0 = time.time()
    result = post(f"{base}/runsync", payload)

    status = result.get("status")
    if status != "COMPLETED":
        print(json.dumps(result, indent=2)[:2000])
        sys.exit(f"Job status: {status}")

    images = result.get("output", {}).get("images", [])
    if not images:
        sys.exit("No images in output.")

    for i, img in enumerate(images):
        if img.get("type") == "base64":
            out = f"result_{i}.png"
            Path(out).write_bytes(base64.b64decode(img["data"]))
            print(f"Saved {out}")
        else:  # s3_url
            print(f"Image URL: {img['data']}")

    print(f"Done in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
