#!/usr/bin/env bash
# Download Patram 1.5 7B and serve it on one graphics card with 24 GB. Needs Docker with the NVIDIA container toolkit, 45 GB of disk, and HF_TOKEN.
#   HF_TOKEN=hf_... bash scripts/start_patram.sh [folder for the weights]
set -euo pipefail
DIR=${1:-$HOME/Patram1.5-7B}
command -v docker >/dev/null || { echo "Docker is missing: https://docs.docker.com/engine/install/ and https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/"; exit 1; }
command -v hf >/dev/null || { echo "hf is missing: pip install huggingface_hub"; exit 1; }
hf download bharatgenai/Patram1.5-7B --revision 02bef1fe7f87ee19288aacca852a7314567e3d96 --local-dir "$DIR" >/dev/null ||
  { echo "No download. Is the form on https://huggingface.co/bharatgenai/Patram1.5-7B filled in, and HF_TOKEN set to a token of that account?"; exit 1; }
# The model's own start script asks for more memory than a 24 GB card has. One page and a short answer need far less.
sed -e 's/--max-model-len 32768/--max-model-len 6000 --max-num-batched-tokens 4096 --max-num-seqs 4/' -e 's/--gpu-memory-utilization 0.90/--gpu-memory-utilization 0.92/' \
    -e 's/\\"image\\": 5/\\"image\\": 1/' -e 's/^docker run -d /docker run -d -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True /' "$DIR/vllm_patch/launch_vllm.sh" > "$DIR/vllm_patch/launch_small.sh"
docker rm -f "patram15-vllm-gpu0-$USER" >/dev/null 2>&1 || true
bash "$DIR/vllm_patch/launch_small.sh" 0 8000 "$DIR"
echo "Starting. This takes 3 to 6 minutes."
for _ in $(seq 120); do
  curl -s -m 5 localhost:8000/v1/models | grep -q patram && { echo "Ready. Now: export PATRAM_URL=http://localhost:8000"; exit 0; }
  sleep 5
done
echo "Not ready after 10 minutes. See: docker logs patram15-vllm-gpu0-$USER"; exit 1
