---
title: Première installation de A à Z
sidebar_position: 20
---

# Première installation de DevForge 0.4.0

Ce parcours est destiné à un poste Windows 11 avec Docker Desktop en mode conteneurs Linux et PowerShell 7.2 ou supérieur. Il ne nécessite ni Python, ni Node.js, ni Java sur Windows. Il suppose un environnement vide et un domaine local `devforge.test`. Les commandes sont à exécuter depuis la racine du ZIP extrait, dans PowerShell, sauf mention contraire. Ne pas utiliser de données métier réelles avant homologation. Une étape en échec bloque la suivante.

![Architecture logique](/img/architecture.svg)

```mermaid
flowchart TD
  A[Prérequis et licence] --> B[CA et certificat serveur]
  B --> C[Initialisation et DNS]
  C --> D[Documentation autonome]
  D --> E[Traefik et portail]
  E --> F[Sources et artefacts]
  F --> G[CI qualité sécurité identité]
  G --> H[ELK monitoring Arcane]
  H --> I[Agent et pipeline témoin]
  I --> J[OpenBao et migration]
  J --> K[Recette et sauvegarde]
```

## 0. Décisions avant installation

- Obtenir l'autorisation DSI pour Docker Desktop, WSL2, accès aux registres, socket Docker et CA d'entreprise. Vérifier également la licence Docker Desktop applicable.
- Confirmer une licence Bitbucket Data Center utilisable : Atlassian a arrêté les nouvelles souscriptions Data Center pour les nouveaux clients le 30 mars 2026. Vérifier le contrat existant ; sans licence, ne pas considérer Bitbucket comme opérationnel. Bitbucket Cloud est une alternative externe qui nécessite une adaptation.
- Dimensionnement indicatif du laboratoire complet : poste 64 Go RAM conseillé, 32 Go allouables à Docker comme point de départ, 8 à 16 CPU logiques, 250 Go SSD disponibles ; à mesurer, pas une garantie. Sur un poste plus petit, démarrer par modules.
- Obtenir des noms et certificats approuvés. Le domaine `.test` est local ; ne pas le présenter comme DNS de production. Ports hôte 80, 443, 8080, 7999, 3000 et 8200 selon modules.
- Choisir une politique de sauvegarde et un emplacement chiffré hors projet. Ne pas utiliser OneDrive ou un partage non approuvé pour les secrets.

## 1. Vérifier le poste

```powershell
$PSVersionTable.PSVersion
wsl --status
docker version
docker compose version
docker info --format '{{.OSType}}'
docker context show
docker system df
Get-NetTCPConnection -LocalPort 80,443,8080,7999,3000,8200 -State Listen -ErrorAction SilentlyContinue
```

Attendu : PowerShell 7.2+, daemon accessible, OSType `linux`, contexte local Docker Desktop, ports libres (ou appartenant au service attendu). Ne pas arrêter un processus inconnu pour libérer un port. Configurer les ressources WSL2/Docker selon les règles DSI. Contrôler le paramètre Linux `vm.max_map_count` dans la VM Docker, valeur cible minimale 524288 pour cette recette :

```powershell
docker run --rm node:22-bookworm cat /proc/sys/vm/max_map_count
```

Cette commande requiert déjà l'accès au registre (voir étape 2). Si la valeur est insuffisante, faire appliquer le réglage persistant par l'administrateur de l'environnement WSL2/Docker ; ne pas confondre avec un paramètre Windows. Vérifier aussi les limites de fichiers/processus SonarQube et Elasticsearch selon les versions retenues, et la disponibilité de `/dev/fuse` pour Pulp. Ne pas contourner ces prérequis par des privilèges arbitraires.

## 2. Réseau et confiance d'entreprise

