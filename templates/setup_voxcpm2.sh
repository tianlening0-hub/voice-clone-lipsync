#!/usr/bin/env bash
# AutoDL 一键部署 OpenBMB/VoxCPM (VoxCPM2 + LoRA 微调环境)
# 推荐显卡：RTX 4090 (24GB) 或更高
set -euo pipefail

source /etc/network_turbo 2>/dev/null || true
export HF_ENDPOINT=https://hf-mirror.com

mkdir -p /root/autodl-tmp/models /root/autodl-tmp/checkpoints /root/autodl-tmp/logs
cd /root/autodl-tmp

if [ ! -d VoxCPM ]; then
  git clone https://github.com/OpenBMB/VoxCPM.git
fi
cd VoxCPM
pip install -U pip
pip install -e . huggingface_hub

echo ">>> 下载 VoxCPM2 基础权重到数据盘 (/root/autodl-tmp/models/VoxCPM2)..."
huggingface-cli download openbmb/VoxCPM2 --local-dir /root/autodl-tmp/models/VoxCPM2

echo "✅ VoxCPM2 环境与权重就绪！可执行 LoRA 微调或本地推理。"
