#Requires -Version 7.2
[CmdletBinding()]
param(
 [Parameter(Mandatory,Position=0)][ValidateSet('migrate','verify','clean','up')][string]$Action,
 [string]$Url='https://secrets.devforge.test', [switch]$LocalHttp,
 [switch]$Tls,[switch]$Corporate,[switch]$Agent
)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$map=Get-Content (Join-Path $root 'openbao/secrets.json') -Raw | ConvertFrom-Json -AsHashtable
$u=[Uri]$Url
if(-not $u.IsAbsoluteUri -or $u.UserInfo -or $u.Query -or $u.Fragment -or $u.AbsolutePath -ne '/') {throw 'URL OpenBao invalide'}
if($u.Scheme -ne 'https' -and -not ($LocalHttp -and $u.Scheme -eq 'http' -and $u.IsLoopback)){throw 'HTTPS requis, sauf laboratoire loopback explicite'}
$secret=Read-Host 'Token OpenBao (masqué)' -AsSecureString
$token=[System.Net.NetworkCredential]::new('', $secret).Password
$headers=@{'X-Vault-Token'=$token}
function Request([string]$Path,$Body=$null,[switch]$Missing){
 $p=@{Uri=($Url.TrimEnd('/')+'/v1/'+$Path);Headers=$headers;TimeoutSec=15;NoProxy=$true;MaximumRedirection=0;ErrorAction='Stop'}
 if($null -ne $Body){$p.Method='Post';$p.ContentType='application/json';$p.Body=ConvertTo-Json -InputObject $Body -Depth 10 -Compress}
 try {Invoke-RestMethod @p} catch {
  $code=if($_.Exception.Response){[int]$_.Exception.Response.StatusCode}else{0}
  if($Missing -and $code -eq 404){return $null}
  throw "OpenBao : échec HTTP $code ($Path)"
 }
}
function Read-Secret([string]$Name){$r=Request "devforge/data/infrastructure/$Name" -Missing;if($null -ne $r){return [string]$r.data.data.value};return $null}
function Read-Values {
 $v=@{}
 foreach($line in Get-Content -LiteralPath (Join-Path $root '.env')){
  if($line -cmatch '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$' -and $map.Values -ccontains $Matches[1]){
   $k=$Matches[1];$s=$Matches[2];if($v.ContainsKey($k)){throw "Variable dupliquée : $k"}
   if($s -notin @('','CHANGE_ME') -and $s -cnotmatch '^[A-Za-z0-9._~+/=-]+$'){throw "Format non pris en charge : $k"}
   $v[$k]=$s
  }
 }
 return $v
}
function Verify($v){
 foreach($name in $map.Keys){$k=$map[$name];$s=$v[$k];if($k -eq 'JENKINS_AGENT_SECRET' -and -not $s){continue};if($s -in @($null,'','CHANGE_ME') -or (Read-Secret $name) -cne $s){throw "Vérification échouée : $k"}}
}
$old=@{}
try {
 if($Action -eq 'up'){
  foreach($name in $map.Keys){$k=$map[$name];if($k -eq 'JENKINS_AGENT_SECRET' -and -not $Agent){continue};$s=Read-Secret $name;if($s -in @($null,'','CHANGE_ME')){throw "Secret absent : $k"};$old[$k]=[Environment]::GetEnvironmentVariable($k,'Process');[Environment]::SetEnvironmentVariable($k,$s,'Process')}
  foreach($k in @('BAO_TOKEN','VAULT_TOKEN')){$old[$k]=[Environment]::GetEnvironmentVariable($k,'Process');[Environment]::SetEnvironmentVariable($k,$null,'Process')}
  & (Join-Path $root 'devforge.ps1') up -Modules all -Tls:$Tls -Corporate:$Corporate -Agent:$Agent
  return
 }
 $v=Read-Values
 if($Action -eq 'migrate'){
  $pending=@{}
  foreach($name in $map.Keys){$k=$map[$name];$s=$v[$k];if($k -eq 'JENKINS_AGENT_SECRET' -and -not $s){continue};if($s -in @($null,'','CHANGE_ME')){throw "Secret absent : $k"};$existing=Read-Secret $name;if($null -ne $existing -and $existing -cne $s){throw "Conflit (aucun écrasement) : $k"};if($null -eq $existing){$pending[$name]=$s}}
  foreach($name in $pending.Keys){$null=Request "devforge/data/infrastructure/$name" @{options=@{cas=0};data=@{value=$pending[$name]}}}
  Verify $v;Write-Host "$($pending.Count) entrées créées et vérifiées."
 } elseif($Action -eq 'verify'){Verify $v;Write-Host 'Valeurs concordantes.'}
 else {
  if((Read-Host 'Tapez EFFACER après sauvegarde chiffrée et vérification') -cne 'EFFACER'){throw 'Annulé'}
  Verify $v
  $file=Join-Path $root '.env';$text=[IO.File]::ReadAllText($file)
  foreach($k in $v.Keys){$text=[regex]::Replace($text,('(?m)^'+[regex]::Escape($k)+'=.*$'),($k+'='))}
  # overwrite existing file to preserve ACL; no backup containing plaintext created
  [IO.File]::WriteAllText($file,$text,[Text.UTF8Encoding]::new($false));Write-Host 'Valeurs retirées du .env (clés conservées).'
 }
} finally {
 foreach($k in $old.Keys){[Environment]::SetEnvironmentVariable($k,$old[$k],'Process')}
 $headers.Clear();$token=$null;$secret.Dispose()
}