Demander à la DSI les CA publiques approuvées (proxy Cato ou autre, racine et intermédiaires nécessaires), le proxy explicite si applicable et la chaîne TLS serveur avec sa clé privée autorisée. Ne jamais demander la clé privée d'une CA. Importer les CA approuvées dans le magasin Windows selon la procédure DSI, configurer le proxy dans Docker Desktop puis redémarrer Docker Desktop. Les pulls et BuildKit utilisent leur propre confiance ; le `.env` ne suffit pas.

```powershell
docker pull node:22-bookworm
docker pull traefik:v3.6.16
docker pull ghcr.io/getarcaneapp/manager:v3.2.1
```

Ces trois pulls sont des tests représentatifs, pas une vérification de tous les tags. Autoriser les registres Docker Hub, GHCR, Quay, Elastic et les sources de plugins Jenkins, npm, PyPI, paquets Linux, bases Trivy selon la liste validée par la DSI. Tester les pulls restants pendant la recette. En cas de `x509`, résoudre la confiance côté hôte/daemon avant de poursuivre. Ne pas employer `curl -k`, `strict-ssl=false` ou un registre insecure.

Extraire le ZIP dans un dossier local hors synchronisation, par exemple `C:\DevForge`. Adapter le chemin réel :

```powershell
Set-Location C:\DevForge
Test-Path .\compose.yaml
Test-Path .\devforge.ps1
Get-ChildItem .\certs\ca
```

Déposer un certificat CA PEM par fichier `.crt` dans `certs/ca/` ; inclure la CA émettant le certificat HTTPS DevForge si privée. Placer la chaîne serveur PEM dans `certs/tls/server.crt`, la clé correspondante dans `certs/tls/server.key`. Les SAN doivent couvrir tous les noms générés par `hosts`, notamment `arcane` et `secrets` (wildcard accepté si approuvé). Les interfaces monitoring facultatives nécessitent leurs SAN aussi. Aucune clé privée dans `certs/ca/`.

```powershell
Copy-Item traefik/dynamic/tls.yaml.example traefik/dynamic/tls.yaml
Test-Path certs/tls/server.crt
Test-Path certs/tls/server.key
```

Le mode HTTPS suivant suppose ces fichiers présents et approuvés. Pour un laboratoire sans CA d'entreprise, omettre `-Corporate` partout ; sans certificat serveur, utiliser seulement le mode HTTP loopback avec données fictives, omettre `-Tls` et adapter les URL et le monitoring. Ne pas traiter HTTP comme équivalent de production.

## 3. Initialiser secrets et DNS

```powershell
.\devforge.ps1 init
.\devforge.ps1 hosts
```

Sur un dossier neuf, `init` crée `.env` à partir des valeurs de référence, avec secrets aléatoires. Ne pas copier `.env.example` vers `.env` avant `init`, car les valeurs existantes, même CHANGE_ME, sont conservées. Ouvrir le fichier sur un poste privé (`notepad .env`) et modifier seulement les variables non sensibles voulues : `DOMAIN`, `DEVFORGE_HTTP_PROXY`, `DEVFORGE_HTTPS_PROXY`, `DEVFORGE_NO_PROXY`. Laisser `JENKINS_AGENT_SECRET` vide jusqu'à création du nœud. Les options `-Tls` fixent les PUBLIC_* pour les commandes du CLI ; en Compose direct utiliser l'override TLS complet. Ne pas afficher le `.env` dans un ticket.

Protéger le fichier par BitLocker et ACL approuvées. Le script `scripts/Protect-Secrets.ps1 -WhatIf` permet de visualiser la restriction au compte courant ; faire valider les conséquences avant de l'appliquer. Ajouter la ligne produite par `hosts` au fichier `C:\Windows\System32\drivers\etc\hosts` dans un éditeur élevé, sans écraser les autres entrées. Puis :

```powershell
ipconfig /flushdns
[System.Net.Dns]::GetHostAddresses('portal.devforge.test')
```

Attendu : 127.0.0.1. Ajouter `.devforge.test` aux exclusions du proxy navigateur selon la procédure DSI. `NO_PROXY` doit aussi inclure les noms internes nécessaires ; le CLI complète sa liste.

