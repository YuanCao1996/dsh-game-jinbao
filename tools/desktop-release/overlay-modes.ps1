# Display and input policies; the Agent/session implementation remains in DSH.
foreach($name in @('NarrowPanel','NarrowCanvas','NarrowText','NarrowExpand','NarrowMenu','NarrowClose','BubbleLabel','PreviousSubtitle','OutgoingSubtitle')){$controls[$name]=$window.FindName($name)}
$script:narrowWidth=260.0;
$script:collapseStyle='ball'
$script:managedSpeech=$false
try{$voiceStatus=[IO.File]::ReadAllText((Join-Path $StateDir 'speech-status.json'))|ConvertFrom-Json;$script:managedSpeech=$voiceStatus.supported -and ([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()-$voiceStatus.at -lt 15000) -and $voiceStatus.state -ne 'stopped'}catch{}
$script:displayMode='large';$script:subtitleMode=$true;$script:speakEnabled=$false;$script:unread=0;$script:clickThrough=$true;$script:narrowLastClickAt=0.0;$script:autoWakeFromSilent=$false
$script:playbackMatch='';$script:seenPlayback=New-Object 'Collections.Generic.HashSet[string]'
$script:seenPlaybackOrder=New-Object 'Collections.Generic.Queue[string]'
$script:playbackQueue=New-Object 'Collections.Generic.List[object]';$script:activePlayback=$null
$script:subtitleLines=@();$script:subtitleIndex=0;$script:confirmationJob=$null;$script:speechJob=$null;$script:synth=$null
$displayFile=Join-Path $StateDir 'overlay-display.json'
. (Join-Path $PSScriptRoot 'overlay-playback.ps1')
$quickConfirm=New-Object Windows.Controls.Primitives.Popup;$quickConfirm.Placement='Bottom';$quickConfirm.PlacementTarget=$controls.NarrowPanel;$quickConfirm.AllowsTransparency=$true;$quickConfirm.StaysOpen=$true
$script:popupConfirmId=''
function Show-QuickConfirmation($confirmation){
 $quickConfirm.IsOpen=$false
 if(!$confirmation){$script:popupConfirmId='';return}
 if($script:displayMode -eq 'narrow' -and $script:collapsed){Wake-NarrowPlayback}
 $script:popupConfirmId=[string]$confirmation.id
 $script:popupConfirmKey=Get-ConfirmationChoiceKey $confirmation
 $border=New-Object Windows.Controls.Border;$border.Background='#F0172033';$border.CornerRadius='8';$border.Padding='8';$border.Width=360
 $stack=New-Object Windows.Controls.StackPanel;$title=New-Object Windows.Controls.TextBlock;$title.Text=[string]$confirmation.title+' · 10 秒后标记未确认';$title.TextWrapping='Wrap';$title.Foreground='#FBBF24';$title.Margin='4';$stack.Children.Add($title)|Out-Null
 $script:quickConfirmationTitle=$title;$choiceIndex=0
 foreach($option in $confirmation.options){
  $button=New-Object Windows.Controls.Button;$button.Content=[string]$option.label;$button.Margin='3';$button.Padding='6';$button.Background='#29364E';$button.Foreground='#E2E8F0';$button.Tag=@{id=$script:popupConfirmId;name=[string]$option.name}
  Set-ConfirmationChoiceStyle $button $option ($choiceIndex -eq 0);$choiceIndex++
  $button.Add_Click({param($s,$e) Start-Confirmation $s.Tag;$quickConfirm.IsOpen=$false});$stack.Children.Add($button)|Out-Null
 }
 $skip=New-Object Windows.Controls.Button;$skip.Content='都不是 / 暂不确认';$skip.Margin='3';$skip.Tag=@{id=$script:popupConfirmId;dismiss=$true};$skip.Add_Click({param($s,$e) Start-Confirmation $s.Tag;$quickConfirm.IsOpen=$false});$stack.Children.Add($skip)|Out-Null
 $border.Child=$stack;if($script:captureLeaseId){$border.Opacity=0};$quickConfirm.Child=$border;$quickConfirm.IsOpen=!$SelfTest
}
function Save-DisplayMode([string]$mode) {
 if($SelfTest){return}
 if(-not $mode){$mode=$script:displayMode}
 [IO.File]::WriteAllText($displayFile,(@{mode=$mode;subtitle=$script:subtitleMode;speech=$script:speakEnabled;width=$script:narrowWidth;widthVersion=1;clickThrough=$script:clickThrough}|ConvertTo-Json -Compress),[Text.UTF8Encoding]::new($false))
}

# 监听 overlay-display.json：网页设置页改动后即时生效。
$script:displayWatchAt=0.0
function Watch-DisplaySettings {
 if($SelfTest){return}
 try{
  $stamp=[IO.File]::GetLastWriteTimeUtc($displayFile).Ticks
  if($stamp -eq $script:displayWatchAt){return}
  $script:displayWatchAt=$stamp
  $saved=[IO.File]::ReadAllText($displayFile)|ConvertFrom-Json
  if($saved.collapseStyle){$script:collapseStyle=[string]$saved.collapseStyle}
  # 模式（大框/窄条/小球）不再由网页设置控制：用户点窄条展开、点收起按钮收起。
  # 之前这里会用文件里的 mode 强行套回去，导致"点开后又被收起"。

  if($null -ne $saved.subtitle -and ([bool]$saved.subtitle) -ne $script:subtitleMode){
   $script:subtitleMode=[bool]$saved.subtitle
   if($script:displayMode -eq 'narrow'){Set-NarrowMetrics;Update-OverlaySurface $true}
  }
  if($null -ne $saved.speech -and ([bool]$saved.speech) -ne $script:speakEnabled){$script:speakEnabled=[bool]$saved.speech}
if($null -ne $saved.clickThrough -and ([bool]$saved.clickThrough) -ne $script:clickThrough){$script:clickThrough=[bool]$saved.clickThrough;Update-OverlaySurface $true}
 }catch{}
}
function Set-DisplayMode([string]$mode){
  try{Log-OverlayState 'mode-enter' @{target=$mode}}catch{}
  if($mode -notin @('large','narrow','silent')){return}
  $quickConfirm.IsOpen=$false;$script:popupConfirmId=''
  $modeClock.Stop()
  if($script:displayMode -eq 'large' -and !$script:collapsed -and $window.Width -ge 220 -and $window.Height -ge 300){$script:expandedWidth=$window.Width;$script:expandedHeight=$window.Height}
  if($mode -eq 'large'){
    # 窄条/小球展开时按新宽度重新贴右边框：沿用窄条左坐标会伸出屏幕或留下空隙。
    $wasNarrow=($script:displayMode -eq 'narrow') -or $script:collapsed -or $script:narrowResume
    # 一次性切到大框：不要先走窄条布局再改尺寸，否则会看到 126→300→126→380 的闪动和残影。
    $script:collapsed=$false
    $targetWidth=[Math]::Max(220,[double]$script:expandedWidth)
    $targetHeight=[Math]::Max(300,[double]$script:expandedHeight)
    $script:expandedWidth=$targetWidth;$script:expandedHeight=$targetHeight
    $controls.NarrowPanel.Visibility='Collapsed';$controls.Expanded.Visibility='Visible'
    # 先切模式再改尺寸：Width 赋值会同步触发 SizeChanged→Update-AutoFontSize，
    # 此时若 displayMode 仍是 narrow，Set-NarrowMetrics 会把刚设的宽度改回 126。
    $script:displayMode='large'
    $window.ResizeMode='CanResize'
    # 先设 Width/Height，再设 Min：否则 Min 会先把 126/232 顶到 360/300，
    # 再跳到最终尺寸——这就是展开时多出来的一次尺寸切换。
    $window.Width=$targetWidth;$window.Height=$targetHeight
    $window.MinWidth=220;$window.MinHeight=300
    $controls.MainBorder.Padding='12';$controls.MainBorder.BorderThickness=1;Set-BackgroundOpacity
    $controls.ResizeGrip.Visibility='Visible';$controls.ResizeGrip.Cursor='SizeNWSE';$controls.ResizeGrip.Width=26;$controls.ResizeGrip.Height=26;$controls.ResizeGrip.Margin='0,0,-8,-8'
    $script:unread=0;$controls.BubbleLabel.Text=[char]0x25C9
    try{$window.UpdateLayout();$controls.Expanded.InvalidateVisual();$controls.MainBorder.InvalidateVisual()}catch{}
    try{Log-OverlayState 'mode-exit' @{target=$mode}}catch{}
    $window.Left=[Math]::Max($area.Left,[Math]::Min($window.Left,$area.Right-$window.Width))
    if($wasNarrow){$window.Left=[Math]::Max($area.Left,$area.Right-$window.Width)}
    Save-DisplayMode
    if(Get-Command Update-AgentActivity -ErrorAction SilentlyContinue){Update-AgentActivity}
    return
  }
  if($script:collapsed){Set-Collapsed $false -PreserveMode}
  $controls.NarrowPanel.Visibility='Collapsed';$controls.Expanded.Visibility='Visible'
  $window.MinWidth=300;$window.MinHeight=180
  $script:displayMode=$mode
  $controls.MainBorder.Padding='12';$controls.MainBorder.BorderThickness=1;Set-BackgroundOpacity
  if($mode -eq 'narrow'){
    $script:awaitingPlayback=$true
    Set-Interaction $false
    $window.ResizeMode='NoResize';$controls.Expanded.Visibility='Collapsed';$controls.NarrowPanel.Visibility='Visible';$controls.ResizeGrip.Visibility='Visible';$controls.ResizeGrip.Cursor='SizeWE';$controls.ResizeGrip.Width=14;$controls.ResizeGrip.Height=14;$controls.ResizeGrip.Margin=0
    Set-NarrowMetrics;$window.UpdateLayout();$script:playbackLastTick=Get-PlaybackNow
  try{
    $latest=@($script:snapshot.playback)|Select-Object -Last 1
    if($latest -and [string]$latest.text -and (Get-PlaybackNow)-[double]$latest.at -lt 30000 -and (!$latest.expiresAt -or (Get-PlaybackNow) -lt [double]$latest.expiresAt)){
      Set-HighlightedText $controls.NarrowText ([string]$latest.text)
      if($script:narrowPetVisible){Set-NarrowBarShown $true}
    }
  }catch{}
    if(!$script:activePlayback -and !$script:playbackQueue.Count){
      if(-not ([string]$controls.NarrowText.Text).Trim()){Set-HighlightedText $controls.NarrowText ''}
      $controls.NarrowText.FontSize=[Math]::Max(13,$controls.NarrowText.FontSize)
      $controls.NarrowText.Foreground='#9CAABA'
    }
    if(!$script:activePlayback -and !$script:playbackQueue.Count -and !$script:snapshot.ended){$latest=@($script:snapshot.playback)|Select-Object -Last 1;if($latest -and (Get-PlaybackNow)-[double]$latest.at -lt 30000 -and (!$latest.expiresAt -or (Get-PlaybackNow) -lt [double]$latest.expiresAt)){$script:playbackQueue.Add($latest)}}
    $modeClock.Start()
  }elseif($mode -eq 'silent'){Set-Collapsed $true -PreserveMode}
  try{Log-OverlayState 'mode-exit' @{target=$mode}}catch{}
  $window.Left=[Math]::Max($area.Left,[Math]::Min($window.Left,$area.Right-$window.Width))
  Save-DisplayMode
  if(Get-Command Update-AgentActivity -ErrorAction SilentlyContinue){Update-AgentActivity}
}
function Set-HighlightedText($view,[string]$value){
 if($view.Tag -eq $value){return};$view.Tag=$value
 $view.Inlines.Clear();$words=@($script:snapshot.keywords|Where-Object {$_ -and $_.Length -ge 2}|Sort-Object Length -Descending|Select-Object -First 64)
 if(!$words.Count){$view.Text=$value;return}
 $pattern=($words|ForEach-Object {[regex]::Escape($_)}) -join '|';$position=0;$count=0
 foreach($hit in [regex]::Matches($value,$pattern)){
  if($count++ -ge 16){break}
  if($hit.Index -gt $position){$view.Inlines.Add((New-Object Windows.Documents.Run($value.Substring($position,$hit.Index-$position))))}
  # 高亮颜色与左侧类别标签取自同一份配色：英雄=阵容色、装备=出装色、强化=符文色。
  $palette=Get-OverlayCategoryColor
  $runColor=if(@($script:snapshot.championKeywords) -contains $hit.Value){$palette['阵容']}
   elseif(@($script:snapshot.augmentKeywords) -contains $hit.Value){$palette['符文']}
   elseif(@($script:snapshot.itemKeywords) -contains $hit.Value){$palette['出装']}
   else{$palette['出装']}
  $run=New-Object Windows.Documents.Run($hit.Value);$run.Foreground=$runColor
  $view.Inlines.Add($run);$position=$hit.Index+$hit.Length
 }
 if($position -lt $value.Length){$view.Inlines.Add((New-Object Windows.Documents.Run($value.Substring($position))))}
}
function Start-Confirmation([hashtable]$payload){
 if($script:confirmationJob){return}
 $script:confirmationHandledId=[string]$payload.id
 try{
  $url=[Uri]([IO.File]::ReadAllText((Join-Path $StateDir 'settings-link.txt')).Trim())
  if($url.Scheme -ne 'http' -or $url.Host -ne '127.0.0.1' -or $url.Fragment -notmatch '^#[a-f0-9]{64}$'){throw 'invalid local link'}
  $script:confirmationJob=Start-Job -ArgumentList ($url.GetLeftPart([UriPartial]::Authority)+'/api/overlay/confirm'),$url.Fragment.Substring(1),($payload|ConvertTo-Json -Compress) -ScriptBlock {
   param($endpoint,$nonce,$body)
   try{Invoke-RestMethod -Uri $endpoint -Method Post -Headers @{'x-jinbao-setup'=$nonce} -ContentType 'application/json' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 10|Out-Null;@{ok=$true}}catch{@{ok=$false}}
  }
  $controls.ConfirmationChoices.IsEnabled=$false
 }catch{$controls.HintText.Text='确认未提交，请重新打开金宝后重试。'}
}
function Update-OverlayPlayback {
 Update-ConfirmationCountdown
 if($script:confirmationJob -and $script:confirmationJob.State -in @('Completed','Failed','Stopped')){
  $result=Receive-Job $script:confirmationJob -ErrorAction SilentlyContinue;Remove-Job $script:confirmationJob -Force;$script:confirmationJob=$null;$controls.ConfirmationChoices.IsEnabled=$true
  $controls.HintText.Text=if($result.ok){'已保存确认，正在更新建议'}else{'确认已过期或提交失败，请按当前选项重试'}
  if(!$result.ok){$script:popupConfirmId='';$controls.ConfirmationPanel.Visibility='Visible';$controls.ConfirmationTitle.Text='确认未提交，请手动选择'}
 }
 if($script:speechJob -and $script:speechJob.State -in @('Completed','Failed','Stopped')){
  $result=Receive-Job $script:speechJob -ErrorAction SilentlyContinue;Remove-Job $script:speechJob -Force;$script:speechJob=$null;$mic.Content='语音'
  if($result.text){$controls.QuestionBox.Text+=[string]$result.text}else{$controls.HintText.Text='未识别到语音，或系统未安装中文语音识别组件；可继续输入文字。'}
 }
 $key=[string]$script:snapshot.game+':'+[string]$script:snapshot.match
 if($key -ne $script:playbackMatch){
  $script:playbackMatch=$key;$script:seenPlayback.Clear();$script:seenPlaybackOrder.Clear();Reset-Playback;$script:playbackInitialized=$false;$script:unread=0
  if($script:synth){$script:synth.SpeakAsyncCancelAll()}
  if($script:speechJob){Stop-Job $script:speechJob;Remove-Job $script:speechJob -Force;$script:speechJob=$null;$mic.Content='语音'}
 }
 $now=[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
 Remove-InvalidPlayback @($script:snapshot.revokedPlayback) $now
 foreach($message in @($script:snapshot.playback)){
  if(!$message -or !$script:seenPlayback.Add([string]$message.id)){continue}
  $script:seenPlaybackOrder.Enqueue([string]$message.id)
  if($script:seenPlaybackOrder.Count -gt 128){$null=$script:seenPlayback.Remove($script:seenPlaybackOrder.Dequeue())}
  if(!$script:playbackInitialized -and $now-[double]$message.at -gt 30000){continue}
  if($script:displayMode -eq 'silent'){
   $script:unread=[Math]::Min(99,$script:unread+1)
   # 静默小球也要有文字：临时展开成窄条，播完自动收回，否则只剩语音。
   try{if(-not $script:autoWakeFromSilent){$script:autoWakeFromSilent=$true;Set-DisplayMode 'narrow'}}catch{}
  }
  if($script:displayMode -eq 'narrow'){
   Add-PlaybackMessage $message
  }
  if($script:speakEnabled -and !$script:managedSpeech){try{if(!$script:synth){Add-Type -AssemblyName System.Speech;$script:synth=New-Object Speech.Synthesis.SpeechSynthesizer;$voice=$script:synth.GetInstalledVoices()|Where-Object {$_.VoiceInfo.Culture.Name -like 'zh*'}|Select-Object -First 1;if(!$voice){throw 'Chinese voice unavailable'};$script:synth.SelectVoice($voice.VoiceInfo.Name)};$script:synth.SpeakAsyncCancelAll();$script:synth.SpeakAsync([string]$message.text)|Out-Null}catch{if($script:synth){try{$script:synth.Dispose()}catch{};$script:synth=$null};$script:speakEnabled=$false;$controls.HintText.Text='本机中文语音不可用，已保留文字播报'}}
 }
 $script:playbackInitialized=$true
 if($controls.BubbleBadge){$script:bubbleCount=[Math]::Min(99,[int]$script:unread);$controls.BubbleBadgeText.Text=if($script:snapshot.confirmation){'!'}else{[string]$script:bubbleCount};$controls.BubbleBadge.Visibility=if($script:snapshot.confirmation -or $script:bubbleCount -gt 0){'Visible'}else{'Collapsed'}}
 $controls.NarrowExpand.Content=if($script:snapshot.confirmation){'!'}else{'▣'}
 if(!$script:snapshot.confirmation){$quickConfirm.IsOpen=$false;$script:popupConfirmId=''}
 elseif($script:displayMode -eq 'narrow' -and !$script:confirmationJob -and $script:confirmationHandledId -ne [string]$script:snapshot.confirmation.id -and ($script:popupConfirmId -ne [string]$script:snapshot.confirmation.id -or $script:popupConfirmKey -ne (Get-ConfirmationChoiceKey $script:snapshot.confirmation))){Show-QuickConfirmation $script:snapshot.confirmation}
 if($script:displayMode -eq 'narrow' -and !$script:activePlayback -and !$script:playbackQueue.Count -and !$script:snapshot.confirmation){$modeClock.Start()}
}
$modeClock=New-Object Windows.Threading.DispatcherTimer;$modeClock.Interval=[TimeSpan]::FromMilliseconds(16);$modeClock.Add_Tick({Playback-Tick})
$modeMenu=New-Object Windows.Controls.MenuItem;$modeMenu.Header='显示与播报'
foreach($entry in @(@('large','大框'),@('narrow','窄条'),@('silent','静默小球'))){$item=New-Object Windows.Controls.MenuItem;$item.Header=$entry[1];$item.Tag=$entry[0];$item.Add_Click({param($s,$e) Set-DisplayMode ([string]$s.Tag)});$modeMenu.Items.Add($item)|Out-Null}
$subtitleItem=New-Object Windows.Controls.MenuItem;$subtitleItem.Header='字幕：两行向上推进';$subtitleItem.Add_Click({$script:subtitleMode=$true;Save-DisplayMode;Set-DisplayMode 'narrow'});$modeMenu.Items.Add($subtitleItem)|Out-Null
$scrollItem=New-Object Windows.Controls.MenuItem;$scrollItem.Header='窄条：横向滚动';$scrollItem.Add_Click({$script:subtitleMode=$false;Save-DisplayMode;Set-DisplayMode 'narrow'});$modeMenu.Items.Add($scrollItem)|Out-Null
$speechItem=New-Object Windows.Controls.MenuItem
if($script:managedSpeech){
 $speechItem.Header='角色与语音（App 同款音色）'
 $speechItem.Add_Click({try{$url=[IO.File]::ReadAllText((Join-Path $StateDir 'settings-link.txt')).Trim();if($url -notmatch '^http://127\.0\.0\.1:[0-9]+/#[a-f0-9]{64}$'){throw 'Invalid local URL'};Start-Process ($url.Replace('/#','/?page=voice#'))}catch{$controls.HintText.Text='请从设置网页打开“角色与语音”。'}})
}else{$speechItem.Header='语音播报（本机中文语音）';$speechItem.IsCheckable=$true;$speechItem.Add_Click({$script:speakEnabled=$speechItem.IsChecked;if(!$script:speakEnabled -and $script:synth){$script:synth.SpeakAsyncCancelAll()};Save-DisplayMode})}
$modeMenu.Items.Add($speechItem)|Out-Null
$settingsMenu.Items.Add($modeMenu)|Out-Null
$shortcutMenu=New-Object Windows.Controls.MenuItem;$shortcutMenu.Header='快捷键'
$shortcutLabels=@(@(702,'展开：Ctrl+Alt+↑'),@(703,'收起：Ctrl+Alt+↓'),@(704,'上一页：Ctrl+Alt+←'),@(705,'下一页：Ctrl+Alt+→'),@(701,'交互/穿透：Ctrl+Alt+J'))
foreach($entry in $shortcutLabels){$hint=New-Object Windows.Controls.MenuItem;$hint.Header=$entry[1];$hint.Tag=$entry[0];$hint.IsEnabled=$false;$shortcutMenu.Items.Add($hint)|Out-Null}
$settingsMenu.Items.Add($shortcutMenu)|Out-Null
$controls.NarrowExpand.Add_Click({
 # 只是临时展开成大框：记住收起后回到窄条，并把持久偏好留成窄条。
 $script:narrowResume=$true
 Set-DisplayMode 'large'
 Save-DisplayMode 'narrow'
})
$controls.NarrowClose.Add_Click({$window.Close()})
$controls.NarrowMenu.Add_Click({$settingsMenu.PlacementTarget=$controls.NarrowMenu;$settingsMenu.IsOpen=$true})
$script:displayWatchTimer=New-Object Windows.Threading.DispatcherTimer;$script:displayWatchTimer.Interval=[TimeSpan]::FromMilliseconds(1200);$script:displayWatchTimer.Add_Tick({Watch-DisplaySettings});$script:displayWatchTimer.Start()
$controls.NarrowPanel.Add_PreviewMouseLeftButtonDown({param($s,$e) Start-Drag $s $e})
# 窄条整条可点：点一下展开成大框（拖动仍然是移动窗口）。
$controls.NarrowPanel.Add_MouseLeftButtonUp({param($s,$e)
 if($script:moved){return}
 # 空闲只显示小头像（字幕条已收起）时，头像就是全部界面：单击直接展开。
 # 用户实测：点小头像没反应，会以为悬浮窗坏了/消失了。
 if(-not $script:narrowBarShown){
  $script:narrowResume=$true
  Set-DisplayMode 'large'
  Save-DisplayMode 'narrow'
  return
 }
 # 双击才展开：单击只记时间，打游戏时误触不会把窄条点开。
 $now=[DateTime]::UtcNow.Ticks/10000
 if(($now-$script:narrowLastClickAt) -ge 500){$script:narrowLastClickAt=$now;return}
 $script:narrowLastClickAt=0.0
 $script:narrowResume=$true
 Set-DisplayMode 'large'
 Save-DisplayMode 'narrow'
})
$mic=New-Object Windows.Controls.Button;$mic.Content='语音';$mic.ToolTip='点击开始，最长20秒，识别后可编辑再发送；再次点击取消'
[Windows.Controls.Grid]::SetColumn($controls.SendButton,2);$controls.ComposerActions.Children.Add($mic)|Out-Null
$mic.Add_Click({
 if($script:speechJob){Stop-Job $script:speechJob;Remove-Job $script:speechJob -Force;$script:speechJob=$null;$mic.Content='语音';return}
 $script:speechJob=Start-Job -ScriptBlock {try{Add-Type -AssemblyName System.Speech;$info=[Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers()|Where-Object {$_.Culture.Name -eq 'zh-CN'}|Select-Object -First 1;if(!$info){throw 'Chinese recognizer unavailable'};$recognizer=[Speech.Recognition.SpeechRecognitionEngine]::new($info);try{$recognizer.LoadGrammar((New-Object Speech.Recognition.DictationGrammar));$recognizer.SetInputToDefaultAudioDevice();$result=$recognizer.Recognize([TimeSpan]::FromSeconds(20));@{text=[string]$result.Text}}finally{$recognizer.Dispose()}}catch{@{text=''}}}
 $mic.Content='取消';$controls.HintText.Text='正在听，请说话；完成后可编辑再发送。'
})
if(!$SelfTest){try{$savedDisplay=[IO.File]::ReadAllText($displayFile)|ConvertFrom-Json;if($savedDisplay.collapseStyle){$script:collapseStyle=[string]$savedDisplay.collapseStyle};$script:subtitleMode=$savedDisplay.subtitle -ne $false;$script:speakEnabled=$savedDisplay.speech -eq $true;if($savedDisplay.width -ge 260 -and $savedDisplay.width -le 1200){$script:narrowWidth=if(!$savedDisplay.widthVersion -and $savedDisplay.width -eq 600){360.0}else{[double]$savedDisplay.width}};Set-DisplayMode ([string]$savedDisplay.mode)}catch{}}
