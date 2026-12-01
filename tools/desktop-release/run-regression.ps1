param(
  [switch]$IncludeQuarantine,
  [int]$GroupTimeoutSeconds = 180,
  [int]$TestTimeoutMs = 30000
)
$ErrorActionPreference='Stop'
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$node = if($env:JINBAO_NODE){$env:JINBAO_NODE}else{Join-Path $env:USERPROFILE 'jinbao\runtime\node.exe'}
if(!(Test-Path $node)){ $node='node' }
$quarantine = @('praise bypasses the 45s quiet window')
$testRoots = @(Get-ChildItem (Join-Path $repo 'tools') -Directory | ForEach-Object {
  $tests = Get-ChildItem (Join-Path $_.FullName 'tests') -Filter '*.test.mjs' -ErrorAction SilentlyContinue
  if($tests){ [pscustomobject]@{ Group=$_.Name; Files=@($tests.FullName) } }
})
$results = @()
foreach($group in $testRoots){
  $list = @()
  $list += '--test'
  $list += '--test-force-exit'
  $list += '--test-concurrency=1'
  $list += '--test-timeout='+$TestTimeoutMs
  $list += '--test-reporter=dot'
  if(-not $IncludeQuarantine -and $quarantine.Count){ $list += '--test-skip-pattern='+($quarantine -join '|') }
  $list += $group.Files
  $stdout = Join-Path $env:TEMP ('jinbao-reg-'+$group.Group+'.out')
  $stderr = Join-Path $env:TEMP ('jinbao-reg-'+$group.Group+'.err')
  $p=Start-Process -FilePath $node -ArgumentList $list -NoNewWindow -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
  $done=$p.WaitForExit($GroupTimeoutSeconds*1000)
  if(-not $done){ Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue; $status='TIMEOUT' }
  else { $p.Refresh(); $status=if($p.ExitCode -eq 0){'PASS'}else{'FAIL'} }
  $tail=''
  if(Test-Path $stdout){ $tail=((Get-Content $stdout -Tail 8) -join ' | ') }
  if($status -ne 'PASS' -and (Test-Path $stderr)){ $tail += ((Get-Content $stderr -Tail 5) -join ' | ') }
  $results += [pscustomobject]@{Group=$group.Group;Files=$group.Files.Count;Status=$status;Tail=$tail}
  Write-Output ("[{0}] {1} ({2} files)" -f $status,$group.Group,$group.Files.Count)
}
# 关键自检
$selfTests=@(
  @{Name='card-watch';File=(Join-Path $repo 'tools/lol-companion/card-watch.ps1');Args=@('-SelfTest')},
  @{Name='confirmation-countdown';File=(Join-Path $repo 'tools/desktop-release/tests/confirmation-countdown.test.ps1');Args=@()}
)
foreach($t in $selfTests){
  $p=Start-Process -FilePath 'powershell.exe' -ArgumentList (@('-NoProfile','-ExecutionPolicy','Bypass','-File',$t.File)+$t.Args) -NoNewWindow -PassThru -RedirectStandardOutput (Join-Path $env:TEMP ('jinbao-self-'+$t.Name+'.out')) -RedirectStandardError (Join-Path $env:TEMP ('jinbao-self-'+$t.Name+'.err'))
  $done=$p.WaitForExit(120000)
  if(-not $done){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue;$status='TIMEOUT'}else{$p.Refresh();$code=$p.ExitCode;$status=if($code -eq 0){'PASS'}else{'FAIL'}}
  $results += [pscustomobject]@{Group='self:'+$t.Name;Files=1;Status=$status;Tail=''}
  Write-Output ("[{0}] self:{1}" -f $status,$t.Name)
}
$failed=@($results|Where-Object{$_.Status -ne 'PASS'})
Write-Output ''
Write-Output ("Regression: {0} groups, {1} failed/timeout" -f $results.Count,$failed.Count)
if($failed.Count){$failed|Format-Table -AutoSize|Out-String -Width 180; exit 1}
exit 0