## 4. Documentation autonome

```powershell
.\devforge.ps1 lock-npm -Modules docs -Corporate
.\devforge.ps1 up -Modules docs -Corporate
.\devforge.ps1 smoke -Modules docs -Corporate
```

Ouvrir http://localhost:3000. Le premier ordre génère le lock npm depuis Docker ; conserver ce fichier pour reproduire le build. Le projet documentaire autonome est distinct du projet principal. Si la compilation échoue, consulter les logs de build, corriger la cause et relancer ce module uniquement. La dépendance Mermaid layout-elk est explicitement déclarée. Aucune installation Node locale.

## 5. Traefik et portail

```powershell
.\devforge.ps1 preflight -Modules edge -Tls -Corporate
.\devforge.ps1 up -Modules edge -Tls -Corporate
.\devforge.ps1 smoke -Modules edge -Tls -Corporate
Invoke-RestMethod -Uri http://localhost:8080/ping -NoProxy
Test-NetConnection portal.devforge.test -Port 443
```

Attendu : `OK`, TCP True, portail HTTPS sans avertissement. Ouvrir http://localhost:8080/dashboard/ et https://portal.devforge.test. Vérifier les routeurs :

```powershell
Invoke-RestMethod http://localhost:8080/api/http/routers -NoProxy |
  Select-Object name,status,rule,service
```

Le tableau de bord est local, non protégé par SSO ; ne pas le publier. Le CLI démarre Traefik avant les builds et attend son healthcheck. Ne pas poursuivre si le ping échoue.

## 6. Bitbucket et Pulp

```powershell
.\devforge.ps1 up -Modules 'edge,core' -Tls -Corporate
.\devforge.ps1 smoke -Modules 'edge,core' -Tls -Corporate
```

Bitbucket : https://bitbucket.devforge.test. Terminer l'assistant avec la licence autorisée et l'URL publique HTTPS. PostgreSQL est configuré par JDBC ; si l'assistant demande la connexion, hôte `bitbucket-db`, port 5432, base et utilisateur `bitbucket`, mot de passe BITBUCKET_DB_PASSWORD du fichier privé. Créer le compte admin nominatif ou de secours, puis projet `DEVFORGE`, dépôt `python-demo`, branche `main` et règle de revue. Tester clone/push avec un compte dédié et un credential approuvé. La recherche de code peut nécessiter OpenSearch non fourni. Un état FIRST_RUN peut passer la sonde sans licence ni dépôt opérationnel.

Pulp : https://pulp.devforge.test/pulp/api/v3/status/. Contrôler la présence des plugins `python` et `container` et des workers. Sur une installation neuve, initialiser le compte admin via terminal privé :

```powershell
docker exec -it devforge-pulp-1 pulpcore-manager reset-admin-password
```

Configurer un repository Python, publication et distribution selon la version effective du plugin et les URL retournées. Créer un compte éditeur de packages à droits limités. Le client Pulp peut être installé dans un environnement Python conteneurisé approuvé (pas sur Windows). Voir [guide Pulp](./06-artefacts.md). Ne pas confondre endpoint upload et index pip. Validation finale : publier un wheel témoin et le réinstaller dans un environnement vierge. Ne pas utiliser un dépôt public en fallback non contrôlé.

## 7. Jenkins, SonarQube, Trivy et Keycloak

```powershell
.\devforge.ps1 up -Modules 'edge,ci,quality,security,identity' -Tls -Corporate
.\devforge.ps1 smoke -Modules 'edge,ci,quality,security,identity' -Tls -Corporate
```

Les modules précédents restent démarrés ; ne pas utiliser `--remove-orphans`.

### Jenkins

```powershell
docker exec devforge-jenkins-1 cat /var/jenkins_home/secrets/initialAdminPassword
```

