# Builds dist\ask_ai_sidebar.ankiaddon, ready to install in Anki or attach to a GitHub release.
$root = $PSScriptRoot
$files = "__init__.py", "config.py", "panel.py", "browser.py", "webview.py", "settings.py",
         "config.json", "config.md", "manifest.json"
$dist = Join-Path $root "dist"
New-Item -ItemType Directory -Force $dist | Out-Null
$zip = Join-Path $dist "ask_ai_sidebar.zip"
$target = Join-Path $dist "ask_ai_sidebar.ankiaddon"
Remove-Item $zip, $target -ErrorAction SilentlyContinue
Compress-Archive -Path ($files | ForEach-Object { Join-Path $root $_ }) -DestinationPath $zip
Rename-Item $zip "ask_ai_sidebar.ankiaddon"
Write-Host "Built $target"
