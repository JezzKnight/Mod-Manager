# Desktop integration check for a packaged Windows executable, with an isolated mod tree.
param([string]$Executable = "dist/portable/MOD Manager.exe")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$source = (Resolve-Path -LiteralPath $Executable).Path
$fixture = Join-Path $env:TEMP ("mod-manager-smoke-" + [guid]::NewGuid().ToString('N'))
$mods = Join-Path $fixture '游戏 & Mods'
$character = Join-Path $mods '测试角色'
$sample = Join-Path $character '样例模组'
$icons = Join-Path $fixture 'resources/icons/MC'
$config = Join-Path $fixture 'config'
foreach ($dir in @($sample,$icons,$config)) {
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
}
$exe = Join-Path $fixture 'smoke.exe'
Copy-Item -LiteralPath $source -Destination $exe
Copy-Item -LiteralPath 'assets/icon.png' -Destination (Join-Path $icons '测试角色.png')
Copy-Item -LiteralPath 'assets/icon.png' -Destination (Join-Path $sample 'preview.png')
@{active_game='鸣朝';games=@{'鸣朝'=$mods};auto_refresh=@{enabled=$false}} |
    ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $config 'mod_manager_config.json') -Encoding utf8
$previousProfile = $env:WEBVIEW2_USER_DATA_FOLDER
$previousTemp = $env:TEMP
$previousTmp = $env:TMP
try {
    $env:WEBVIEW2_USER_DATA_FOLDER = Join-Path $fixture 'webview'
    $env:TMP = $fixture
    $env:TEMP = $fixture
    $app = Start-Process -FilePath $exe -WorkingDirectory $fixture -WindowStyle Hidden -PassThru
    $deadline = (Get-Date).AddSeconds(20)
    do {
        Start-Sleep -Milliseconds 350
        $app.Refresh()
        if ($app.HasExited) {throw 'Desktop application exited unexpectedly'}
        if ($app.MainWindowHandle -eq 0) { continue }
        $window = [System.Windows.Automation.AutomationElement]::FromHandle($app.MainWindowHandle)
        $nodes = $window.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
        $names = @($nodes | ForEach-Object {$_.Current.Name})
        $switch = $nodes | Where-Object {$_.Current.Name -eq '切换 样例模组'} | Select-Object -First 1
        $thumbs = @(Get-ChildItem (Join-Path $fixture 'mod-manager-thumb-cache') -Filter '*.webp' -ErrorAction Ignore)
        if ($switch -and $thumbs.Count -ge 2) {break}
    } while ((Get-Date) -lt $deadline)
    if (!$switch -or !($names -match '鸣潮') -or !($names -match '测试角色')) {throw "Library UI failed to load. $names"}
    if ($thumbs.Count -lt 2) {throw "Thumbnail generation incomplete. $($thumbs.Count)"}
    $toggle = $switch.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern)
    $toggle.Toggle()
    $disabled = Join-Path $character 'DISABLED 样例模组'
    for ($i=0; $i -lt 40 -and !(Test-Path -LiteralPath $disabled); $i++) {Start-Sleep -Milliseconds 100}
    if (!(Test-Path -LiteralPath $disabled)) {throw 'Desktop switch did not rename the fixture'}
    Write-Output 'PASS: Windows WebView2 startup, legacy config, avatar, preview, native IPC and folder toggle.'
} finally {
    $env:WEBVIEW2_USER_DATA_FOLDER = $previousProfile
    $env:TEMP = $previousTemp
    $env:TMP = $previousTmp
    if ($app -and !$app.HasExited) {
        $null = $app.CloseMainWindow()
        if (!$app.WaitForExit(5000)) { $app.Kill(); $app.WaitForExit() }
    }
    $actual = (Resolve-Path -LiteralPath $fixture).Path
    if ((Split-Path $actual -Parent) -eq (Resolve-Path -LiteralPath $previousTemp).Path -and
        (Split-Path $actual -Leaf) -match '^mod-manager-smoke-[a-f0-9]{32}$') {
        Start-Sleep -Milliseconds 500
        Remove-Item -LiteralPath $actual -Recurse -Force -ErrorAction Continue
    }
}
