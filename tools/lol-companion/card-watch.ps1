# 卡片选择视觉判定：连续采样三张强化卡，找出"只有它在变"的那张。
#
# 原理（见 handoff/15-强化选择视觉判定方案.md）：
#   面板打开时三张卡像素静止；悬停或点击只让**那一张**出现动画；
#   面板关闭时三张一起淡出。所以判据是"存在唯一一张相对自身基线偏离、另两张不动"。
#
# 抓屏函数可注入，便于用合成帧离线验证判定逻辑，不依赖真实对局。

if(-not('JinbaoCardWatch' -as [type])){
 Add-Type -AssemblyName System.Drawing
 Add-Type -AssemblyName System.Windows.Forms
 Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public static class JinbaoCardWatch {
 [StructLayout(LayoutKind.Sequential)] public struct Rect { public int Left, Top, Right, Bottom; }
 [StructLayout(LayoutKind.Sequential)] public struct Point { public int X, Y; }
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hwnd, out Rect rect);
 [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr hwnd, ref Point point);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out Rect rect);
 // PW_RENDERFULLCONTENT=2：抓窗口自身内容，不含覆盖在上面的其它窗口（我们的悬浮窗）。
 [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd, IntPtr hdc, uint flags);
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hwnd, System.Text.StringBuilder text, int max);
 [DllImport("user32.dll")] public static extern short GetAsyncKeyState(int vKey);

 // 32x12 灰度缩略图：足以体现缩放/发光动画，又便宜到可以 20Hz 跑。
 public static byte[] Signature(Bitmap source) {
  int w = 32, h = 12;
  using (Bitmap small = new Bitmap(w, h, PixelFormat.Format32bppArgb))
  using (Graphics g = Graphics.FromImage(small)) {
   g.InterpolationMode = System.Drawing.Drawing2D.InterpolationMode.Bilinear;
   g.DrawImage(source, 0, 0, w, h);
   BitmapData data = small.LockBits(new Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
   try {
    int stride = Math.Abs(data.Stride);
    byte[] raw = new byte[stride * h];
    Marshal.Copy(data.Scan0, raw, 0, raw.Length);
    byte[] grey = new byte[w * h];
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
     int at = y * stride + x * 4;
     grey[y * w + x] = (byte)((raw[at] * 29 + raw[at + 1] * 150 + raw[at + 2] * 77) >> 8);
    }
    return grey;
   } finally { small.UnlockBits(data); }
  }
 }

 // 平均绝对差：0 表示完全相同，越大变化越剧烈。
 public static double Difference(byte[] a, byte[] b) {
  if (a == null || b == null || a.Length != b.Length) return 255.0;
  long sum = 0;
  for (int i = 0; i < a.Length; i++) sum += Math.Abs(a[i] - b[i]);
  return (double)sum / a.Length;
 }
}
'@
}

# 三张卡的矩形：与 OCR 裁剪同一套系数，完全由窗口尺寸推导。
# 2026-11-21：原来只截到名字条（高 0.11h），卡片美术与选中描边全在框外，三张卡的差分
# 只剩文字发光（比值 1.2 左右），判不出选中。改成覆盖整张卡：高 0.30h、上移到 0.20h。
function Get-JinbaoCardRects([int]$width,[int]$height,[int]$count=3){
$w=[int]($height*0.302);$h=[int]($height*0.36);$y=[int]($height*0.14)
$offsetX=if($count -eq 4){-0.661}else{-0.4713}
$rects=New-Object System.Collections.ArrayList
for($slot=0;$slot -lt $count;$slot++){
$x=[int]($width/2+$height*($offsetX+0.3413*$slot))
[void]$rects.Add([pscustomobject]@{slot=$slot;x=$x;y=$y;width=$w;height=$h})
}
return ,$rects.ToArray()
}


