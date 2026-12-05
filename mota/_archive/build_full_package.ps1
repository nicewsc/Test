$ErrorActionPreference = 'Stop'
$game = 'C:\Users\wsc\Desktop\MagicTower'
$stage = 'C:\Users\wsc\mota-pkg'
$tool = 'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota'
$zip = 'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota-full.zip'

if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Path "$stage\Games\MagicTower" -Force | Out-Null
New-Item -ItemType Directory -Path "$stage\tool" -Force | Out-Null

Write-Host 'copy game...'
robocopy $game "$stage\Games\MagicTower" /E /XD helper /XF dsh_job.txt dsh_next.txt dsh_opt_beat.txt dsh_panel_error.txt dsh_state.json dsh_cmd.txt dsh_cmd_token.txt /NFL /NDL /NJH /NJS | Out-Null

Write-Host 'copy tool...'
robocopy "$tool\panel" "$stage\tool\panel" /E /XD __pycache__ /XF *.log *.db *.jsonl config.json /NFL /NDL /NJH /NJS | Out-Null
New-Item -ItemType Directory -Path "$stage\tool\_archive" -Force | Out-Null
foreach ($f in 'inject_state5.py','rebuild_calc_scripts.py','install_calc3.py','calc_server2.rb.txt') {
  Copy-Item "$tool\_archive\$f" "$stage\tool\_archive\$f" -Force
}

$batLines = @(
  '@echo off',
  'chcp 65001 >nul',
  'echo === 安装面板到游戏目录 ===',
  'set PY=',
  'where python >nul 2>nul && set PY=python',
  'if "%PY%"=="" (',
  '  echo 没有找到 python，请先安装 Python 3 并勾选 tcl/tk',
  '  pause',
  '  exit /b 1',
  ')',
  '"%PY%" "%~dp0tool\panel\setup_device.py" "%~dp0Games\MagicTower"',
  'if errorlevel 1 (',
  '  echo 安装失败，请确认游戏已关闭',
  '  pause',
  '  exit /b 1',
  ')',
  'echo.',
  'echo 完成！双击 Games\MagicTower\启动面板.bat 开始使用。',
  'pause'
)
Set-Content -Path "$stage\安装.bat" -Value ($batLines -join "`r`n") -Encoding OEM

$readmeLines = @(
  '# 使用说明',
  '',
  '## 一、准备',
  '- 新电脑需要安装 Python 3（安装时勾选 tcl/tk，面板窗口需要）',
  '- 把整个包解压到任意目录，例如 D:\mota-full',
  '',
  '## 二、安装（只需一次）',
  '1. 双击根目录的「安装.bat」',
  '2. 它会：写配置 → 注入脚本 → 重建计算实例 → 生成启动脚本',
  '3. 安装时游戏必须关闭',
  '',
  '## 三、日常使用',
  '1. 双击 Games\MagicTower\启动面板.bat',
  '2. 打开 Games\MagicTower\Game.exe，读档',
  '3. 面板会自动出现，并随游戏启停',
  '',
  '## 四、导出数据',
  '玩完后双击 Games\MagicTower\导出数据.bat',
  '生成 Games\MagicTower\mota-export\mota-data-*.zip，把 zip 发回即可',
  '',
  '## 目录说明',
  '- Games\MagicTower  游戏本体（Data 已注入状态导出脚本）',
  '- tool\panel        面板/计算器脚本',
  '- tool\_archive     注入与计算脚本模板'
)
Set-Content -Path "$stage\使用说明.txt" -Value ($readmeLines -join "`r`n") -Encoding UTF8

Write-Host 'zip...'
if (Test-Path $zip) { Remove-Item $zip -Force }
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($stage, $zip, [IO.Compression.CompressionLevel]::Fastest, $true)

$mb = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "DONE $zip $mb MB"
