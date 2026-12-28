#!/usr/bin/env python3
"""AutoDL SSH/SCP orchestrator for VoxCPM2 LoRA, InfiniteTalk, and ByteDance LatentSync v1.6.

Supports --dry-run to preview exact commands locally without touching any cloud instance.
Includes automatic nvidia-smi VRAM preflight checks and AutoDL China network acceleration.
"""

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = SKILL_ROOT / "templates"


def ssh_base(args):
    cmd = ["ssh", "-p", str(args.port), "-o", "StrictHostKeyChecking=accept-new"]
    if args.identity:
        cmd += ["-i", args.identity]
    cmd.append(f"{args.user}@{args.host}")
    return cmd


def scp_base(args):
    cmd = ["scp", "-P", str(args.port), "-o", "StrictHostKeyChecking=accept-new", "-r"]
    if args.identity:
        cmd += ["-i", args.identity]
    return cmd


def vram_guard_snippet(min_gb: int, task_name: str) -> str:
    return (
        f"VRAM_MB=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -n 1); "
        f"echo \"[Preflight] GPU VRAM: ${{VRAM_MB}} MiB (Required >= {min_gb * 1024} MiB for {task_name})\"; "
        f"if [ \"${{VRAM_MB:-0}}\" -lt {min_gb * 1024} ]; then "
        f"echo \"[ERROR] 显存不足！{task_name} 至少需要 {min_gb}GB 显存，请更换更高规格显卡避免 OOM。\"; exit 2; fi"
    )


def exec_steps(steps, dry_run: bool):
    if dry_run:
        print(json.dumps({
            "mode": "DRY_RUN",
            "steps": [{"label": lbl, "command": " ".join(shlex.quote(c) for c in cmd)} for lbl, cmd in steps]
        }, ensure_ascii=False, indent=2))
        return

    for lbl, cmd in steps:
        print(f"\n>>> [{lbl}]")
        proc = subprocess.run(cmd)
        if proc.returncode != 0:
            print(f"❌ Step failed ({proc.returncode}): {lbl}", file=sys.stderr)
            sys.exit(proc.returncode)
    print("\n✅ 全部云端步骤执行完成！别忘了去 AutoDL 控制台及时关机停计费。")


def cmd_setup(args):
    tpl_map = {
        "voxcpm2": TEMPLATES_DIR / "setup_voxcpm2.sh",
        "latentsync16": TEMPLATES_DIR / "setup_latentsync16.sh",
        "infinitetalk": TEMPLATES_DIR / "setup_infinitetalk.sh",
    }
    tpl = tpl_map[args.task]
    remote_script = f"/root/autodl-tmp/{tpl.name}"
    steps = [
        ("上传安装脚本到 AutoDL 数据盘", scp_base(args) + [str(tpl), f"{args.user}@{args.host}:{remote_script}"]),
        ("远端执行环境安装与模型下载", ssh_base(args) + [f"bash {remote_script}"]),
    ]
    exec_steps(steps, args.dry_run)


def cmd_train_voxcpm2(args):
    work_dir = Path(args.work_dir).expanduser().resolve()
    remote_data = "/root/autodl-tmp/voice_data"
    remote_cmd = " && ".join([
        vram_guard_snippet(22, "VoxCPM2 LoRA 微调"),
        "source /etc/network_turbo 2>/dev/null || true",
        "export HF_ENDPOINT=https://hf-mirror.com",
        "cd /root/autodl-tmp/VoxCPM",
        "voxcpm validate --manifest /root/autodl-tmp/voice_data/train.jsonl",
        "python scripts/train_voxcpm_finetune.py --config_path /root/autodl-tmp/voice_data/voxcpm2_lora_config.yaml",
    ])
    steps = [
        ("创建远端数据目录", ssh_base(args) + [f"mkdir -p {remote_data}"]),
        ("上传清洗后的干声训练集与 LoRA 配置", scp_base(args) + [str(work_dir) + "/.", f"{args.user}@{args.host}:{remote_data}/"]),
        ("显存体检 + 数据校验 + 启动 VoxCPM2 LoRA 微调", ssh_base(args) + [remote_cmd]),
    ]
    exec_steps(steps, args.dry_run)


def cmd_run_latentsync(args):
    work_dir = Path(args.work_dir).expanduser().resolve()
    remote_job = "/root/autodl-tmp/latentsync_job"
    out_local = work_dir / "latentsync_v16_out.mp4"
    remote_cmd = " && ".join([
        vram_guard_snippet(20, "ByteDance LatentSync v1.6 (512x512)"),
        "cd /root/autodl-tmp/LatentSync",
        (
            "python -m scripts.inference "
            "--unet_config_path configs/unet/stage2_512.yaml "
            "--inference_ckpt_path checkpoints/latentsync_unet.pt "
            f"--inference_steps {args.steps} "
            f"--guidance_scale {args.guidance} "
            f"--video_path {remote_job}/input_25fps.mp4 "
            f"--audio_path {remote_job}/input_audio_16k.wav "
            f"--video_out_path {remote_job}/latentsync_v16_out.mp4"
        ),
    ])
    steps = [
        ("创建远端作业目录", ssh_base(args) + [f"mkdir -p {remote_job}"]),
        ("上传 25fps 视频与 16kHz 音频", scp_base(args) + [
            str(work_dir / "input_25fps.mp4"),
            str(work_dir / "input_audio_16k.wav"),
            f"{args.user}@{args.host}:{remote_job}/"
        ]),
        ("显存体检 + 运行 LatentSync v1.6 改口型推理", ssh_base(args) + [remote_cmd]),
        ("拉回改口型成片到本地", scp_base(args) + [f"{args.user}@{args.host}:{remote_job}/latentsync_v16_out.mp4", str(out_local)]),
    ]
    exec_steps(steps, args.dry_run)


