param([switch]$NoOpen)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$py=Join-Path $env:USERPROFILE '.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
if(!(Test-Path $py)){$py='python'}
& $py (Join-Path $repo 'tools\desktop-release\test-report.py')
if($LASTEXITCODE -ne 0){throw "report generator failed: $LASTEXITCODE"}
$url='http://127.0.0.1:8090/'
$up=$false
try{$r=Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2; $up=($r.StatusCode -eq 200)}catch{}
if(-not $up){
  $report='D:\JinbaoData\test-report'
  Start-Process -FilePath $py -ArgumentList @('-m','http.server','8090','--bind','127.0.0.1','--directory',$report) -WindowStyle Hidden
  Start-Sleep -Seconds 2
}
Set-Content -Path 'D:\JinbaoData\test-report\打开测试报告.cmd' -Value ('@start "" "{0}"' -f $url) -Encoding ASCII
if(-not $NoOpen){Start-Process $url}
Write-Output $url