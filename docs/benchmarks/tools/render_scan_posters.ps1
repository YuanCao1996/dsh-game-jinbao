param(
  [string]$Chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe',
  [string[]]$Only = @('r6', 'r7', 'r8', 'r9')
)

# Render the scan-first posters/banners written by make_scan_posters.py.
# Usage: powershell -NoProfile -File docs/benchmarks/tools/render_scan_posters.ps1 [-Only r9]
$ErrorActionPreference = 'Stop'
$bench = Split-Path $PSScriptRoot -Parent
$rounds = [ordered]@{
  r6 = 'round6-state-v2-2026-12-26'
  r7 = 'round7-multi-scenario-2026-12-26'
  r8 = 'round8-sample-expansion-2026-12-26'
  r9 = 'round9-decision-calibration-2026-12-26'
}
$tmp = Join-Path $env:TEMP 'jinbao-scan-poster-render'
New-Item -ItemType Directory -Path $tmp -Force | Out-Null

foreach ($key in $Only) {
  if (-not $rounds.Contains($key)) { throw "unknown round: $key" }
  $dir = Join-Path $bench (Join-Path $rounds[$key] 'poster')
  foreach ($spec in @(
      @{ Html = 'poster.html'; Png = 'poster.png'; Size = '1200,1800'; Profile = "poster-$key" },
      @{ Html = 'banner.html'; Png = 'banner.png'; Size = '1600,440'; Profile = "banner-$key" }
    )) {
    $out = Join-Path $dir $spec.Png
    Remove-Item -LiteralPath $out -ErrorAction SilentlyContinue
    $profile = Join-Path $tmp $spec.Profile
    $url = 'file:///' + ((Join-Path $dir $spec.Html) -replace '\\', '/' -replace ' ', '%20')
    $args = @(
      '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--disable-extensions',
      "--user-data-dir=$profile", "--window-size=$($spec.Size)", '--force-device-scale-factor=2',
      '--virtual-time-budget=7000', "--screenshot=$out", $url
    )
    $p = Start-Process -FilePath $Chrome -ArgumentList $args -PassThru -Wait -NoNewWindow
    if (-not (Test-Path -LiteralPath $out)) { throw "render failed: $out" }
    Write-Host ("wrote {0} ({1:N0} bytes)" -f $out, (Get-Item -LiteralPath $out).Length)
  }
}
