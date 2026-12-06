#Requires -Version 7.2
[CmdletBinding(SupportsShouldProcess)]
param([string]$Path=(Join-Path (Split-Path -Parent $PSScriptRoot) '.env'))
$ErrorActionPreference='Stop'
$item=Get-Item -LiteralPath $Path -Force
if($item.PSIsContainer -or $item.LinkType){throw 'Fichier ordinaire requis'}
if($PSCmdlet.ShouldProcess($item.FullName,'Restreindre les droits au propriétaire courant')){
 if($IsWindows){
  $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
  $acl=[Security.AccessControl.FileSecurity]::new()
  $acl.SetOwner($sid)
  $acl.SetAccessRuleProtection($true,$false)
  $rule=[Security.AccessControl.FileSystemAccessRule]::new($sid,[Security.AccessControl.FileSystemRights]::FullControl,[Security.AccessControl.AccessControlType]::Allow)
  $acl.AddAccessRule($rule)
  Set-Acl -LiteralPath $item.FullName -AclObject $acl
 } else {
  & chmod 600 -- $item.FullName
  if($LASTEXITCODE -ne 0){throw 'chmod a échoué'}
 }
 Write-Host "Droits du fichier restreints ; vérifier les règles de sauvegarde et d'administration de votre entreprise."
}