# 我们自己的悬浮窗矩形（判断它是否压在卡面上）。一轮面板期间窗口不动，查一次即可。
function Get-JinbaoOverlayRect {
 $wins=Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -like '金宝*' }
 $union=$null
 foreach($win in $wins){
  $r=New-Object JinbaoCardWatch+Rect
  if([JinbaoCardWatch]::GetWindowRect($win.MainWindowHandle,[ref]$r)){
   $rect=[pscustomobject]@{x=$r.Left;y=$r.Top;width=$r.Right-$r.Left;height=$r.Bottom-$r.Top}
   if(-not $union){$union=$rect}else{
    $x1=[Math]::Min($union.x,$rect.x);$y1=[Math]::Min($union.y,$rect.y)
    $x2=[Math]::Max($union.x+$union.width,$rect.x+$rect.width);$y2=[Math]::Max($union.y+$union.height,$rect.y+$rect.height)
    $union=[pscustomobject]@{x=$x1;y=$y1;width=$x2-$x1;height=$y2-$y1}
   }
  }
 }
 return $union
}

# 两个矩形是否相交
function Test-JinbaoRectOverlap($a,$b){
 if(-not $a -or -not $b){return $false}
 return ($a.x -lt ($b.x+$b.width)) -and (($a.x+$a.width) -gt $b.x) -and ($a.y -lt ($b.y+$b.height)) -and (($a.y+$a.height) -gt $b.y)
}

# PrintWindow 抓游戏窗口整帧（失败返回 $null，调用方回退屏幕抓取）
function Get-JinbaoWindowBitmap([IntPtr]$hwnd,[int]$width,[int]$height){
 try{
  $bmp=New-Object Drawing.Bitmap $width,$height
  $g=[Drawing.Graphics]::FromImage($bmp)
  $ok=$false
  try{$hdc=$g.GetHdc();try{$ok=[JinbaoCardWatch]::PrintWindow($hwnd,$hdc,2)}finally{$g.ReleaseHdc($hdc)}}finally{$g.Dispose()}
  if(-not $ok){$bmp.Dispose();return $null}
  # 全黑说明这个游戏窗口抓不到内容（DX 全屏常见），必须回退屏幕抓取，
  # 否则选卡判定会退化成"画面没变化"，整局都记不到选择。
  $dark=$true
  for($sx=0;$sx -lt $bmp.Width;$sx+=[Math]::Max(1,[int]($bmp.Width/8))){
   for($sy=0;$sy -lt $bmp.Height;$sy+=[Math]::Max(1,[int]($bmp.Height/8))){
    $pixel=$bmp.GetPixel($sx,$sy)
    if(($pixel.R+$pixel.G+$pixel.B) -gt 24){$dark=$false;break}
   }
   if(-not $dark){break}
  }
  if($dark){$bmp.Dispose();return $null}
  return $bmp
 }catch{return $null}
}

# 从整窗位图裁出三张卡
function Get-JinbaoCroppedFrame($source,[int]$width,[int]$height){
 $frame=New-Object System.Collections.ArrayList
 foreach($rect in (Get-JinbaoCardRects $width $height $CardCount)){
  $bmp=New-Object Drawing.Bitmap $rect.width,$rect.height
  $g=[Drawing.Graphics]::FromImage($bmp)
  try{$src=New-Object Drawing.Rectangle $rect.x,$rect.y,$rect.width,$rect.height
      $dst=New-Object Drawing.Rectangle 0,0,$rect.width,$rect.height
      $g.DrawImage($source,$dst,$src,[Drawing.GraphicsUnit]::Pixel)}finally{$g.Dispose()}
  [void]$frame.Add($bmp)
 }
 return ,$frame.ToArray()
}
# 抓一帧的三张卡片。$Copy 可注入（测试用），默认直接 CopyFromScreen。
function Get-JinbaoCardFrame {
 param([int]$width,[int]$height,[int]$originX,[int]$originY,[scriptblock]$Copy,[IntPtr]$Hwnd,[object]$OverlayRect,[int]$CardCount=3)
 # 悬浮窗压住卡面时，屏幕抓取会把我们自己的界面文字读进去（实测读到过「角色与语音」）。
 # 这时改用 PrintWindow 抓游戏窗口自身内容再裁剪；不相交时仍走快速的屏幕抓取。
 if($Hwnd -and $Hwnd -ne [IntPtr]::Zero){
  $hit=$false
  foreach($r in (Get-JinbaoCardRects $width $height $CardCount)){
   $screen=[pscustomobject]@{x=$originX+$r.x;y=$originY+$r.y;width=$r.width;height=$r.height}
   if(Test-JinbaoRectOverlap $screen $OverlayRect){$hit=$true;break}
  }
  if($hit){
   $whole=Get-JinbaoWindowBitmap $Hwnd $width $height
   if($whole){try{return ,(Get-JinbaoCroppedFrame $whole $width $height)}finally{$whole.Dispose()}}
  }
 }
 $frame=New-Object System.Collections.ArrayList
 foreach($rect in (Get-JinbaoCardRects $width $height $CardCount)){
  $bmp=[Drawing.Bitmap]::new($rect.width,$rect.height)
  if($Copy){ & $Copy $bmp ($originX+$rect.x) ($originY+$rect.y) }
  else{
   $graphics=[Drawing.Graphics]::FromImage($bmp)
   try{$graphics.CopyFromScreen($originX+$rect.x,$originY+$rect.y,0,0,$bmp.Size)}finally{$graphics.Dispose()}
  }
  [void]$frame.Add($bmp)
 }
 return ,$frame.ToArray()
}

