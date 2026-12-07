param([string]$SpecFile,[string]$ExitFile)
$ErrorActionPreference='Continue'
try{
  $spec = Get-Content -LiteralPath $SpecFile -Raw -Encoding UTF8 | ConvertFrom-Json
  $target = [string]$spec.target
  $arguments = @($spec.args | ForEach-Object {[string]$_})
  & $target @arguments
  $code = $LASTEXITCODE
}catch{
  $code = 1
  [Console]::Error.WriteLine($_.Exception.Message)
}
[IO.File]::WriteAllText($ExitFile,[string]$code,[Text.UTF8Encoding]::new($false))
exit 0