#!/usr/bin/env bash
# AutoDL 一键部署 ByteDance/LatentSync v1.6 (512x512 实拍改口型)
# 显存要求：>= 20GB（强烈推荐 RTX 4090 24GB 或 RTX 6000D，切忌租 16GB 卡）
set -euo pipefail

source /etc/network_turbo 2>/dev/null || true
export HF_ENDPOINT=https://hf-mirror.com

cd /root/autodl-tmp
if [ ! -d LatentSync ]; then
  git clone https://github.com/bytedance/LatentSync.git
fi
cd LatentSync

pip install -U pip
pip install -r requirements.txt huggingface_hub

echo ">>> 下载 ByteDance/LatentSync-1.6 模型权重..."
huggingface-cli download ByteDance/LatentSync-1.6 --local-dir checkpoints

echo "✅ LatentSync v1.6 就绪！可命令行推理，或运行 python gradio_app.py (默认 7860 端口) 打开网页版。"