# 判定主循环。$Capture 返回长度 3 的 Bitmap 数组。
# 判定失败时把「变化前 / 变化后」两组卡片存成 PNG，供视觉模型兜底。
# 每条 strip 是三张卡横排 2 倍放大：单张卡太小，模型分不清描边与缩放的差异。
function Save-JinbaoCardFrames {
 param([Parameter(Mandatory=$true)]$Result,[Parameter(Mandatory=$true)][string]$Directory)
 if(-not $Result.baselineFrames -or -not $Result.lastFrames){ return $null }
 New-Item -ItemType Directory -Force -Path $Directory | Out-Null
 $saved=@()
 foreach($pair in @(@('baseline',$Result.baselineFrames),@('last',$Result.lastFrames))){
  $frames=$pair[1];if(-not $frames -or $frames.Count -lt 2){ continue }
  $width=0;foreach($bmp in $frames){ $width+=$bmp.Width*2 }
  $height=$frames[0].Height*2
  $strip=[Drawing.Bitmap]::new($width,$height)
  $graphics=[Drawing.Graphics]::FromImage($strip)
  try{
   $graphics.InterpolationMode='HighQualityBicubic'
   $offset=0
   foreach($bmp in $frames){ $graphics.DrawImage($bmp,$offset,0,$bmp.Width*2,$bmp.Height*2);$offset+=$bmp.Width*2 }
  }finally{ $graphics.Dispose() }
  $path=Join-Path $Directory ($pair[0]+'.png')
  $strip.Save($path,[Drawing.Imaging.ImageFormat]::Png);$strip.Dispose();$saved+=$path
 }
 return $saved
}
function Get-JinbaoClickSlot([string]$Path,[long]$Since,[long]$Now,[int]$count=3){
 try{
  Add-Type -AssemblyName System.Windows.Forms -ErrorAction SilentlyContinue
  $bounds=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $H=[double]$bounds.Height
  $offsetX=if($count -eq 4){-0.661}else{-0.4713}
  $lines=@(Get-Content -LiteralPath $Path -Tail 200 -ErrorAction SilentlyContinue)
  $hits=@()
  foreach($line in $lines){
   try{$click=$line | ConvertFrom-Json}catch{continue}
   if($click.at -lt $Since -or $click.at -gt $Now){continue}
   for($slot=0;$slot -lt $count;$slot++){
    $centerX=$bounds.Width/2+$H*($offsetX+0.3413*$slot)+($H*0.302)/2
    if([Math]::Abs([double]$click.x-$centerX) -le $H*0.151 -and [double]$click.y -ge $H*0.14 -and [double]$click.y -le $H*0.50){$hits+=$slot}
   }
  }
  $unique=@($hits | Select-Object -Unique)
  if($unique.Count -eq 1){return [int]$unique[0]}
 }catch{}
 return $null
}

