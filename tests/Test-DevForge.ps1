#Requires -Version 7.2
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$tokens=$null;$errors=$null
$null=[System.Management.Automation.Language.Parser]::ParseFile((Join-Path $root 'devforge.ps1'),[ref]$tokens,[ref]$errors)
if($errors.Count){throw ($errors|Out-String)}
$temp=Join-Path ([IO.Path]::GetTempPath()) ('devforge-test-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $temp|Out-Null
try {
 Copy-Item (Join-Path $root 'devforge.ps1'),(Join-Path $root '.env.example') $temp
 New-Item -ItemType Directory (Join-Path $temp 'openbao')|Out-Null
 Copy-Item (Join-Path $root 'openbao/secrets.json') (Join-Path $temp 'openbao/secrets.json')
 $cli=Join-Path $temp 'devforge.ps1';$envFile=Join-Path $temp '.env'
 [IO.File]::WriteAllText($envFile,"BITBUCKET_DB_PASSWORD=keep`nHTTP_PROXY=http://proxy:8080`n")
 & $cli init
 $first=Get-Content $envFile -Raw
 if($first -notmatch '(?m)^BITBUCKET_DB_PASSWORD=keep$' -or $first -notmatch '(?m)^ELASTIC_PASSWORD=[a-f0-9]{64}$' -or $first -notmatch '(?m)^DEVFORGE_HTTP_PROXY=http://proxy:8080$'){throw 'Migration ou génération incorrecte'}
 & $cli init
 if((Get-Content $envFile -Raw) -cne $first){throw 'init non idempotent'}
 $global:DevForgeTestCaptured=@();$global:DevForgeTestEntry=''
 function docker { $global:DevForgeTestCaptured=@($args);$global:DevForgeTestEntry=$env:PUBLIC_ENTRYPOINT;$global:LASTEXITCODE=0 }
 $old=$env:PUBLIC_ENTRYPOINT
 & $cli config -Modules docs
 if('compose.docs.yaml' -notin $global:DevForgeTestCaptured -or 'compose.core.yaml' -in $global:DevForgeTestCaptured){throw 'Isolation docs incorrecte'}
 & $cli config -Modules forgejo
 if('compose.forgejo.yaml' -notin $global:DevForgeTestCaptured -or 'compose.core.yaml' -in $global:DevForgeTestCaptured){throw 'Isolation Forgejo incorrecte'}
 & $cli config -Modules core -Tls
 if('compose.edge.yaml' -notin $global:DevForgeTestCaptured -or 'compose.core.yaml' -notin $global:DevForgeTestCaptured -or 'compose.tls-edge.yaml' -notin $global:DevForgeTestCaptured -or $global:DevForgeTestEntry -ne 'websecure'){throw 'Sélection TLS incorrecte'}
 if($env:PUBLIC_ENTRYPOINT -ne $old){throw 'Variable temporaire non restaurée'}
 Write-Host 'PASS : parseur, migration, secrets, idempotence, modules docs/core, TLS, restauration environnement.'
} finally {Remove-Variable DevForgeTestCaptured,DevForgeTestEntry -Scope Global -ErrorAction SilentlyContinue;Remove-Item -LiteralPath $temp -Recurse -Force}
