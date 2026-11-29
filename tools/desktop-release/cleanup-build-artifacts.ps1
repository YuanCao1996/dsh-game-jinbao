param(
  [string]$Root = 'C:\Users\Administrator',
  [string]$Repo = 'D:\work\DSH\publish\jinbao-desktop-public',
  [int]$Keep = 2,
  [switch]$Preview
)
$ErrorActionPreference='Stop'
if($Keep -lt 1){ throw 'Keep must be at least 1' }
if(-not (Test-Path -LiteralPath $Root -PathType Container)){ throw "Root not found: $Root" }
$pattern='^jinbao-(build|out|dist)-(\d{4}[a-z]?)$'
$entries=@(Get-ChildItem -LiteralPath $Root -Directory -Force -ErrorAction Stop |
  ForEach-Object {
    if($_.Name -match $pattern){
      [pscustomobject]@{ Dir=$_; Version=$Matches[2]; Numeric=[int]$Matches[2].Substring(0,4) }
    }
  })
if(!$entries.Count){ Write-Output 'No build artifacts found'; return }

$versions=@($entries | Group-Object Version | Sort-Object @{Expression={[int]$_.Name.Substring(0,4)}}, @{Expression={$_.Name}})
$keepVersions=@($versions | Select-Object -Last $Keep | ForEach-Object { $_.Name })
$remove=@($entries | Where-Object { $keepVersions -notcontains $_.Version } | Sort-Object Numeric, Version)
$procs=@(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue)
$removedBytes=[long]0
$removedDirs=0
foreach($entry in $remove){
  $path=$entry.Dir.FullName
  $full=[IO.Path]::GetFullPath($path)
  if(!$full.StartsWith([IO.Path]::GetFullPath($Root),[StringComparison]::OrdinalIgnoreCase)){ throw "Unsafe path: $full" }
  $inUse=$procs | Where-Object { $_.CommandLine -and $_.CommandLine.IndexOf($full,[StringComparison]::OrdinalIgnoreCase) -ge 0 } | Select-Object -First 1
  if($inUse){ Write-Output ("Skip (in use): {0}" -f $full); continue }
  $size=[long]0
  Get-ChildItem -LiteralPath $full -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object { $size+=$_.Length }
  if($Preview){ Write-Output ("Would remove: {0} ({1:N1} MB)" -f $full,($size/1MB)); continue }
  Remove-Item -LiteralPath $full -Recurse -Force -ErrorAction Stop
  $removedDirs++;$removedBytes+=$size
  Write-Output ("Removed: {0} ({1:N1} MB)" -f $full,($size/1MB))
}
if(-not $Preview -and (Test-Path -LiteralPath (Join-Path $Repo '.git'))){
  & git -C $Repo worktree prune 2>$null | Out-Null
}
Write-Output ("Kept versions: {0}" -f ($keepVersions -join ', '))
Write-Output ("Removed: {0} dirs, {1:N2} GB" -f $removedDirs,($removedBytes/1GB))