Ouvrir https://jenkins.devforge.test, déverrouiller, utiliser l'installation sélective sans télécharger inutilement les plugins suggérés, créer l'administrateur et confirmer l'URL publique. Vérifier les 26 plugins déclarés et leurs dépendances dans Manage Jenkins > Plugins ; confirmer qu'ils sont actifs, pas uniquement présents dans l'image. Le mot de passe initial n'est pas à diffuser.

```powershell
docker exec devforge-jenkins-1 cat /opt/devforge/jenkins/plugins.resolved.txt
```

Voir [plugins et verrouillage](./15-jenkins-plugins.md). Créer un dossier de projet, des credentials de portée dossier, un compte Git de service et le credential Sonar. Ne pas exposer ces secrets aux PR non fiables. Les configurations JCasC et SSO ne sont pas provisionnées automatiquement.

### SonarQube et Trivy

Ouvrir https://sonarqube.devforge.test ; sur une installation neuve, identifiants initiaux usuels `admin/admin`, changer immédiatement le mot de passe. Créer projet, token d'analyse, Quality Gate ; configurer Jenkins (serveur Sonar, credential, scanner, webhook si nécessaire). Certaines fonctions PR exigent une édition commerciale. Trivy n'a pas d'UI publique : le serveur est `trivy:4954`. Vérifier ses logs, téléchargement des bases et scan réel depuis l'agent.

### Keycloak

Ouvrir https://keycloak.devforge.test/admin/ avec `admin` et KEYCLOAK_ADMIN_PASSWORD. Créer un administrateur durable à droits adaptés, un realm `devforge`, groupes et utilisateurs de test. Configurer MFA et un client par application au fur et à mesure ; le SSO n'est pas automatique. Ne pas supprimer le seul compte de secours. Vérifier issuer HTTPS et découverte OIDC. Voir [identité](./08-identity.md).

## 8. Observabilité, Arcane et documentation intégrée

```powershell
.\scripts\Configure-Monitoring.ps1 -Tls -Domain devforge.test
.\devforge.ps1 up -Modules all -Tls -Corporate
.\devforge.ps1 doctor -Modules all -Tls -Corporate
.\devforge.ps1 smoke -Modules all -Tls -Corporate
```

Ce lancement comprend les services principaux et la documentation intégrée, pas OpenBao indépendant, pas l'agent Python ni les métriques hôte facultatives. `elastic-init` doit terminer avec code 0. Le CLI n'attend pas tous les services après `up`, d'où doctor et smoke. Pour Grafana, utilisateur `admin`, mot de passe GRAFANA_ADMIN_PASSWORD ; vérifier sources Prometheus/Loki, puis dashboards DevForge. Kibana : compte `elastic` et ELASTIC_PASSWORD pour amorçage uniquement ; créer des comptes dédiés. Arcane : utilisateur `arcane`, mot de passe initial :

```powershell
docker exec devforge-arcane-1 cat /app/data/initial-admin-password
```

Changer immédiatement ce mot de passe, limiter les accès à Arcane aux administrateurs Docker. Ne pas activer auto-update/auto-heal sur cette plateforme. Vérifier conteneurs et journaux sans modifier les stacks depuis Arcane. Le dossier DevForge n'est volontairement pas monté dans Arcane.

```powershell
docker exec devforge-prometheus-1 promtool check config /etc/prometheus/prometheus.yml
docker exec devforge-alertmanager-1 amtool check-config /etc/alertmanager/alertmanager.yml
```

Dans Grafana, vérifier `probe_success`, `up`, les sondes TLS et l'historique. Une réponse 401 n'est pas une preuve de bonne santé. Configurer SMTP/webhook Alertmanager selon DSI ; aucune notification externe par défaut. Pour les métriques facultatives et les exporter SQL, suivre [monitoring](./19-monitoring.md), créer des comptes `pg_monitor` dédiés, ne pas utiliser les comptes DB administrateurs. Les cibles doivent correspondre aux modules réellement démarrés. Les métriques hôte concernent Linux Docker, pas Windows.

