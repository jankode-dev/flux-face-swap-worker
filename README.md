# flux-face-swap-worker

RunPod **serverless** worker for a FLUX.2 Klein character-swap (image-to-image) ComfyUI workflow.

Built on [`runpod/worker-comfyui`](https://github.com/runpod-workers/worker-comfyui). Models are loaded from a **network volume**; only the required custom node is baked into the image.

---

## What's inside

| File | Purpose |
|------|---------|
| `Dockerfile` | Base worker image + `comfyui-kjnodes` |
| `extra_model_paths.yaml` | Points ComfyUI at the network volume |
| `workflow/flux_faceswap_api.json` | The workflow in **API format** (17 nodes, compute path only) |
| `test_input.json` | Local test payload template |
| `client.py` | Helper to call the endpoint from Python |
| `.github/workflows/build.yml` | Builds & pushes `janko24/flux-face-swap-worker:latest` on push to `main` |

---

## Prerequisites

### 1. Network volume with the models

The volume must contain these files (base path `/runpod-volume/runpod-slim/ComfyUI/`):

```
models/diffusion_models/flux-2-klein-9b.safetensors
models/vae/flux2-vae.safetensors
models/text_encoders/qwen_3_8b_fp8mixed.safetensors
```

### 2. Docker Hub secret

Add a repo secret **`DOCKERHUB_TOKEN`** (Settings → Secrets and variables → Actions) so the GitHub Action can push. The action logs in as `janko24` — change that in `build.yml` if you use a different account.

---

## Build

Push to `main` and the GitHub Action builds and pushes automatically.

Manual build:

```bash
docker build --platform linux/amd64 -t janko24/flux-face-swap-worker:latest .
docker push janko24/flux-face-swap-worker:latest
```

---

## Deploy on RunPod Serverless

1. **Serverless → New Endpoint → Import from Docker Registry**
2. Image: `janko24/flux-face-swap-worker:latest`
3. Attach the **network volume** that holds the models
4. GPU: **24 GB** (RTX 4090 / L4 / A5000) works; **48 GB** (L40S / A6000) is comfortable. Klein 9B does **not** need 96 GB (that's the big FLUX.2 dev 32B).
5. Set active/max workers, create the endpoint, wait for **Ready**.

---

## API usage

Two input images are sent alongside the workflow. The `name` fields must match the `LoadImage` nodes:

- `image1.png` → node **16** ("Load Image 1")
- `image2.jpg` → node **11** ("Load Image 2") — also drives the output resolution

### curl

```bash
curl -X POST \
  -H "Authorization: Bearer $RUNPOD_API_KEY" \
  -H "Content-Type: application/json" \
  -d @request.json \
  https://api.runpod.ai/v2/<ENDPOINT_ID>/runsync
```

`request.json`:

```json
{
  "input": {
    "workflow": { "...contents of workflow/flux_faceswap_api.json..." },
    "images": [
      { "name": "image1.png", "image": "<base64>" },
      { "name": "image2.jpg", "image": "<base64>" }
    ]
  }
}
```

### Python

```bash
export RUNPOD_API_KEY=xxxxx
export RUNPOD_ENDPOINT_ID=xxxxx
python client.py image1.png image2.jpg --prompt "your prompt" --seed 42
```

The result comes back under `output.images` (base64 by default, or S3 URLs if you configure S3 upload). The output is produced by the `SaveImage` node (38).

---

## Editing the workflow

The workflow ships in **API format** (what the endpoint needs), not the ComfyUI editor format. To change it visually: load it in ComfyUI, edit, then re-export via **Workflow → Export (API)** and overwrite `workflow/flux_faceswap_api.json`.

Common tweaks (edit the JSON directly):

- **Prompt** → node `13`, `inputs.text`
- **Seed / steps / cfg** → node `31` (KSampler): `seed`, `steps` (4), `cfg` (1), `sampler_name` (euler), `scheduler` (beta)
- **Resize target** → node `30` (ImageResizeKJv2): `width` / `height`

---

## Notes

- Custom nodes go **in the image** (via `comfy-node-install`), not on the volume — the volume doesn't install their Python deps. Models stay **on the volume**.
- `comfyui-kjnodes` is the only custom-node dependency. Everything else in the workflow is core ComfyUI.
- To bump the base, change the `runpod/worker-comfyui:<tag>-base` tag in the `Dockerfile` (see the worker-comfyui releases page).
