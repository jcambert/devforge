# DevForge v0.4.0 — révision documentaire 1, candidate de qualification

Plateforme DevSecOps : Forgejo pour le développement, Bitbucket Data Center sous licence pour la production, Jenkins + agent Python avec uv, Pulp, SonarQube, Trivy, Keycloak, ELK, Prometheus, Grafana, Loki, Alloy, cAdvisor, Docusaurus et portail. Les services sont modulaires ; Forgejo est un module optionnel distinct de Bitbucket. Voir `VALIDATION.md` avant déploiement. **Ce n'est pas une release homologuée.**

## Première installation et homologation

**Développement avec Forgejo et uv :** suivre le [guide dev/prod](documentation/docs/23-flux-dev-prod-uv.md) puis le [parcours pratique](documentation/docs/22-utiliser-stack.md). Pour la recette Bitbucket de production, consulter le [parcours de A à Z](documentation/docs/20-premiere-installation.md). Le [dossier homologation](documentation/docs/21-homologation.md) contient les exigences et la recette de production. L’agent Python inclut uv après reconstruction.

## Migration depuis v0.1.0, v0.2.0 ou v0.2.1

Arrêter proprement l'ancien projet (mêmes fichiers Compose qu'au démarrage), sans `down -v`. Sauvegarder les volumes selon les procédures éditeurs, le `.env`, `pulp/` (notamment les clés générées) et `certs/`. Extraire cette archive dans un nouveau dossier. Recopier les fichiers privés et clés Pulp sans écraser les nouveaux Dockerfiles/settings.py. Conserver le projet Docker `devforge`. Les clés de volumes de la v0.1.0 sont conservées. Vérifier la compatibilité des versions AVANT de démarrer sur des données existantes. Ne pas lancer deux projets du même nom simultanément.

```powershell
./devforge.ps1 init
./devforge.ps1 hosts
```

`init` ajoute les variables manquantes et conserve les valeurs existantes. Vérifier notamment les tags de versions repris, les paramètres de proxy, le domaine, et les secrets (aucun CHANGE_ME). Ajouter la ligne hosts générée avec les droits nécessaires. Déposer les CA publiques approuvées dans `certs/ca/` (un PEM `.crt` par fichier). Configurer également le proxy et la confiance de Docker Desktop/Engine avant le premier pull. Aucun contournement de TLS.

## Deux interfaces, un seul projet

PowerShell 7.2+ et Docker Compose v2 suffisent pour administrer DevForge. Aucun Python, Node.js ou Java hôte requis. Les scripts Python historiques sont conservés et mis à jour en parallèle. Voir [CLI PowerShell et Python](documentation/docs/14-cli.md).

## Documentation seule (aucun .env obligatoire)

```powershell
./devforge.ps1 lock-npm -Modules docs -Corporate
./devforge.ps1 up -Modules docs -Corporate
./devforge.ps1 smoke -Modules docs -Corporate
```

Retirer `-Corporate` si aucun CA d’entreprise n’est nécessaire. http://localhost:3000 — le premier ordre produit le véritable package-lock.json sur le réseau autorisé. Le conserver dans Git. Alternative directe : `docker compose -f compose.docs.yaml up -d --build` (sans lock, installation non reproductible).

## HTTPS d'entreprise

Préparer `certs/tls/server.crt` (chaîne serveur PEM) et `server.key` (clé serveur correspondante). Le SAN doit couvrir les noms du domaine configuré, notamment `portal.devforge.test` (et les interfaces monitoring si activées). Un wildcard approuvé est pratique. Puis :

```powershell
Copy-Item traefik/dynamic/tls.yaml.example traefik/dynamic/tls.yaml
./devforge.ps1 preflight -Modules edge -Tls -Corporate
./devforge.ps1 up -Modules edge -Tls -Corporate
./devforge.ps1 smoke -Modules edge -Tls -Corporate
```

Dashboard : http://localhost:8080/dashboard/ ; ping : http://localhost:8080/ping ; portail : https://portal.devforge.test. Le port 80 redirige vers HTTPS. L'outil force les quatre paramètres PUBLIC_* en cohérence avec le mode choisi. Les ports publics 80/443 sont requis pour la résolution interne via alias Docker. La CA qui signe le certificat serveur doit être approuvée par navigateur et applications.

## Déploiement progressif

```powershell
./devforge.ps1 up -Modules 'edge,core' -Tls -Corporate
./devforge.ps1 smoke -Modules 'edge,core' -Tls -Corporate
./devforge.ps1 up -Modules 'edge,core,ci,quality,security,identity' -Tls -Corporate
./devforge.ps1 up -Modules all -Tls -Corporate
./devforge.ps1 ps -Modules all -Tls
./devforge.ps1 logs -Modules all -Tls -Service bitbucket
```

Les modules déjà démarrés ne sont pas supprimés. Ne pas utiliser `--remove-orphans` avec un sous-ensemble. `all` active la documentation intégrée et le portail, mais pas agent ni cAdvisor. `-Agent` après création du nœud Jenkins et renseignement de son secret ; `-HostMetrics` uniquement après validation des montages privilégiés Linux. `-Modules 'edge,docs-integrated'` publie également la documentation derrière Traefik. La documentation autonome et intégrée utilisent le même code.

Compatibilité ancienne commande (stack complète seulement) :

```powershell
$df = @('-f','compose.yaml','-f','compose.corporate.yaml','-f','compose.tls.yaml','--profile','docs')
docker compose @df up -d --wait --wait-timeout 90 --no-deps traefik
if ($LASTEXITCODE -ne 0) { throw 'Traefik indisponible' }
docker compose @df up -d --build
```

