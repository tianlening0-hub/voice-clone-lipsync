#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_NAME="voice-clone-lipsync"

echo "============================================================"
echo "  安装开源声音克隆 + 改口型 Skill: ${SKILL_NAME}"
echo "  所在目录: ${SKILL_DIR}"
echo "============================================================"

chmod +x "${SKILL_DIR}/scripts/local_prep.py" "${SKILL_DIR}/scripts/autodl_runner.py" "${SKILL_DIR}/templates/"*.sh

mkdir -p "${HOME}/.agents/skills"
ln -sfn "${SKILL_DIR}" "${HOME}/.agents/skills/${SKILL_NAME}"
echo "✅ 已注册全局 Skill 软链: ${HOME}/.agents/skills/${SKILL_NAME} -> ${SKILL_DIR}"

python3 "${SKILL_DIR}/scripts/local_prep.py" check-env
echo ""
echo "🎉 安装与自检完成！现在可以直接在对话里说：「帮我把这段录音预处理成 VoxCPM2 训练集」或「准备 LatentSync 改口型素材」。"
