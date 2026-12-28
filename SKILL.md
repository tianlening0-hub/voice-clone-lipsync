---
name: voice-clone-lipsync
description: 开源声音克隆（VoxCPM2 + LoRA 专属播音腔微调）、单图生无限时长口播视频（AutoDL + InfiniteTalk）与实拍视频高清改口型（AutoDL + ByteDance/LatentSync v1.6）一体化工作流 Skill。提供本地干声清洗切分、25fps 规范转码、AutoDL 云显卡一键部署/推理/拉片、以及成片 1fps 抽帧质检。
---

# 改口型 + 克隆声音一体化 Skill (`voice-clone-lipsync`)

当用户需要以下任意一项任务时触发本 Skill：
1. **声音克隆与 LoRA 微调**：用 `OpenBMB/VoxCPM2` 训练个人专属免费离线播音腔。
2. **图片生口播视频**：用 AutoDL 云显卡 + `MeiGen-AI/InfiniteTalk` 从单张人像照片 + 配音生成自然动作的长口播视频。
3. **实拍视频改口型**：用 AutoDL 云显卡 + `ByteDance/LatentSync v1.6`（512×512）把说错词/换台词的实拍视频无缝对齐新音频口型。

## 显卡选型速查（帮用户省钱，按需租卡）

| 任务 | 显存实测需求 | AutoDL 推荐显卡 | 参考费用 |
| :--- | :--- | :--- | :--- |
| VoxCPM2 推理（单条） | 8 ~ 16 GB | 本地电脑或 RTX 4090 (24GB) | 本地免费 / 云端 ~¥2~3/时 |
| VoxCPM2 LoRA 专属声线微调 | ~22 ~ 24 GB | **RTX 4090 (24GB)** | ~¥2~3/时（训完下载权重永久离线用） |
| LatentSync v1.6 实拍改口型 (512×512) | 18 ~ 20 GB | **RTX 4090 (24GB)**（短视频足够；禁租 16GB 卡） | ~¥2~3/时 |
| InfiniteTalk 图片生口播 (480P 量化/低显存) | 16 ~ 24 GB | RTX 4090 (24GB) + `--num_persistent_param_in_dit 0` | ~¥2~3/时 |
| InfiniteTalk 图片生口播 (720P 原生高质量) | 40 GB+ 显存 & 64GB+ 内存 | **RTX 6000D / PRO 6000 (96GB)** 或 A100 | ~¥9~10/时 |

## 标准四步执行流程

### 第 1 步：本地环境体检
```bash
python3 scripts/local_prep.py check-env
```
确认 `ffmpeg`、`ffprobe`、`ssh`、`scp` 全部就绪。

### 第 2 步：本地素材预处理（先在本地跑完再传云端，最省算力费！）
- **准备声音克隆 / LoRA 训练集**（自动降噪高通滤波、响度标准化、16kHz 单声道 WAV、按静音切片生成 `train.jsonl` + `voxcpm2_lora_config.yaml`）：
```bash
python3 scripts/local_prep.py prep-voice \
  --input /path/to/my_voice_raw.mp3 \
  --out-dir ./work_voice \
  --speaker my_voice
```
- **准备 LatentSync v1.6 实拍改口型素材**（强制转码为模型训练帧率 **25fps** + 16kHz 单声道音频 + 核对时长差）：
```bash
python3 scripts/local_prep.py prep-lipsync \
  --video /path/to/shot_raw.mp4 \
  --audio /path/to/new_voice.wav \
  --out-dir ./work_lipsync
```
- **准备 InfiniteTalk 图片生口播素材**（校验人像图尺寸 + 生成标准 `infinitetalk_input.json`）：
```bash
python3 scripts/local_prep.py prep-infinitetalk \
  --image /path/to/portrait.png \
  --audio /path/to/voice.wav \
  --prompt "A tech creator speaking naturally to the camera in a warm studio, subtle hand gestures" \
  --out-dir ./work_infinitetalk
```

### 第 3 步：AutoDL 云端部署与一键跑任务（支持 `--dry-run` 先预演命令）
拿到 AutoDL 实例的 SSH 地址与端口后（如 `root@connect.bjb1.seetacloud.com -p 31234`）：

```bash
# 1) 首次建环境（三选一：voxcpm2 / latentsync16 / infinitetalk）
python3 scripts/autodl_runner.py setup \
  --task latentsync16 \
  --host connect.bjb1.seetacloud.com --port 31234 --dry-run

# 2) 上传素材 + 显存防爆自检 + 远端推理 + 自动回传成片
python3 scripts/autodl_runner.py run-latentsync \
  --work-dir ./work_lipsync \
  --host connect.bjb1.seetacloud.com --port 31234 --dry-run

# 3) 单图生口播（480p / 720p）
python3 scripts/autodl_runner.py run-infinitetalk \
  --work-dir ./work_infinitetalk \
  --size infinitetalk-480 \
  --host connect.bjb1.seetacloud.com --port 31234 --dry-run

# 4) VoxCPM2 LoRA 微调
python3 scripts/autodl_runner.py train-voxcpm2 \
  --work-dir ./work_voice \
  --host connect.bjb1.seetacloud.com --port 31234 --dry-run
```
去掉 `--dry-run` 即通过本机 SSH/SCP 真实执行。**切记跑完立刻在 AutoDL 控制台关机停计费！**

### 第 4 步：成片 1fps 抽帧质检
```bash
python3 scripts/local_prep.py qa-sheet \
  --video /path/to/result.mp4 \
  --out /path/to/qa_contact_sheet.jpg
```
检查每 1 秒的口型自然度、面部边缘是否发糊、音画时长是否对齐。

## 注意事项与合规边界
- **声音与肖像授权**：仅用于本人已授权的声音和出镜画面，严禁克隆或伪造未经授权的他人声音/面孔。
- **VoxCPM2 关键参数坑**：`config.yaml` 中 `sample_rate` 必须填 `16000`（对齐编码器输入），不要误填解码输出采样率。
- **LatentSync v1.6 关键参数坑**：输入视频必须先转为 **25fps**，且显存需 ≥ 20GB（如 RTX 4090 24GB）；16GB 卡大概率在扩散阶段 OOM。
- **AutoDL 国内加速**：云端拉 GitHub / HuggingFace 模型前，模板脚本会自动启用 `source /etc/network_turbo` 与 `HF_ENDPOINT=https://hf-mirror.com`。
