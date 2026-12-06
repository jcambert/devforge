#Requires -Version 7.2
[CmdletBinding()]
param([switch]$Tls,[switch]$Vault,[switch]$HostMetrics,[switch]$Postgres,[switch]$JenkinsMetrics,[string]$Domain='devforge.test',[string[]]$ExcludeService=@())
$ErrorActionPreference='Stop'
if($Domain -notmatch '^[a-zA-Z0-9][a-zA-Z0-9.-]*[a-zA-Z0-9]$'){throw 'Domaine invalide'}
$root=Join-Path $PSScriptRoot '../monitoring'
$optional=@{tls=$Tls;vault=$Vault;host=$HostMetrics;postgres=$Postgres;jenkins=$JenkinsMetrics}
foreach($name in @('http','reachable','sonar','tcp','tls','vault','host','postgres','jenkins')){
 $items=@()
 if(-not $optional.ContainsKey($name) -or $optional[$name]){
  $items=@(Get-Content (Join-Path $root "examples/$name.json") -Raw | ConvertFrom-Json | Where-Object {$_.labels.service -notin $ExcludeService -and ($name -ne 'tls' -or $_.labels.service -ne 'secrets' -or $Vault)})
  if($name -eq 'tls'){foreach($item in $items){$item.targets=@($item.targets|ForEach-Object{$_.Replace('devforge.test',$Domain)})}}
 }
 $path=Join-Path $root "targets/$name.json";$tmp="$path.tmp"
 [IO.File]::WriteAllText($tmp,(ConvertTo-Json -InputObject @($items) -Depth 10),[Text.UTF8Encoding]::new($false));[IO.File]::Move($tmp,$path,$true)
}
Write-Host 'Cibles Prometheus mises à jour. Aucun secret écrit.'
