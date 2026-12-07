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
  [int]$TimeoutMs = 30000,
  [string]$JsonOut = '',
  [string]$Manifest = ''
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
# 稳定清单优先：截图库每打一局都会增长，按“等步长抽样”会让参与比对的样张随机漂移，
# 同一份代码今天 22 pass、明天 21 pass 1 fail。固定一份可读样张清单，新截图只进探索模式。
$sampleManifestPath = if($Manifest){$Manifest}else{Join-Path $repo 'tools/lol-companion/tests/screenshot-samples.json'}
$usingManifest = $false
if(-not $All -and (Test-Path -LiteralPath $sampleManifestPath)){
  $parsedManifest = $null
  try{ $parsedManifest = Get-Content -LiteralPath $sampleManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json }catch{}
  if($parsedManifest){
    $manifestPicked = @()
    foreach($manifestEntry in @($parsedManifest.images)){
      $manifestPath = [string]$manifestEntry
      if($manifestPath -and (Test-Path -LiteralPath $manifestPath)){ $manifestPicked += $manifestPath }
    }
    if($manifestPicked.Count -ge 3){ $images = @($manifestPicked); $usingManifest = $true }
  }
}if(-not $usingManifest -and -not $All -and $Sample -lt $images.Count){
  $step=$images.Count/$Sample;$picked=@();for($i=0;$i -lt $Sample;$i++){$picked+=$images[[int]($i*$step)]};$images=$picked
}
# 已知的缩放敏感真实截图：截图库数量变化会改变抽样步长，这两例曾经因为
# OCR 把「缩」读成繁体「縮」而在抽样里时有时无。固定跑它们，避免问题悄悄回归。
$mustInclude=@(
  'D:\JinbaoData\augment-frames\20261122-215206-544\panel.jpg',
  'D:\JinbaoData\augment-frames\20261128-213000-095\panel.jpg'
)
foreach($required in $mustInclude){if((Test-Path $required) -and @($images) -notcontains $required){$images=@($images)+$required}}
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
$pass=0;$fail=0;$skipped=0;$rows=@();$cases=@();$warns=@();$skipRows=@()
foreach($image in $images){
  $base=Get-Cards $image
  # 基准图自身连 2 张卡都读不出（面板淡出/详情浮层挡住的过渡帧），无法作为一致性基准。
  # 这类样张记 skip 并在汇总里列出，不拿它判变体失败。
  if($base.Count -lt 2){
    $skipped++
    $skipRows += [pscustomobject]@{Image=$image.Replace($repo+'\','');Reason='baseline_unreadable';Original=("$($base.Count): "+($base.Names -join ' / '))}
    continue
  }
  $bad=@()
  foreach($variant in $variantList){
    if($variant -notmatch '^(\d+)x(\d+)$'){continue}
    $dst=Join-Path $tmp ([guid]::NewGuid().ToString('N')+'.jpg')
    Resize-Image $image $dst ([int]$Matches[1]) ([int]$Matches[2])
    $got=Get-Cards $dst
    $missing=@($base.Names | Where-Object { $got.Names -notcontains $_ })
    $extra=@($got.Names | Where-Object { $base.Names -notcontains $_ })
    # 判定标准：缩放变体不能“丢卡/改名”；变体比基准多读出一张卡属于基准图本身读漏，
    # 只记警告不算失败（实测 20261129-213517-597 的「快步」在 1920 读不出、缩放后反而能读出）。
    $caseOk=(($missing.Count -eq 0) -and ($got.Count -ge $base.Count))
    if($extra.Count -and $missing.Count -eq 0){$warns += [pscustomobject]@{Image=([IO.Path]::GetFileName($image));Variant=$variant;Extra=($extra -join ' / ')}}
    if(-not $caseOk){$bad += $variant}
    $cases += [pscustomobject]@{Scenario=([IO.Path]::GetFileName($image)+' @ '+$variant);Input=$image;Variant=$variant;Expected=($base.Names -join ' / ');Actual=($got.Names -join ' / ');ExpectedCount=$base.Count;ActualCount=$got.Count;Status=if($caseOk){'PASS'}else{'FAIL'}}
  }
  if($base.Exit -ne 0 -and $base.Count -eq 0){$bad += 'capture-failed'}
  if($bad.Count){$fail++;$rows += [pscustomobject]@{Image=$image.Replace($repo+'\','');Original=("$($base.Count): "+($base.Names -join ' / '));BadVariants=($bad -join ',')}}
  else{$pass++}
}
Write-Output ("Screenshot consistency regression: {0} pass, {1} fail, {2} skipped, variants={3}" -f $pass,$fail,$skipped,($variantList -join ','))
if($rows.Count){$rows|Format-Table -Wrap -AutoSize|Out-String -Width 240}
if($skipRows.Count){Write-Output ("Skipped (baseline unreadable): {0}" -f $skipRows.Count);$skipRows|Format-Table -AutoSize|Out-String -Width 200}
if($warns.Count){Write-Output ("Base under-read (variant found extra cards, not a failure): {0}" -f $warns.Count);$warns|Format-Table -AutoSize|Out-String -Width 200}
if($JsonOut){
  try{[IO.File]::WriteAllText($JsonOut,(@{summary=@{pass=$pass;fail=$fail;skipped=$skipped;variants=$variantList};cases=$cases}|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))}catch{}
}
Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
if($fail){exit 1}
exit 0