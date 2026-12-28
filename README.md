# 改口型 + 克隆声音一体化 Skill (`voice-clone-lipsync`)

把三套顶级开源音视频方案封装成「本地零算力预处理 + AutoDL 云显卡按需调度 + 成片 1fps 抽帧质检」一体化工作流，可一键安装为 Antigravity / Codex / Claude Code Skill：

1. **专属声音克隆与播音腔微调**：`OpenBMB/VoxCPM2` + LoRA（云端 RTX 4090 训完下载权重，以后永久免费离线配音）
2. **实拍口播视频高清改口型**：`ByteDance/LatentSync v1.6`（512×512 高清修嘴，说错词直接补录音频换嘴型，不重拍）
3. **单张人像生无限长口播视频**：`MeiGen-AI/InfiniteTalk`（基于 Wan2.1-I2V-14B，头身动作与表情自然联动）

## 一键安装

```bash
git clone https://github.com/tianlening0-hub/voice-clone-lipsync.git
cd voice-clone-lipsync

# macOS / Linux
bash install.sh

# Windows (PowerShell)
.\install.ps1
```

## AutoDL 分级选卡省钱建议

| 任务 | 显存实测 | 推荐 AutoDL 显卡 |
| :--- | :--- | :--- |
| VoxCPM2 LoRA 微调 | 22 ~ 24 GB | **RTX 4090 (24GB)** |
| LatentSync v1.6 实拍改口型 | 18 ~ 20 GB | **RTX 4090 (24GB)**（严禁租 16GB 卡） |
| InfiniteTalk 480P 低显存 | 16 ~ 24 GB | RTX 4090 (24GB) + `--low-vram` |
| InfiniteTalk 720P 原生高清 | 40 GB+ 显存 & 64GB+ 内存 | **RTX 6000D / PRO 6000 (96GB)** |

## 快速上手（本地预处理 + 云端预演）

```bash
# 1. 环境体检
python3 scripts/local_prep.py check-env

# 2. 本地清洗切分干声，生成 VoxCPM2 所需 train.jsonl + LoRA 配置
python3 scripts/local_prep.py prep-voice --input my_voice.mp3 --out-dir ./work_voice --speaker my_voice

# 3. 本地把实拍视频规范转为 25fps + 16kHz 音频（LatentSync v1.6 必做步骤）
python3 scripts/local_prep.py prep-lipsync --video raw.mp4 --audio new_voice.wav --out-dir ./work_lipsync

# 4. 先用 --dry-run 预演 AutoDL 上传与推理命令（去掉 --dry-run 即真实执行）
python3 scripts/autodl_runner.py run-latentsync --work-dir ./work_lipsync --host <AutoDL主机> --port <端口> --dry-run

# 5. 成片拉回本地后，生成 1fps 抽帧拼图肉眼质检
python3 scripts/local_prep.py qa-sheet --video ./work_lipsync/latentsync_v16_out.mp4 --out ./work_lipsync/qa_sheet.jpg
```

## 合规与安全提示
- 仅限克隆和驱动本人或已获明确书面授权的声音与出镜画面。
- 云端推理结束后请务必回到 AutoDL 控制台**立即关机停止计费**。