def cmd_run_infinitetalk(args):
    work_dir = Path(args.work_dir).expanduser().resolve()
    remote_job = "/root/autodl-tmp/infinitetalk_job"
    out_local = work_dir / f"infinitetalk_{args.size}.mp4"
    min_vram = 40 if args.size == "infinitetalk-720" else 20
    low_vram_flag = " --num_persistent_param_in_dit 0" if args.low_vram else ""
    ckpt_subdir = "Wan2.1-I2V-14B-720P" if args.size == "infinitetalk-720" else "Wan2.1-I2V-14B-480P"

    remote_cmd = " && ".join([
        vram_guard_snippet(min_vram, f"InfiniteTalk ({args.size})"),
        "cd /root/autodl-tmp/InfiniteTalk",
        (
            "python generate_infinitetalk.py "
            f"--ckpt_dir weights/{ckpt_subdir} "
            "--wav2vec_dir weights/chinese-wav2vec2-base "
            "--infinitetalk_dir weights/InfiniteTalk/single/infinitetalk.safetensors "
            f"--input_json {remote_job}/infinitetalk_input.json "
            f"--size {args.size} "
            f"--sample_steps {args.steps} "
            "--mode streaming --motion_frame 9"
            f"{low_vram_flag} "
            f"--save_file {remote_job}/infinitetalk_res"
        ),
    ])
    steps = [
        ("创建远端作业目录", ssh_base(args) + [f"mkdir -p {remote_job}"]),
        ("上传人像图、16kHz 配音与任务 JSON", scp_base(args) + [str(work_dir) + "/.", f"{args.user}@{args.host}:{remote_job}/"]),
        (f"显存体检 + 运行 InfiniteTalk ({args.size}) 生成口播视频", ssh_base(args) + [remote_cmd]),
        ("拉回生成的口播成片到本地", scp_base(args) + [f"{args.user}@{args.host}:{remote_job}/infinitetalk_res.mp4", str(out_local)]),
    ]
    exec_steps(steps, args.dry_run)


def add_ssh_args(subparser):
    subparser.add_argument("--host", required=True, help="AutoDL SSH host (e.g. connect.bjb1.seetacloud.com)")
    subparser.add_argument("--port", type=int, required=True, help="AutoDL SSH port")
    subparser.add_argument("--user", default="root")
    subparser.add_argument("--identity", default="", help="Optional SSH private key path")
    subparser.add_argument("--dry-run", action="store_true", help="Print commands only without executing")


def main():
    p = argparse.ArgumentParser(description="AutoDL cloud runner for voice-clone-lipsync Skill")
    sub = p.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("setup", help="Upload & run AutoDL setup script for a model")
    ps.add_argument("--task", choices=["voxcpm2", "latentsync16", "infinitetalk"], required=True)
    add_ssh_args(ps)

    pt = sub.add_parser("train-voxcpm2", help="Upload dataset & run VoxCPM2 LoRA fine-tuning")
    pt.add_argument("--work-dir", required=True)
    add_ssh_args(pt)

    pl = sub.add_parser("run-latentsync", help="Run ByteDance LatentSync v1.6 lip-sync on AutoDL")
    pl.add_argument("--work-dir", required=True)
    pl.add_argument("--steps", type=int, default=20)
    pl.add_argument("--guidance", type=float, default=1.5)
    add_ssh_args(pl)

    pi = sub.add_parser("run-infinitetalk", help="Run MeiGen-AI InfiniteTalk image-to-talking-video on AutoDL")
    pi.add_argument("--work-dir", required=True)
    pi.add_argument("--size", choices=["infinitetalk-480", "infinitetalk-720"], default="infinitetalk-480")
    pi.add_argument("--steps", type=int, default=40)
    pi.add_argument("--low-vram", action="store_true", help="Enable --num_persistent_param_in_dit 0 for 24GB GPUs")
    add_ssh_args(pi)

    args = p.parse_args()
    {
        "setup": cmd_setup,
        "train-voxcpm2": cmd_train_voxcpm2,
        "run-latentsync": cmd_run_latentsync,
        "run-infinitetalk": cmd_run_infinitetalk,
    }[args.cmd](args)


if __name__ == "__main__":
    main()
