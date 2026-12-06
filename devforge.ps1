#Requires -Version 7.2
[CmdletBinding()]
param(
 [Parameter(Position=0)][ValidateSet('init','hosts','config','preflight','up','ps','logs','stop','down','smoke','lock-npm','lock-images','doctor','help')][string]$Action='help',
 [string]$Modules='all', [switch]$Tls, [switch]$Corporate, [switch]$Agent, [switch]$HostMetrics, [switch]$MonitoringUI,
 [string]$Service='', [ValidateRange(1,120)][int]$Attempts=30
)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$false
$root=$PSScriptRoot
Push-Location -LiteralPath $root
$previous=@{}
$secretKeys=@((Get-Content (Join-Path $root 'openbao/secrets.json') -Raw | ConvertFrom-Json -AsHashtable).Values)
function Read-EnvFile([string]$Path) {
 $result=[ordered]@{}
 if(Test-Path -LiteralPath $Path){
  foreach($line in Get-Content -LiteralPath $Path){
   if($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$'){ $result[$Matches[1]]=$Matches[2].Trim() }
  }
 }
 return ,$result
}
function Value([string]$Key,[string]$Default='') {
 if($secretKeys -contains $Key){$override=[Environment]::GetEnvironmentVariable($Key,'Process'); if($null -ne $override){return $override}}
 if($values.Contains($Key)){return [string]$values[$Key]}; return $Default
}
function Set-ProcessEnv([string]$Key,[string]$Value){
 if(-not $previous.ContainsKey($Key)){ $previous[$Key]=[Environment]::GetEnvironmentVariable($Key,'Process') }
 [Environment]::SetEnvironmentVariable($Key,$Value,'Process')
}
function Invoke-Docker([string[]]$Arguments,[switch]$Capture){
 if($Capture){ $output=& docker @Arguments; if($LASTEXITCODE -ne 0){throw "Docker a échoué (code $LASTEXITCODE)."}; return ($output -join "`n") }
 & docker @Arguments
 if($LASTEXITCODE -ne 0){throw "Docker a échoué (code $LASTEXITCODE)."}
}
function Compose([string[]]$Arguments,[switch]$Capture){ Invoke-Docker ($base+$Arguments) -Capture:$Capture }
function Initialize-DevForge {
 $defaults=Read-EnvFile '.env.example'; $existing=Read-EnvFile '.env'; $lines=@()
 foreach($key in @('HTTP_PROXY','HTTPS_PROXY','NO_PROXY')){if($existing.Contains($key) -and -not $existing.Contains("DEVFORGE_$key")){$defaults["DEVFORGE_$key"]=$existing[$key]}}
 foreach($key in $defaults.Keys){
  if(-not $existing.Contains($key)){
   $v=$defaults[$key]; if($v -eq 'CHANGE_ME'){$bytes=[byte[]]::new(32); [Security.Cryptography.RandomNumberGenerator]::Fill($bytes); $v=[Convert]::ToHexString($bytes).ToLowerInvariant()}
   $lines+="$key=$v"
  }
 }
 if($lines.Count){[IO.File]::AppendAllText((Join-Path $root '.env'),"`n# DevForge v0.4.0`n"+($lines -join "`n")+"`n",[Text.UTF8Encoding]::new($false)); if(-not $IsWindows){& chmod 600 .env; if($LASTEXITCODE -ne 0){throw 'chmod a échoué'}}}
 Write-Host ".env : $($lines.Count) variables ajoutées, valeurs existantes conservées."
}
function Check-Ports {
 $dockerHost=$env:DOCKER_HOST
 if(-not $dockerHost){$dockerHost=(Invoke-Docker @('context','inspect','--format','{{.Endpoints.docker.Host}}') -Capture).Trim()}
 if($dockerHost -notmatch '^(npipe|unix)://'){Write-Warning 'Contexte Docker distant/inconnu : contrôle TCP local ignoré.';return}
 $targets=@()
 if($selected[0] -eq 'docs'){$targets+=@{Service='docs';Port=3000}}else{
  foreach($entry in @(@('HTTP_PORT','80'),@('HTTPS_PORT','443'),@('TRAEFIK_ADMIN_PORT','8080'))){$targets+=@{Service='traefik';Port=[int](Value $entry[0] $entry[1])}}
 }
 if('core' -in $selected){$targets+=@{Service='bitbucket';Port=7999}}
 if('python-dev' -in $selected){$targets+=@{Service='python-dev';Port=8090}}
 $portList=@($targets|ForEach-Object{$_.Port});if(@($portList|Sort-Object -Unique).Count -ne $portList.Count -or @($portList|Where-Object{$_ -lt 1 -or $_ -gt 65535}).Count){throw 'Ports locaux invalides ou dupliqués'}
 foreach($target in $targets){
  $client=[Net.Sockets.TcpClient]::new();$listening=$false
  try{$task=$client.ConnectAsync('127.0.0.1',[int]$target.Port);$listening=$task.Wait(300) -and $client.Connected}catch{}finally{$client.Dispose()}
  if(-not $listening){continue}
  $ids=(Compose @('ps','--status','running','-q',$target.Service) -Capture) -split '\s+' | Where-Object{$_}
  $owned=$false
  foreach($id in $ids){$mapping=Invoke-Docker @('port',$id) -Capture;if($mapping -match (':'+$target.Port+'(?=\s|$)')){$owned=$true;break}}
  if(-not $owned){throw "Port local $($target.Port) occupé (service attendu : $($target.Service))"}
 }
 Write-Host 'Contrôle TCP local : pas de conflit détecté (réservations système non garanties).'
}

function Preflight {
 if($selected[0] -ne 'docs' -and -not (Test-Path .env)){throw 'Exécuter ./devforge.ps1 init'}
 if($Tls){foreach($f in @('certs/tls/server.crt','certs/tls/server.key','traefik/dynamic/tls.yaml')){if(-not (Test-Path -LiteralPath $f -PathType Leaf)){throw "TLS : fichier absent $f"}};  $serverCert=[Security.Cryptography.X509Certificates.X509Certificate2]::CreateFromPemFile((Join-Path $root 'certs/tls/server.crt'),(Join-Path $root 'certs/tls/server.key')); try { if(-not $serverCert.HasPrivateKey -or $serverCert.NotAfter -le (Get-Date) -or $serverCert.NotBefore -gt (Get-Date)){throw 'Certificat serveur invalide ou expiré'}; if($serverCert.PSObject.Methods.Name -contains 'MatchesHostname'){foreach($n in $names){if(-not $serverCert.MatchesHostname("$n.$domain",$true,$false)){throw "SAN non couvert : $n.$domain"}}}else{Write-Warning 'Vérifier les SAN manuellement (API non disponible).'} } finally {$serverCert.Dispose()}}
 $cas=@(Get-ChildItem certs/ca -Filter '*.crt' -File)
 if($Corporate -and -not $cas.Count){throw 'Ajouter les CA approuvées dans certs/ca.'}
 foreach($ca in $cas){$pem=Get-Content -LiteralPath $ca.FullName -Raw; if(([regex]::Matches($pem,'-----BEGIN CERTIFICATE-----')).Count -ne 1 -or $pem -notmatch '-----END CERTIFICATE-----' -or $pem -match 'PRIVATE KEY'){throw "CA PEM invalide : $($ca.Name)"}; $cert=[Security.Cryptography.X509Certificates.X509Certificate2]::CreateFromPem($pem); $cert.Dispose()}
 if($MonitoringUI -and -not (Test-Path -LiteralPath 'certs/monitoring.htpasswd' -PathType Leaf)){throw 'Créer certs/monitoring.htpasswd (voir guide portail)'}
 if($Agent -and -not (Value 'JENKINS_AGENT_SECRET')){throw 'Renseigner JENKINS_AGENT_SECRET'}
 $groups=@{'python-dev'=@('PYTHON_DEV_PASSWORD');forgejo=@('FORGEJO_DB_PASSWORD');arcane=@('ARCANE_ENCRYPTION_KEY');core=@('PULP_SECRET_KEY','BITBUCKET_DB_PASSWORD');quality=@('SONAR_DB_PASSWORD');identity=@('KEYCLOAK_ADMIN_PASSWORD','KEYCLOAK_DB_PASSWORD');monitoring=@('GRAFANA_ADMIN_PASSWORD');elk=@('ELASTIC_PASSWORD','KIBANA_SYSTEM_PASSWORD','LOGSTASH_PASSWORD','KIBANA_ENCRYPTION_KEY','KIBANA_SAVED_OBJECTS_KEY','KIBANA_REPORTING_KEY')}
 foreach($m in $selected){foreach($k in $groups[$m]){if((Value $k) -in @('','CHANGE_ME')){throw "Secret absent : $k"}}}
 if((Invoke-Docker @('info','--format','{{.OSType}}') -Capture).Trim() -ne 'linux'){throw 'Docker doit utiliser des conteneurs Linux'}
 Invoke-Docker @('compose','version')
 if('quality' -in $selected -or 'elk' -in $selected){Write-Warning "Contrôler vm.max_map_count >= 524288 sur l'hôte Linux."}
 Compose @('config','-q')
 if($Action -in @('preflight','up')){Check-Ports}
}
try {
 if($Action -eq 'help'){Get-Command $PSCommandPath -Syntax; return}
 if($Action -eq 'init'){Initialize-DevForge; return}
 $values=Read-EnvFile '.env'; $domain=Value 'DOMAIN' 'devforge.test'
 $names=@('bitbucket','jenkins','pulp','sonarqube','keycloak','grafana','kibana','docs','portal','secrets','arcane');if($MonitoringUI){$names+=@('prometheus','alloy','cadvisor')}
 if($Action -eq 'hosts'){$names+=@('forgejo');Write-Output ('127.0.0.1 '+(($names|ForEach-Object{"$_.$domain"}) -join ' '));return}
 $valid=@('edge','core','ci','quality','security','identity','monitoring','elk','docs-integrated','arcane'); $optional=@('forgejo','python-dev')
 $selected=@($Modules.Split(',')|ForEach-Object{$_.Trim()}|Select-Object -Unique)
 foreach($m in $selected){if($m -notin ($valid+$optional+@('all','docs'))){throw "Module inconnu : $m"}}
 if('docs' -in $selected -and $selected.Count -ne 1){throw 'docs autonome doit être seul'}
 if('all' -in $selected){$selected=@($valid)}
 if('forgejo' -in $selected){$names+=@('forgejo')}
 if('docs' -notin $selected -and 'edge' -notin $selected){$selected=@('edge')+$selected}
 if($Agent -and ('ci' -notin $selected -or 'security' -notin $selected)){throw 'Agent : sélectionner ci et security'}
 if($HostMetrics -and 'monitoring' -notin $selected){throw 'HostMetrics : sélectionner monitoring'}
 if($MonitoringUI -and (-not $Tls -or 'monitoring' -notin $selected)){throw 'MonitoringUI : nécessite monitoring et TLS'}
 if($Tls -and 'docs' -in $selected){throw 'docs autonome écoute sur localhost:3000 en HTTP'}
 $scheme='http';$port=Value 'HTTP_PORT' '80';$entry='web';$secure='false'
 if($Tls){$scheme='https';$port=Value 'HTTPS_PORT' '443';$entry='websecure';$secure='true'}
 if('docs' -notin $selected -and (($Tls -and $port -ne '443') -or (-not $Tls -and $port -ne '80'))){throw 'Ports publics standard requis'}
 foreach($pair in (@{PUBLIC_SCHEME=$scheme;PUBLIC_PORT=$port;PUBLIC_ENTRYPOINT=$entry;PUBLIC_SECURE=$secure}.GetEnumerator())){Set-ProcessEnv $pair.Key $pair.Value}
 $noProxy=(@((Value 'DEVFORGE_NO_PROXY'),".$domain",'localhost','127.0.0.1',($names -join ','),'traefik,trivy,elasticsearch,logstash,loki,prometheus,alloy,cadvisor,bitbucket-db,sonar-db,keycloak-db') -join ',').Trim(',')
 Set-ProcessEnv 'DEVFORGE_NO_PROXY' $noProxy
 $base=@('compose');if(Test-Path .env){$base+=@('--env-file','.env')}
 foreach($m in $selected){$base+=@('-f',"compose.$m.yaml")}
 if($Tls){$base+=@('-f','compose.tls-edge.yaml')};if($MonitoringUI){$base+=@('-f','compose.monitoring-ui.yaml')};if($Agent){$base+=@('--profile','agent')};if($HostMetrics){$base+=@('--profile','host-metrics')};if('docs-integrated' -in $selected){$base+=@('--profile','docs')}
 $proxyArgs=@();foreach($k in @('HTTP_PROXY','HTTPS_PROXY','NO_PROXY')){$v=Value "DEVFORGE_$k";if($k -eq 'NO_PROXY'){$v=$noProxy};if($v){$proxyArgs+=@('--build-arg',"$k=$v",'--build-arg',"$($k.ToLowerInvariant())=$v")}}
 if($Action -in @('up','preflight','smoke','lock-images')){Preflight}
 if($Action -eq 'lock-npm' -and $Corporate -and (@(Get-ChildItem certs/ca -Filter '*.crt' -File).Count -eq 0)){throw 'Ajouter les CA approuvées dans certs/ca.'}
 switch($Action){
 'config' {Compose @('config','-q')}
 'preflight' {Write-Host 'Prévalidation locale terminée ; recette runtime non acquise.'}
 'up' {if('edge' -in $selected){Compose @('up','-d','--wait','--wait-timeout','90','--no-deps','traefik')};Compose (@('build')+$proxyArgs);Compose @('up','-d','--no-build')}
 'ps' {Compose @('ps','-a')}
 'doctor' {Compose @('ps','-a');$ids=(Compose @('ps','-a','-q') -Capture) -split '\s+'|Where-Object{$_};foreach($id in $ids){Invoke-Docker @('inspect','--format','{{.Name}} state={{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}} {{if .State.Health}}health={{.State.Health.Status}}{{end}}',$id)};Write-Host 'elastic-init et agent sans secret peuvent sortir à 0. Examiner les logs des autres services arrêtés.'}
 'logs' {$a=@('logs','--tail=100');if($Service){$a+=$Service};Compose $a}
 'stop' {$a=@('stop');if($Service){$a+=$Service};Compose $a}
 'down' {Compose @('down')}
 'lock-npm' {Invoke-Docker (@('build','-f','documentation/Dockerfile','--target','lock-export','--output','type=local,dest=documentation','--build-arg',"NODE_VERSION=$(Value 'NODE_VERSION' '22-bookworm')",'--build-arg',"NGINX_VERSION=$(Value 'NGINX_VERSION' '1.28-alpine')")+$proxyArgs+@('.'))}
 'lock-images' {
  $cfg=Compose @('config','--format','json') -Capture|ConvertFrom-Json -AsHashtable
  $refs=@($cfg.services.Values|Where-Object{$_['image'] -and -not $_['build']}|ForEach-Object{$_['image']})
  $repos=@{JENKINS_VERSION='jenkins/jenkins';AGENT_VERSION='jenkins/inbound-agent';PULP_VERSION='pulp/pulp';BITBUCKET_VERSION='atlassian/bitbucket';SONAR_VERSION='sonarqube';TRIVY_VERSION='aquasec/trivy';NODE_VERSION='node';NGINX_VERSION='nginx'}
  $defaults=Read-EnvFile '.env.example'; foreach($k in $repos.Keys){$refs+="$($repos[$k]):$(Value $k $defaults[$k])"}
  $lock=[ordered]@{};foreach($ref in ($refs|Sort-Object -Unique)){$out=Invoke-Docker @('buildx','imagetools','inspect',$ref) -Capture;if($out -notmatch '(?m)^Digest:\s+(sha256:[a-f0-9]{64})'){throw "Digest introuvable : $ref"};$lock[$ref]=$Matches[1]}
  $lock|ConvertTo-Json|Set-Content images.lock.json -Encoding utf8
  $overrides=@{services=@{}};foreach($n in $cfg.services.Keys){$svc=$cfg.services[$n];if(-not $svc['build'] -and $svc['image'] -and $lock.Contains($svc['image'])){$overrides.services[$n]=@{image="$($svc['image'])@$($lock[$svc['image']])"}}}
  $overrides|ConvertTo-Json -Depth 10|Set-Content compose.lock.json -Encoding utf8
  $repos += @{TRAEFIK_VERSION='traefik';KEYCLOAK_VERSION='quay.io/keycloak/keycloak';LOKI_VERSION='grafana/loki';POSTGRES_VERSION='postgres';ALLOY_VERSION='grafana/alloy';PROMETHEUS_VERSION='prom/prometheus';GRAFANA_VERSION='grafana/grafana';CADVISOR_VERSION='ghcr.io/google/cadvisor'}; $pins=@();foreach($k in $repos.Keys){$tag=Value $k $defaults[$k];$ref="$($repos[$k]):$tag";if($lock.Contains($ref)){$pins+="$k=$tag@$($lock[$ref])"}};$pins|Set-Content versions.lock.env -Encoding utf8
  Write-Host 'Inventaire et fichiers de verrouillage générés ; application manuelle et qualification requises.'
 }
 'smoke' {
  $targets=[ordered]@{};if('docs' -in $selected){$targets.docs='http://localhost:3000/'}else{
   $targets.traefik="http://127.0.0.1:$(Value 'TRAEFIK_ADMIN_PORT' '8080')/ping"; $targets.portal="${scheme}://portal.${domain}/health"
   $routes=@{arcane=@('arcane|/api/health');core=@('bitbucket|/status','pulp|/pulp/api/v3/status/');ci=@('jenkins|/login');quality=@('sonarqube|/api/system/status');identity=@('keycloak|/realms/master/.well-known/openid-configuration');monitoring=@('grafana|/api/health');elk=@('kibana|/api/status');'docs-integrated'=@('docs|/');forgejo=@('forgejo|/');'python-dev'=@('python-dev|/healthz')}
   foreach($m in $selected){foreach($r in $routes[$m]){$n,$p=$r.Split('|',2);if($n -eq 'python-dev'){$targets[$n]="http://127.0.0.1:8090$p"}else{$targets[$n]="${scheme}://${n}.${domain}${p}"}}}
  }
  $failed=@();foreach($n in $targets.Keys){$ok=$false;for($i=0;$i -lt $Attempts;$i++){try{$response=Invoke-WebRequest -Uri $targets[$n] -NoProxy -TimeoutSec 10;if($response.StatusCode -ne 200){throw 'HTTP inattendu'};if($n -eq 'sonarqube' -and ($response.Content|ConvertFrom-Json).status -ne 'UP'){throw 'SonarQube pas prêt'};if($n -eq 'bitbucket' -and ($response.Content|ConvertFrom-Json).state -notin @('RUNNING','FIRST_RUN')){throw 'Bitbucket pas prêt'};if($n -eq 'pulp' -and -not ($response.Content|ConvertFrom-Json).versions){throw 'Pulp pas prêt'};$ok=$true;break}catch{if($i -lt $Attempts-1){Start-Sleep -Seconds 5}else{Write-Warning "$n : $($_.Exception.Message)"}}};if($ok){Write-Host "PASS $n"}else{$failed+=$n;Write-Host "FAIL $n"}}
  Compose @('ps','-a');if($failed.Count){throw "Smoke checks failed: $($failed -join ', ')"}
 }
 }
} catch { [Console]::Error.WriteLine($_.Exception.Message); exit 1 } finally {foreach($k in $previous.Keys){if ($null -eq $previous[$k]) { Remove-Item -LiteralPath ('Env:' + $k) -ErrorAction SilentlyContinue } else { [Environment]::SetEnvironmentVariable($k,$previous[$k],'Process') }};Pop-Location}
