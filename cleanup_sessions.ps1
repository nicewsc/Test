# 删除除当前会话外的所有会话（关闭 DSH 后运行）
# 用法：右键「使用 PowerShell 运行」，或在 pwsh 里执行本文件

$ErrorActionPreference = 'Stop'

$keep = 'session-c5ceed88-c3fd-471a-a3b0-28cffe982224'
$home_ = Join-Path $env:USERPROFILE '.dsh'
$sessionsRoot = Join-Path $home_ 'sessions'
$projRoot = Join-Path $home_ 'storages\session_projcache\sessions'
$wsFile = Join-Path $home_ 'storages\workspace.json'

if (Get-Process -Name 'DeepSeek Harness' -ErrorAction SilentlyContinue) {
  Write-Host '检测到 DSH 正在运行，请先完全退出再执行本脚本。' -ForegroundColor Yellow
  exit 1
}

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
Copy-Item $wsFile "$wsFile.bak-$stamp"
Write-Host "已备份 workspace.json -> workspace.json.bak-$stamp"

$removedDirs = 0
Get-ChildItem $sessionsRoot -Directory | ForEach-Object {
  Get-ChildItem $_.FullName -Directory | ForEach-Object {
    if ($_.Name -ne $keep) {
      Remove-Item $_.FullName -Recurse -Force
      $removedDirs++
    }
  }
}
Write-Host "已删除会话目录：$removedDirs 个"

$removedCache = 0
if (Test-Path $projRoot) {
  Get-ChildItem $projRoot -File -Filter 'session-*.json' | ForEach-Object {
    if ($_.BaseName -ne $keep) {
      Remove-Item $_.FullName -Force
      $removedCache++
    }
  }
}
Write-Host "已删除投影缓存：$removedCache 个"

$data = Get-Content $wsFile -Raw -Encoding UTF8 | ConvertFrom-Json
$data.global.archivedSessionIds = @()

$keptIn = @()
foreach ($prop in $data.tables.workspaces.PSObject.Properties) {
  $ws = $prop.Value
  $ids = @($ws.sessionIds | Where-Object { $_ -eq $keep })
  $had = @($ws.sessionIds).Count
  $ws.sessionIds = $ids
  if ($ids.Count -gt 0) { $keptIn += $prop.Name }
  Write-Host ("工作区 {0}: {1} -> {2} 条" -f $prop.Name, $had, $ids.Count)
}

$data | ConvertTo-Json -Depth 20 | Set-Content $wsFile -Encoding UTF8
Write-Host "workspace.json 已更新，保留会话所在工作区：$($keptIn -join ', ')"
Write-Host '完成。' -ForegroundColor Green
