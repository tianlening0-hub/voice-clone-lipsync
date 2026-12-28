$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SkillName = "voice-clone-lipsync"
$TargetRoot = Join-Path $env:USERPROFILE ".agents\skills"
New-Item -ItemType Directory -Force -Path $TargetRoot | Out-Null
$LinkPath = Join-Path $TargetRoot $SkillName
if (Test-Path $LinkPath) { Remove-Item -Recurse -Force $LinkPath }
cmd /c mklink /J "$LinkPath" "$SkillDir" | Out-Null
Write-Host "✅ 已注册全局 Skill 目录: $LinkPath -> $SkillDir"
python "$SkillDir\scripts\local_prep.py" check-env