Le wrapper est recommandé : Traefik démarre et doit être healthy avant les constructions longues. La recette directe ci-dessus applique la même séquence. L'override TLS complet force les URLs et les labels HTTPS. L'override corporate historique n'est plus nécessaire : les builds CA sont intégrés aux services. Il ne configure pas le proxy Docker à lui seul. Le mode direct conserve le proxy automatique de Docker Desktop ; si les variables `DEVFORGE_HTTP_PROXY`/`DEVFORGE_HTTPS_PROXY` doivent être transmises explicitement, ajouter `-f compose.proxy.yaml` (stack complète). Le CLI les transmet sans override supplémentaire.

## Jenkins préinstallé

L'image `devforge/jenkins:0.2.2` intègre 26 plugins déclarés et leurs dépendances après installation des CA. Aucun besoin d'installer les plugins suggérés pendant l'assistant : déverrouiller Jenkins, sélectionner les plugins à installer, désélectionner les suggestions inutiles (None), terminer la création du compte et vérifier la liste installée. Les identifiants, intégrations, rôles, SSO et l'agent restent à configurer. Ne jamais supprimer `jenkins_home` / le volume `devforge_jenkins` pour obtenir les nouveaux plugins.

```powershell
$df = @('-f','compose.yaml','-f','compose.corporate.yaml','-f','compose.tls.yaml')
docker compose @df build jenkins
docker compose @df up -d --no-deps jenkins
docker compose @df exec jenkins cat /opt/devforge/jenkins/plugins.resolved.txt
```

Après validation, exporter le véritable verrou depuis l'image construite :

```powershell
$plugins = docker run --rm --entrypoint cat devforge/jenkins:0.2.2 /opt/devforge/jenkins/plugins.resolved.txt
if ($LASTEXITCODE -ne 0 -or -not $plugins) { throw 'Inventaire Jenkins absent' }
$plugins | Set-Content jenkins/plugins.lock.txt -Encoding utf8
```

Le prochain build utilise le lock et vérifie l'inventaire exact. Conserver aussi le digest du core Jenkins et les archives d'images validées. Voir [guide Jenkins](documentation/docs/15-jenkins-plugins.md).

## Portail et diagnostics

`https://portal.devforge.test` (ajouter le nom DNS local et au certificat TLS). Il sonde les backends HTTP internes, affiche les réponses et les versions détectées lorsqu'elles sont disponibles. Il ne valide pas à lui seul le DNS/TLS du navigateur. Les interfaces techniques Prometheus, Alloy et cAdvisor sont privées par défaut ; l'override optionnel `compose.monitoring-ui.yaml` les expose via HTTPS et Basic Auth avec un fichier htpasswd privé. Voir [guide portail](documentation/docs/16-portal.md).

```powershell
./devforge.ps1 doctor -Modules all -Tls
./devforge.ps1 smoke -Modules all -Tls -Corporate
```

Le contrôle local des ports est heuristique : il accepte les ports déjà détenus par le service attendu. Docker reste l'autorité lors de l'allocation réelle. `doctor` ne montre pas les secrets ni les logs automatiquement.

## Qualification

`./devforge.ps1 lock-images -Modules all` génère un inventaire de digests et deux fichiers de verrouillage (ajouter les profils après validation de leurs prérequis). Voir guide qualification pour utilisation. `python -m unittest discover -s tests -v` après installation de `requirements-test.txt`. Le pipeline GitHub Actions fourni prévoit la validation Compose, Docusaurus, les tests du portail et une recette Jenkins/Traefik sur un runner Linux ; il ne valide pas toute la plateforme. Voir `VALIDATION.md` et `documentation/docs/13-qualification.md`.

Aucun certificat réel, mot de passe, lock npm ou Jenkins résolu ni digest inventé n'est livré. HTTPS termine à Traefik, les réseaux internes restent en HTTP. Ne pas exposer les ports ni utiliser les données réelles avant homologation DSI, licence Bitbucket et recette complète.

## DevForge v0.3.0 — OpenBao (candidate)

Le module indépendant `compose.secrets.yaml` ajoute un coffre-fort Raft/KV v2. Les modes historiques restent disponibles. Voir `documentation/docs/17-secrets.md` pour amorçage Shamir, politiques, migration vérifiée, CLI PowerShell et Python, HTTPS et exemple Jenkins AppRole. Aucun Python local obligatoire. Les variables historiques peuvent être retirées du `.env` après validation, mais restent visibles aux administrateurs Docker au runtime. Aucun secret réel fourni. Le mode Docker Secrets est expérimental.

## DevForge v0.4.0 — Arcane et observabilité (candidate)

Voir [migration](MIGRATION-0.4.0.md), [Arcane](documentation/docs/18-arcane.md), [monitoring](documentation/docs/19-monitoring.md) et [validation](VALIDATION-0.4.0.md). Les nouveaux services sont inclus dans le Compose complet et le CLI `all`, sauf exporters PostgreSQL (overlay) et Node Exporter (profil host-metrics). Le coffre OpenBao reste indépendant. Les interfaces internes des exporters ne sont pas publiées. Grafana contient 13 nouveaux dashboards et le dashboard historique. Aucune notification externe ni auto-update/auto-heal n'est activée par défaut. Le script de cibles PowerShell/Python permet d'activer TLS et les options, et de retirer les services non installés des sondes.
