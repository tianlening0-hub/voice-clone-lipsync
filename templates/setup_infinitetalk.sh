#!/usr/bin/env bash
# AutoDL 一键部署 MeiGen-AI/InfiniteTalk (单图生无限时长口播视频)
# 显存建议：480P 低显存模式 RTX 4090 (24GB)；720P 高质量建议 RTX 6000D / PRO 6000 (96GB) + >=64GB 内存
set -euo pipefail

source /etc/network_turbo 2>/dev/null || true
export HF_ENDPOINT=https://hf-mirror.com

cd /root/autodl-tmp
if [ ! -d InfiniteTalk ]; then
  git clone https://github.com/MeiGen-AI/InfiniteTalk.git
fi
cd InfiniteTalk

pip install -U pip
pip install -r requirements.txt huggingface_hub

mkdir -p weights
echo ">>> 下载 Wan2.1-I2V-14B-480P / chinese-wav2vec2-base / InfiniteTalk 权重（文件较大，请耐心等待）..."
huggingface-cli download Wan-AI/Wan2.1-I2V-14B-480P --local-dir weights/Wan2.1-I2V-14B-480P
huggingface-cli download TencentGameMate/chinese-wav2vec2-base --local-dir weights/chinese-wav2vec2-base
huggingface-cli download MeiGen-AI/InfiniteTalk --local-dir weights/InfiniteTalk

echo "✅ InfiniteTalk 基础环境与 480P 权重就绪！如需 720P 请同步下载 Wan-AI/Wan2.1-I2V-14B-720P。"