function Get-JinbaoCardSlotAt([int]$x,[int]$y,[int]$count=3){
  try{
    $bounds=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $H=[double]$bounds.Height
    $offsetX=if($count -eq 4){-0.661}else{-0.4713}
    for($slot=0;$slot -lt $count;$slot++){
      $left=$bounds.Width/2+$H*($offsetX+0.3413*$slot)
      $centerX=$left+($H*0.302)/2
      if([Math]::Abs([double]$x-$centerX) -le $H*0.151 -and [double]$y -ge $H*0.14 -and [double]$y -le $H*0.50){return $slot}
    }
  }catch{}
  return $null
}
function Invoke-JinbaoCardWatch {
 param(
  [Parameter(Mandatory=$true)][scriptblock]$Capture,
  [int]$CardCount=3,
  [int]$TimeoutMs=20000,
  [double]$Threshold=8.0,
  [string]$ClickLog='',
  [int]$SleepMs=50,
  [scriptblock]$Clock={ [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() },
  [scriptblock]$Sleep={ param($ms) Start-Sleep -Milliseconds $ms },
  [switch]$KeepFrames
)
 $count=[Math]::Max(2,[Math]::Min(4,$CardCount))
 $baseline=$null;$previous=$null;$picked=$null;$candidate=$null;$streak=0;$frames=0;$baselineFrames=$null;$lastFrames=$null;$baselineAt=0;$closedStreak=0;$hoverPicked=$null;$hoverLost=0;$clickedSlot=$null;$mouseDown=$false
 $peak=@(0.0)*$count
 $startedAt=& $Clock
 $reason='undecided'

 while(((& $Clock)-$startedAt) -lt $TimeoutMs){
  $frame=$null
  try{
   $frame=& $Capture
   if(-not $frame -or @($frame).Count -lt 2){ $reason='no-frame'; break }
   $frames++
  # 游戏点击不会写入 overlay-clicks；直接轮询鼠标左键，按卡片位置映射到 slot。
  if($ClickLog -and $null -eq $clickedSlot){
    try{
      $down=(([JinbaoCardWatch]::GetAsyncKeyState(0x01) -band 0x8000) -ne 0)
      if($down -and -not $mouseDown){
        $pos=[System.Windows.Forms.Cursor]::Position
        $slot=Get-JinbaoCardSlotAt $pos.X $pos.Y $count
        if($null -ne $slot){ $clickedSlot=$slot }
      }
      $mouseDown=$down
    }catch{}
    if($null -ne $clickedSlot){ $picked=$clickedSlot;$reason='mouse-click';break }
  }
   $signatures=@()
   for($i=0;$i -lt $count;$i++){ $signatures+=,[JinbaoCardWatch]::Signature($frame[$i]) }

   if(-not $baseline){
    # 基线必须取自静止的面板：连续两帧差异都很小才认，避免在动画中间取基线。
    if($previous){
     $settled=$true
     for($i=0;$i -lt $count;$i++){ if([JinbaoCardWatch]::Difference($signatures[$i],$previous[$i]) -gt 2.0){ $settled=$false } }
     if($settled){
    $baseline=$signatures
    if($KeepFrames -and -not $baselineFrames){ $baselineFrames=@(); foreach($bmp in $frame){ $baselineFrames+=,$bmp.Clone() } }
   }
    }
    $previous=$signatures
    continue
   }

   $diff=@(0.0)*$count
   for($i=0;$i -lt $count;$i++){
    $diff[$i]=[JinbaoCardWatch]::Difference($signatures[$i],$baseline[$i])
    if($diff[$i] -gt $peak[$i]){ $peak[$i]=$diff[$i] }
   }
   $max=0.0;$argmax=0
   for($i=0;$i -lt $count;$i++){ if($diff[$i] -gt $max){ $max=$diff[$i];$argmax=$i } }
   $quiet=0
   for($i=0;$i -lt $count;$i++){ if($i -ne $argmax -and $diff[$i] -lt ($max/3)){ $quiet++ } }
   # 第二名与绝对下限：真实面板里一次选择常让多张卡同时变化，旧的"其它卡必须小于最大值/3"
   # 太严，实测明明有明显赢家（76.1 比 28.4）也判不出。改为"领先次大值 1.6 倍且高于 12"。
   $second=0.0
   for($i=0;$i -lt $count;$i++){ if($i -ne $argmax -and $diff[$i] -gt $second){ $second=$diff[$i] } }
   # 区域改成整张卡后，选中卡与次高卡常只差十几点（实测比值 1.2），只看比值太严：
 # 「比值达标」或「绝对领先 8 点」任一满足即可。
 $uniqueHover=($max -ge $Threshold -and $max -ge 12.0 -and (($max - $second) -ge 8.0 -or $max -ge ($second*1.6)))

   if($uniqueHover){
    # 唯一一张在动：悬停或点击的动画。必须连续两帧都指向同一张才锁定 —— 单帧的
    # 高亮/入场动画不足以说明玩家选了哪张，实况里选中卡与第二名的峰值只差 1.6 倍。
    if($candidate -eq $argmax){ $streak++ } else { $candidate=$argmax;$streak=1 }
    $closedStreak=0
    if($streak -ge 2){
      # 悬停/高亮动画不等于玩家已点选；线上带 ClickLog 时先记候选，等面板关闭再落账。
      if($ClickLog){ $hoverPicked=$candidate;$hoverLost=0 }
      else{ $picked=$candidate }
    }
         }elseif($max -ge $Threshold -and $quiet -eq 0){
    # 三张一起大改：面板可能在关闭/淡出——也可能只是开局镜头、入场动画或整屏光照变化。
    # 必须连续两帧都如此、且基线已稳定一会儿，才认作真关闭（2026-11-19 第一次海克斯就死在单帧误判）。
    $closedStreak++
    if($closedStreak -ge 2 -and ((& $Clock)-$baselineAt) -gt 900){
      # ClickLog 路径只相信真实点击；悬停候选不能落账，否则会把“看过但没点”的卡记成已选。
      $reason='panel-closed';break
    }
   }else{
    $candidate=$null;$streak=0;$closedStreak=0
    if($hoverPicked -ne $null){ $hoverLost++;if($hoverLost -ge 4){ $hoverPicked=$null;$hoverLost=0 } }
   }
  }finally{
   if($frame){
    if($KeepFrames){ if($lastFrames){ foreach($b in $lastFrames){ if($b){$b.Dispose()} } }; $lastFrames=@(); foreach($bmp in $frame){ $lastFrames+=,$bmp.Clone() } }
    foreach($bmp in $frame){ if($bmp){ $bmp.Dispose() } }
   }
  }
  & $Sleep $SleepMs
 }

 if($picked -eq $null -and $ClickLog){
  $clickSince=[long][Math]::Max([double]($startedAt-1500),[double]$baselineAt)
  $clickSlot=Get-JinbaoClickSlot $ClickLog $clickSince ([long](& $Clock)) $count
  if($clickSlot -ne $null){ $picked=$clickSlot; $reason='click' }
 }
 if($picked -ne $null){ if($reason -ne 'click'){ $reason='sole-deviation' } } elseif($reason -eq 'undecided'){ $reason='timeout' }
 $best=0;for($i=1;$i -lt $count;$i++){ if($peak[$i] -gt $peak[$best]){ $best=$i } }
 return [pscustomobject]@{picked=$picked;reason=$reason;frames=$frames;peak=$peak;guess=$best;ms=((& $Clock)-$startedAt);baselineFrames=$baselineFrames;lastFrames=$lastFrames}
}

# ---------------------------------------------------------------- 合成帧自检
function New-JinbaoTestCard([int]$shade,[bool]$mark){
 $bmp=[Drawing.Bitmap]::new(64,24)
 $graphics=[Drawing.Graphics]::FromImage($bmp)
 try{
  $graphics.Clear([Drawing.Color]::FromArgb($shade,$shade,$shade))
  if($mark){ $graphics.FillRectangle([Drawing.Brushes]::White,4,4,56,16) }
 }finally{ $graphics.Dispose() }
 return $bmp
}

function Invoke-JinbaoCardWatchSelfTest {
 $results=[ordered]@{}
 $quiet={ param($ms) }

 # 只有中间那张出现动画 → 应判 slot 1
 $script:selfTestFrame=0
 $one=Invoke-JinbaoCardWatch -TimeoutMs 5000 -SleepMs 0 -Sleep $quiet -Capture {
  $script:selfTestFrame++
  $mark=($script:selfTestFrame -ge 3)
  ,@((New-JinbaoTestCard 90 $false),(New-JinbaoTestCard 90 $mark),(New-JinbaoTestCard 90 $false))
 }
 $results.soleDeviationPicked=$one.picked
 $results.soleDeviation=$($one.picked -eq 1)

 # 三张一起变化（面板关闭）→ 不应判定
 $script:selfTestGlobal=0
 $all=Invoke-JinbaoCardWatch -TimeoutMs 5000 -SleepMs 0 -Sleep $quiet -Capture {
  $script:selfTestGlobal++
  $value=if($script:selfTestGlobal -ge 3){200}else{90}
  ,@((New-JinbaoTestCard $value $false),(New-JinbaoTestCard $value $false),(New-JinbaoTestCard $value $false))
 }
 $results.globalChangeUndecided=($null -eq $all.picked)
 $results.globalChangeReason=$all.reason

 # 开局镜头让三张卡整体变一帧、随后正常悬停 → 仍然应该识别出来（2026-11-19 第一次海克斯的失败形态）
 $script:transientFrame=0
 $transient=Invoke-JinbaoCardWatch -TimeoutMs 5000 -SleepMs 0 -Sleep $quiet -Capture {
  $script:transientFrame++
  $shade=if($script:transientFrame -eq 3){200}else{90}
  $mark=($script:transientFrame -ge 5 -and $script:transientFrame -le 9)
  ,@((New-JinbaoTestCard $shade $false),(New-JinbaoTestCard $shade $mark),(New-JinbaoTestCard $shade $false))
 }
 $results.transientGlobalKeepsWatching=($transient.picked -eq 1)
 $results.transientGlobalReason=$transient.reason
 
 # 全程静止 → 不应判定
 $static=Invoke-JinbaoCardWatch -TimeoutMs 400 -SleepMs 0 -Sleep $quiet -Capture {
  ,@((New-JinbaoTestCard 90 $false),(New-JinbaoTestCard 90 $false),(New-JinbaoTestCard 90 $false))
 }
 $results.staticUndecided=($null -eq $static.picked)
 $results.staticReason=$static.reason
 # 城邦四选一：四张卡时槽位和判定仍必须工作
 $script:selfTestFour=0
 $four=Invoke-JinbaoCardWatch -CardCount 4 -TimeoutMs 5000 -SleepMs 0 -Sleep $quiet -Capture {
 $script:selfTestFour++
 $mark=($script:selfTestFour -ge 3 -and $script:selfTestFour -le 8)
 ,@((New-JinbaoTestCard 90 $false),(New-JinbaoTestCard 90 $false),(New-JinbaoTestCard 90 $mark),(New-JinbaoTestCard 90 $false))
 }
 $results.fourCardPicked=$four.picked
 $results.fourCard=($four.picked -eq 2)
 return [pscustomobject]$results
}

if($MyInvocation.InvocationName -ne '.'){
 if($args -contains '-SelfTest'){
  [Console]::Out.WriteLine((Invoke-JinbaoCardWatchSelfTest | ConvertTo-Json -Compress))
  exit 0
 }
 if($args -contains '-Watch'){
  # 独立进程运行：不能占用 capture-augments.ps1 的 worker，否则面板开着的十几秒里
  # 所有采集都会卡住。
  $timeoutMs=12000
  $threshold=8.0
  $cardCount=3
  for($i=0;$i -lt $args.Count;$i++){
   if($args[$i] -eq '-TimeoutMs' -and $i+1 -lt $args.Count){ [int]::TryParse([string]$args[$i+1],[ref]$timeoutMs) | Out-Null }
   if($args[$i] -eq '-Threshold' -and $i+1 -lt $args.Count){ [double]::TryParse([string]$args[$i+1],[ref]$threshold) | Out-Null }
if($args[$i] -eq '-CardCount' -and $i+1 -lt $args.Count){ [int]::TryParse([string]$args[$i+1],[ref]$cardCount) | Out-Null }
  }
  $payload=[ordered]@{picked=$null;reason='unavailable';frames=0;ms=0}
  try{
   [JinbaoCardWatch]::SetProcessDPIAware() | Out-Null
   $handle=[JinbaoCardWatch]::GetForegroundWindow()
   $gamePid=[uint32]0
   [JinbaoCardWatch]::GetWindowThreadProcessId($handle,[ref]$gamePid) | Out-Null
   $process=Get-Process -Id $gamePid -ErrorAction SilentlyContinue
   $isGame = $process -and $process.ProcessName -eq 'League of Legends'
   if(-not $isGame){
    # 玩家正在金宝悬浮窗里打字时，前台不是游戏——但面板还在，不能因此放弃这一轮。
    $title=[Text.StringBuilder]::new(256)
    [void][JinbaoCardWatch]::GetWindowText($handle,$title,256)
    if($title.ToString() -match '金宝'){
     $game=Get-Process -Name 'League of Legends' -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
     if($game){ $handle=$game.MainWindowHandle; $isGame=$true }
    }
   }
   if(-not $isGame){
    $payload.reason='game_not_foreground'
   }else{
    $rect=New-Object JinbaoCardWatch+Rect
    $origin=New-Object JinbaoCardWatch+Point
    if(-not [JinbaoCardWatch]::GetClientRect($handle,[ref]$rect) -or -not [JinbaoCardWatch]::ClientToScreen($handle,[ref]$origin)){
     $payload.reason='bounds_unavailable'
    }else{
     $width=$rect.Right-$rect.Left
     $height=$rect.Bottom-$rect.Top
     if($width -lt 640 -or $height -lt 480){
      $payload.reason='bounds_too_small'
     }else{
      $overlayRect=Get-JinbaoOverlayRect
      $result=Invoke-JinbaoCardWatch -TimeoutMs $timeoutMs -Threshold $threshold -SleepMs 50 -KeepFrames -CardCount $cardCount -Capture {
       Get-JinbaoCardFrame -width $width -height $height -originX $origin.X -originY $origin.Y -Hwnd $handle -OverlayRect $overlayRect -CardCount $cardCount
      }
      $payload=[ordered]@{picked=$result.picked;reason=$result.reason;frames=$result.frames;ms=$result.ms;peak=$result.peak;guess=$result.guess}
      # Undecided rounds are always kept because the tie-break needs the frames. Setting
      # JINBAO_CARD_WATCH_FRAMES=always keeps decided rounds too, which is how a real match
      # gets audited: every panel is reconstructable after the fact.
      $keepAlways = $env:JINBAO_CARD_WATCH_FRAMES -match '^(1|true|always)$'
      if($result.baselineFrames -and ($null -eq $result.picked -or $keepAlways)){
       try{
        $label = if($null -eq $result.picked){ 'undecided-' + [string]$result.reason } else { 'picked-' + [string]($result.picked+1) }
        $stateRoot = if($env:JINBAO_STATE_DIR){ $env:JINBAO_STATE_DIR } else { Join-Path $env:USERPROFILE '.jinbao-cloud-preview' }
        $dir=Join-Path $stateRoot ('card-watch-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()+'-'+$label)
        $saved=Save-JinbaoCardFrames -Result $result -Directory $dir
        if($saved -and $saved.Count -eq 2){ $payload.baselineImage=$saved[0];$payload.lastImage=$saved[1] }
        try{ Set-Content -Path (Join-Path $dir 'watch.json') -Value ($payload | ConvertTo-Json -Compress) -Encoding UTF8 }catch{}
       }catch{ $payload.saveError=$_.Exception.Message }
      }
     }
    }
   }
  }catch{
   $payload.reason='error'
   $payload.error=$_.Exception.Message
  }
  [Console]::Out.WriteLine(($payload | ConvertTo-Json -Compress))
 }
}
