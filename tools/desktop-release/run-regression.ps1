param(
  [switch]$IncludeQuarantine,
  [int]$GroupTimeoutSeconds = 180,
  [int]$TestTimeoutMs = 30000
)
$ErrorActionPreference='Stop'
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$node = if($env:JINBAO_NODE){$env:JINBAO_NODE}else{Join-Path $env:USERPROFILE 'jinbao\runtime\node.exe'}
if(!(Test-Path $node)){ $node='node' }
$wrapper = Join-Path $repo 'tools/desktop-release/invoke-test-process.ps1'
$quarantine = @()
$testRoots = @(Get-ChildItem (Join-Path $repo 'tools') -Directory | ForEach-Object {
  $tests = Get-ChildItem (Join-Path $_.FullName 'tests') -Filter '*.test.mjs' -ErrorAction SilentlyContinue
  if($tests){ [pscustomobject]@{ Group=$_.Name; Files=@($tests.FullName) } }
})
function Invoke-TestProcess([string]$target,[string[]]$arguments,[int]$timeoutSeconds,[string]$name){
  $base = Join-Path $env:TEMP ('jinbao-reg-'+[guid]::NewGuid().ToString('N'))
  $spec = $base+'.json'; $exitFile = $base+'.exit'; $stdout=$base+'.out'; $stderr=$base+'.err'
  [IO.File]::WriteAllText($spec,(@{target=$target;args=$arguments}|ConvertTo-Json -Depth 4),[Text.UTF8Encoding]::new($false))
  $p=Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',$wrapper,'-SpecFile',$spec,'-ExitFile',$exitFile) -NoNewWindow -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
  $done=$p.WaitForExit($timeoutSeconds*1000)
  if(-not $done){ try{& taskkill.exe /PID $p.Id /T /F 2>$null|Out-Null}catch{}; $status='TIMEOUT' }
  else{
    $code=$null
    for($i=0;$i -lt 20 -and $null -eq $code;$i++){if(Test-Path $exitFile){try{$code=[int](Get-Content $exitFile -Raw)}catch{}};if($null -eq $code){Start-Sleep -Milliseconds 50}}
    $status=if($code -eq 0){'PASS'}else{'FAIL'}
  }
  $tail='';if(Test-Path $stdout){$tail=((Get-Content $stdout -Tail 6)-join ' | ')}
  if($status -ne 'PASS' -and (Test-Path $stderr)){$tail+=((Get-Content $stderr -Tail 4)-join ' | ')}
  Remove-Item $spec,$stdout,$stderr,$exitFile -Force -ErrorAction SilentlyContinue
  return [pscustomobject]@{Name=$name;Status=$status;Tail=$tail}
}
$results=@()
foreach($group in $testRoots){
  $args=@('--test','--test-force-exit','--test-concurrency','1','--test-timeout',[string]$TestTimeoutMs,'--test-reporter','dot')
  if(-not $IncludeQuarantine -and $quarantine.Count){$args += @('--test-skip-pattern',($quarantine -join '|'))}
  $args += $group.Files
  $r=Invoke-TestProcess $node $args $GroupTimeoutSeconds $group.Group
  $results += [pscustomobject]@{Group=$r.Name;Files=$group.Files.Count;Status=$r.Status;Tail=$r.Tail}
  Write-Output ("[{0}] {1} ({2} files)" -f $r.Status,$group.Group,$group.Files.Count)
}
foreach($st in @(
  @{Name='card-watch';Target='powershell.exe';Args=@('-NoProfile','-ExecutionPolicy','Bypass','-File',(Join-Path $repo 'tools/lol-companion/card-watch.ps1'),'-SelfTest')},
  @{Name='confirmation-countdown';Target='powershell.exe';Args=@('-NoProfile','-ExecutionPolicy','Bypass','-File',(Join-Path $repo 'tools/desktop-release/tests/confirmation-countdown.test.ps1'))}
)){
  $r=Invoke-TestProcess $st.Target $st.Args 120 ('self:'+$st.Name)
  $results += [pscustomobject]@{Group=$r.Name;Files=1;Status=$r.Status;Tail=$r.Tail}
  Write-Output ("[{0}] {1}" -f $r.Status,$r.Name)
}
$failed=@($results|Where-Object{$_.Status -ne 'PASS'})
Write-Output ''
Write-Output ("Regression: {0} groups, {1} failed/timeout" -f $results.Count,$failed.Count)
if($failed.Count){$failed|Format-Table -AutoSize|Out-String -Width 200;exit 1}
exit 0