## 9. Agent Python et pipeline de preuve

Cette section de recette **production** concerne Bitbucket Data Center. En développement, utiliser Forgejo et les identifiants spécifiques de développement, comme indiqué dans [Flux dev/prod avec uv](./23-flux-dev-prod-uv.md). Aucune synchronisation automatique entre les deux dépôts n'est fournie.

Dans Jenkins → Manage Jenkins → Nodes, créer le nœud permanent `python-agent`, label `python`, répertoire `/home/jenkins/agent`, connexion entrante via WebSocket. Reporter son secret dans `.env` sans l'exposer. Construire l'agent mis à jour contenant `uv`, le démarrer et vérifier son statut en ligne en suivant le [guide uv](./23-flux-dev-prod-uv.md). Ne pas utiliser un agent de développement pour des secrets de production sans isolation et politique d'accès adaptées.

Pour le dépôt Bitbucket de recette, copier et adapter les fichiers `examples/Jenkinsfile`, `pyproject.toml`, `uv.lock`, `calculatrice.py` et `tests/test_calculatrice.py` à la racine d'un dépôt témoin. Enregistrer et relire le verrou uv. Configurer un job Jenkins avec l'URL HTTPS et un credential Bitbucket dédiés, puis valider le checkout, le test JUnit, la couverture, Trivy et les artefacts wheel/sdist. La découverte multibranche, les webhooks et les statuts Bitbucket requièrent une configuration et un test séparés. Le Jenkinsfile exemple n'ajoute pas automatiquement Sonar ni la publication Pulp ; leur intégration et le Quality Gate restent à qualifier. Tester un échec volontaire et vérifier qu'il bloque la publication.

## 10. OpenBao : sécuriser le stockage des secrets

Ne nettoyer le `.env` qu'après réussite du parcours précédent. Conserver une sauvegarde chiffrée, les clés Pulp et les données. OpenBao est un projet séparé ; Traefik doit déjà être actif.

```powershell
docker compose -f compose.secrets.yaml -f compose.secrets-tls.yaml up -d
docker compose -f compose.secrets.yaml exec openbao bao status
```

Si non initialisé, appliquer une seule fois les étapes du [guide OpenBao](./17-secrets.md) : `bao operator init -key-shares=5 -key-threshold=3`, sauvegarder séparément les cinq fragments et le token initial sur des supports approuvés, déverrouiller avec trois fragments, activer KV v2, audit, politiques runtime/migration, créer des tokens limités. Ne pas enregistrer le terminal. Vérifier HTTPS et `Sealed=false` ; le coffre reste mono-nœud et le trafic interne HTTP dans cette version.

```powershell
.\secrets.ps1 migrate
.\secrets.ps1 verify
.\scripts\Configure-Monitoring.ps1 -Tls -Vault -Domain devforge.test
.\secrets.ps1 up -Tls -Corporate -Agent
```

Utiliser le token migration pour migrate/verify, runtime pour up. Omettre `-Agent` si l'agent n'est pas configuré. Valider à nouveau le pipeline, les interfaces et la récupération après redémarrage du coffre. Activer le lien OpenBao du portail via `compose.secrets-portal.yaml` seulement si nécessaire et en conservant la configuration TLS (overlay non automatique). Pour le nettoyage facultatif, suivre `secrets.ps1 clean` avec token autorisé à lire et confirmation explicite, après sauvegarde et vérification. Les variables injectées restent visibles aux administrateurs Docker. Après nettoyage, utiliser `secrets.ps1 up` pour recréer la stack, pas Compose direct ni `devforge.ps1 init` pour recréer les secrets. Le wrapper sécurisé ne couvre pas toutes les commandes de diagnostic ; utiliser `docker ps`, `docker logs` ciblés, sans afficher l'environnement.

## 11. Accès et vérifications finales

