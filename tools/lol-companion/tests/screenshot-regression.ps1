param(
  [string]$Root = 'D:\JinbaoData\augment-frames',
  [string]$DiagnosticsRoot = 'D:\JinbaoData\overlay-diagnostics',
  [string]$HandoffRoot = 'D:\work\DSH\handoff\shots',
  [string]$NegativeRoot = 'D:\JinbaoData\highlights',
  [string]$ExtraNegativeRoot = 'C:\Users\Administrator\Pictures\Screenshots',
  [switch]$IncludeDiagnostics,
  [switch]$IncludeNegatives,
  [string]$CaptureScript = '',
  [int]$Sample = 20,
  [switch]$All,
  [string]$Variants = '1280x720,1600x900,2560x1440',
  [int]$TimeoutMs = 30000
)
$ErrorActionPreference='Stop'
$repo = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
if(!$CaptureScript){$CaptureScript=Join-Path $repo 'tools/lol-companion/capture-augments.ps1'}
if(!(Test-Path $CaptureScript)){throw "capture script not found: $CaptureScript"}
$images=@()
if(Test-Path $Root){$images += @(Get-ChildItem $Root -Recurse -File -Include 'panel.jpg' -ErrorAction SilentlyContinue | ForEach-Object {$_.FullName})}
if(Test-Path $HandoffRoot){$images += @(Get-ChildItem $HandoffRoot -Recurse -File -Include '*-augment.png','*-augment.jpg' -ErrorAction SilentlyContinue | ForEach-Object {$_.FullName})}
if($IncludeNegatives){
  foreach($nr in @($NegativeRoot,$ExtraNegativeRoot)){
    if(Test-Path $nr){$images += @(Get-ChildItem $nr -Recurse -File -Include '*.jpg','*.png' -ErrorAction SilentlyContinue | ForEach-Object {$_.FullName})}
  }
}
if($IncludeDiagnostics -and (Test-Path $DiagnosticsRoot)){$images += @(Get-ChildItem $DiagnosticsRoot -Recurse -File -Include 'frame-*.jpg','frame-*.png' -ErrorAction SilentlyContinue | ForEach-Object {$_.FullName})}
$images=@($images|Sort-Object)
if(!$images.Count){throw "no screenshots found under $Root"}
if(-not $All -and $Sample -lt $images.Count){
  $step=$images.Count/$Sample;$picked=@();for($i=0;$i -lt $Sample;$i++){$picked+=$images[[int]($i*$step)]};$images=$picked
}
$tmp=Join-Path $env:TEMP ('jinbao-screen-reg-'+[guid]::NewGuid().ToString('N'));New-Item -ItemType Directory -Force -Path $tmp|Out-Null
$variantList=@($Variants -split ',' | Where-Object {$_})
Add-Type -AssemblyName System.Drawing
function Norm([string]$v){if($null -eq $v){return ''};return (($v -replace '\s+','') -replace '[·・：:，,。.!！?？\-]','')}
function Resize-Image([string]$src,[string]$dst,[int]$w,[int]$h){
  $img=[Drawing.Image]::FromFile($src)
  try{$bmp=New-Object Drawing.Bitmap $w,$h;$g=[Drawing.Graphics]::FromImage($bmp)
    try{$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic;$g.DrawImage($img,0,0,$w,$h)}finally{$g.Dispose()}
    try{$bmp.Save($dst,[Drawing.Imaging.ImageFormat]::Png)}finally{$bmp.Dispose()}
  }finally{$img.Dispose()}
}
function Get-Cards([string]$image){
  $raw=& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $CaptureScript -ImagePath $image -StateDir $tmp -Focus full 2>$null | Out-String
  $code=$LASTEXITCODE
  $value=$null;try{$value=($raw.Trim()|ConvertFrom-Json)}catch{}
  $names=@()
  if($value -and $value.titleLines){$names=@($value.titleLines|ForEach-Object{Norm ([string]$_.text)}|Where-Object{$_}|Sort-Object)}
  return [pscustomobject]@{Names=$names;Count=@($names).Count;Exit=$code;Raw=$value}
}
$pass=0;$fail=0;$rows=@()
foreach($image in $images){
  $base=Get-Cards $image
  $bad=@()
  foreach($variant in $variantList){
    if($variant -notmatch '^(\d+)x(\d+)$'){continue}
    $dst=Join-Path $tmp ([guid]::NewGuid().ToString('N')+'.jpg')
    Resize-Image $image $dst ([int]$Matches[1]) ([int]$Matches[2])
    $got=Get-Cards $dst
    if(($got.Count -ne $base.Count) -or (Compare-Object $base.Names $got.Names)){$bad += $variant}
  }
  if($base.Exit -ne 0 -and $base.Count -eq 0){$bad += 'capture-failed'}
  if($bad.Count){$fail++;$rows += [pscustomobject]@{Image=$image.Replace($repo+'\','');Original=("$($base.Count): "+($base.Names -join ' / '));BadVariants=($bad -join ',')}}
  else{$pass++}
}
Write-Output ("Screenshot consistency regression: {0} pass, {1} fail, variants={2}" -f $pass,$fail,($variantList -join ','))
if($rows.Count){$rows|Format-Table -Wrap -AutoSize|Out-String -Width 240}
Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
if($fail){exit 1}
exit 0