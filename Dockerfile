FROM runpod/worker-comfyui:5.8.5-base

# Custom node required by the FLUX.2 Klein character-swap workflow.
# ImageResizeKJv2 sits in the generation path, so KJNodes must be baked in.
RUN comfy-node-install comfyui-kjnodes

# Model lookup -> network volume (mounted at /runpod-volume on serverless)
COPY extra_model_paths.yaml /comfyui/extra_model_paths.yaml