| Service | Adresse | Contrôle |
|---|---|---|
| Portail | https://portal.devforge.test | Liens et état |
| Traefik | http://localhost:8080/dashboard/ | Routeurs et services |
| Bitbucket | https://bitbucket.devforge.test | Clone et push |
| Jenkins | https://jenkins.devforge.test | Pipeline témoin |
| Pulp | https://pulp.devforge.test/pulp/api/v3/status/ | Workers et artefact |
| SonarQube | https://sonarqube.devforge.test | Quality Gate |
| Keycloak | https://keycloak.devforge.test/admin/ | Login et rôles |
| Grafana | https://grafana.devforge.test | Métriques et alertes |
| Kibana | https://kibana.devforge.test | Recherche d'un log témoin |
| Arcane | https://arcane.devforge.test | Inventaire Docker |
| OpenBao | https://secrets.devforge.test/ui/ | Coffre déverrouillé |
| Documentation | https://docs.devforge.test | Site compilé |
| Documentation autonome | http://localhost:3000 | Site indépendant |

Trivy, Prometheus, Loki, Elasticsearch, Logstash, Alloy, Alertmanager et PostgreSQL restent internes par défaut. Les ports techniques ne doivent pas être ouverts pour contourner Traefik.

Test d'incident en laboratoire : arrêter `docs` intégré, vérifier que les sondes et Alertmanager signalent l'incident, puis redémarrer avec la même configuration et vérifier résolution. Ne pas faire ce test sur un service critique. Tester aussi la restauration de données sur un environnement distinct. Voir [recette production](./21-homologation.md).

## 12. Exploitation et dépannage

Avant nettoyage du `.env` :

```powershell
.\devforge.ps1 doctor -Modules all -Tls -Corporate
.\devforge.ps1 logs -Modules all -Tls -Service traefik
.\devforge.ps1 stop -Modules all -Tls -Agent
```

Omettre `-Agent` si non configuré. Après nettoyage, `docker stop` ciblé permet un arrêt contrôlé sans interpolation Compose ; arrêter l'agent et les applications avant les bases, OpenBao en dernier. Ne pas utiliser `down -v`, `docker system prune --volumes` ou `--remove-orphans`. Un redémarrage OpenBao impose un unseal. Pour un lancement complet direct avant nettoyage du `.env` (sans agent ni coffre) :

```powershell
$df = @('-f','compose.yaml','-f','compose.corporate.yaml','-f','compose.tls.yaml','--profile','docs')
docker compose @df up -d --wait --wait-timeout 90 --no-deps traefik
if ($LASTEXITCODE -ne 0) { throw 'Traefik indisponible' }
docker compose @df up -d --build
if ($LASTEXITCODE -ne 0) { throw 'Déploiement incomplet' }
```

Le CLI est préférable pour le proxy, la prévalidation et la cohérence des paramètres. Ne pas activer tous les profils avec `*`.

| Symptôme | Action |
|---|---|
| Variables manquantes | Vérifier dossier et init, ne pas recréer les secrets après migration |
| TLS non approuvé | Vérifier CA Windows/daemon puis CA image, chaîne et SAN |
| Port déjà occupé | Identifier service et contexte Docker, ne pas tuer arbitrairement |
| Traefik absent | Démarrer edge seul et consulter logs |
| HTTP 404 | Vérifier règle Host, entrypoint, DNS et routeur |
| HTTP 502 | Vérifier backend, santé et réseau devforge-edge |
| Sonar/Elastic arrêtés | Examiner mémoire, OOM, vm.max_map_count et logs |
| Agent offline | Vérifier nom, secret, websocket et confiance TLS |
| OpenBao sealed | Déverrouiller, jamais réinitialiser |
| Dashboard vide | Contrôler cibles, exporter, permissions et scrapes |

**Fin de recette laboratoire :** sauvegarde/restauration vérifiée, pipeline témoin réussi, alertes testées, inventaire de versions figé et anomalies consignées. La réussite de ce guide n'est pas une homologation production.
