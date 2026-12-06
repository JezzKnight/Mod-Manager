# 用本地 HTTP 服务 + Edge 无头模式给 web 原型截图。
#
# 用法:
#   pwsh -File tools\shoot_web.ps1                              # 默认画面
#   pwsh -File tools\shoot_web.ps1 -Queries 'layout=list'       # 列表视图（多个用 ; 分隔）
#   pwsh -File tools\shoot_web.ps1 -Queries 'game=mc&character=Changli'
#
# 每张图按查询串自动命名，输出到 web/shots/。
param(
  [string]$Queries = '',
  [int]$Port = 8123,
  [int]$Width = 1360,
  [int]$Height = 840
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$dist = Join-Path $root 'web\dist'
$shots = Join-Path $root 'web\shots'
$py = Join-Path $root '.venv\Scripts\python.exe'
$edge = @(
  "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
  "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $edge) { throw '找不到 msedge.exe' }
if (-not (Test-Path $dist)) { throw "找不到构建产物: $dist（先在 web/ 下 npm run build）" }
New-Item -ItemType Directory -Force -Path $shots | Out-Null

$srv = Start-Process -FilePath $py `
  -ArgumentList '-m', 'http.server', "$Port", '--bind', '127.0.0.1', '--directory', "`"$dist`"" `
  -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 2

# 每次用全新的临时 profile，否则 Edge 会复用 HTTP 缓存，截图看不出改动
$profile = Join-Path $env:TEMP ("dsh-shot-" + [guid]::NewGuid().ToString('N'))
$stamp = [guid]::NewGuid().ToString('N').Substring(0, 8)
$fail = 0

try {
  $null = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/index.html" -UseBasicParsing -TimeoutSec 5
  $list = if ($Queries) { $Queries -split ';' } else { @('') }
  foreach ($q in $list) {
    $name = if ($q) { ($q -replace '[^a-zA-Z0-9]+', '-').Trim('-') } else { 'default' }
    $file = Join-Path $shots "$name.png"
    & $edge --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 `
      --no-first-run --user-data-dir="$profile" --disable-application-cache `
      --virtual-time-budget=6000 --window-size="$Width,$Height" `
      --screenshot="$file" "http://127.0.0.1:$Port/index.html?v=$stamp&$q" 2>&1 | Out-Null
    if (Test-Path $file) {
      'ok  {0,-34} {1,6} KB' -f $name, [math]::Round((Get-Item $file).Length / 1KB)
    } else {
      'ERR {0}' -f $name
      $fail++
    }
  }
} finally {
  Stop-Process -Id $srv.Id -Force -ErrorAction SilentlyContinue
  Remove-Item -Recurse -Force $profile -ErrorAction SilentlyContinue
}
exit $fail
