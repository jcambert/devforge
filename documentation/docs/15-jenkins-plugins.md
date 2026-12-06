---
title: Préinstallation Jenkins
sidebar_position: 15
---

# Jenkins prêt pour une nouvelle installation

![Préparation de l’image Jenkins](/img/jenkins-bootstrap.svg)

Le fichier `jenkins/plugins.txt` est le manifeste versionné des **26 plugins directs** de DevForge. `jenkins-plugin-cli` installe également leurs dépendances, dans l'image Docker, après l'import des CA système et Java. L'inventaire Java lit les manifestes des archives réellement téléchargées et échoue si un plugin demandé manque.

| Besoin | Identifiants Jenkins |
|---|---|
| Pipeline et branches | `workflow-aggregator`, `pipeline-model-definition`, `workflow-multibranch`, `pipeline-stage-view`, `pipeline-utility-steps` |
| Sources | `git`, `git-client`, `cloudbees-bitbucket-branch-source`, `ssh-agent` |
| Configuration | `configuration-as-code`, `job-dsl`, `config-file-provider` |
| Tests et qualité | `junit`, `coverage`, `sonar`, `warnings-ng`, `htmlpublisher`, `checks-api` |
| Identité et secrets | `credentials-binding`, `role-strategy`, `oic-auth` |
| Exécution et entretien | `docker-workflow`, `ws-cleanup`, `timestamper` |
| Observabilité / notifications | `prometheus`, `email-ext` |

En développement Forgejo, utiliser Git avec un déclenchement configuré pour Forgejo ; Bitbucket Branch Source concerne Bitbucket Data Center en production. Dans cet environnement, éviter d'ajouter un second plugin Bitbucket sans besoin identifié. SonarQube Scanner nécessite un serveur et un scanner configurés ; certaines fonctions branches/PR nécessitent une édition SonarQube adaptée. Docker Pipeline ne fournit pas de moteur Docker à l'agent. L'agent inclut Python, Git, SSH et Trivy, sans socket Docker. Pytest, Ruff, Mypy, pip-audit, publication Pulp et autres outils sont des dépendances de projet ou commandes de pipeline, pas des plugins Jenkins.

## Première installation

Depuis la racine du projet, en PowerShell :

```powershell
./devforge.ps1 init
./devforge.ps1 up -Modules 'ci,security' -Tls -Corporate
```

Retirer les switches TLS/Corporate en laboratoire HTTP sans CA. Ouvrir Jenkins dans le portail. Déverrouiller l'instance avec :

```powershell
docker compose exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Cette commande suppose que le service est démarré dans le projet devforge complet. En mode modulaire, utiliser `docker compose -f compose.edge.yaml -f compose.ci.yaml exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword` avec le même `.env`.

Dans l'assistant, choisir la sélection des plugins, désélectionner les suggestions non nécessaires (None), terminer l'assistant, créer le compte administrateur et vérifier **Manage Jenkins / Plugins / Installed**. Les archives préinstallées sont copiées au premier démarrage par l'image officielle. Ne pas désactiver le setup wizard et ne pas autoriser les accès anonymes pour contourner l'installation.

## Mise à jour d'une instance existante

Sauvegarder le volume Jenkins, vérifier la compatibilité des versions du core et des plugins et construire l'image sans changer de projet ni de volume :

```powershell
$df = @('-f','compose.yaml','-f','compose.corporate.yaml','-f','compose.tls.yaml')
docker compose @df build jenkins
docker compose @df up -d --no-deps jenkins
```

L'image officielle applique ses règles de copie/mise à niveau du répertoire `ref` vers `JENKINS_HOME`. Les plugins manquants peuvent être copiés et des plugins gérés par l'image mis à jour. Les plugins existants installés manuellement ne sont pas systématiquement remplacés. Vérifier leurs versions et les erreurs de dépendances dans Jenkins ; ne pas forcer de downgrade ni supprimer le volume. Une image reconstruite avec le même tag est mutable jusqu'à publication par digest.

## Reproductibilité et inventaire

```powershell
docker run --rm --entrypoint cat devforge/jenkins:0.2.2 /opt/devforge/jenkins/plugins.resolved.txt
```

Le fichier contient les véritables `id:version` des plugins et transitifs téléchargés dans l'image. Il ne décrit pas nécessairement les versions actives d'un volume Jenkins déjà existant. Après validation du build et des plugins actifs, sauvegarder le verrou :

```powershell
$plugins = docker run --rm --entrypoint cat devforge/jenkins:0.2.2 /opt/devforge/jenkins/plugins.resolved.txt
if ($LASTEXITCODE -ne 0 -or -not $plugins) { throw 'Inventaire absent' }
$plugins | Set-Content jenkins/plugins.lock.txt -Encoding utf8
```

Le Dockerfile utilise ce lock s'il existe, avec `--latest false`. Il vérifie que l'ensemble des archives résolues correspond exactement au lock. Pour changer le manifeste : sauvegarder/déplacer le lock, reconstruire sur un core compatible, relire les avertissements de sécurité, tester, exporter et versionner le nouveau lock. Épingler aussi la version ou le digest Jenkins. Le premier build sans lock n'est pas reproductible ; aucun lock résolu n'est inventé dans cette livraison.

## Réseau d'entreprise

Les CA publiques approuvées, un PEM `.crt` par fichier, sont importées avant `jenkins-plugin-cli`, dans le système et le truststore Java. Docker Desktop doit déjà faire confiance au registre d'images. Pour un proxy HTTP simple, les build args standards sont transmis par le CLI depuis `.env` (`DEVFORGE_HTTP_PROXY`, `DEVFORGE_HTTPS_PROXY`, `DEVFORGE_NO_PROXY`) ou par `compose.proxy.yaml` pour la stack complète en Compose direct ; le script traduit les hôtes et ports pour Java. Pour une configuration plus complexe, demander un miroir approuvé ou définir des options JVM non sensibles dans `DEVFORGE_JENKINS_PLUGIN_JAVA_OPTS`. Ne pas placer de mots de passe dans ces options ou dans des build args personnalisés. Un proxy authentifié complexe peut exiger une configuration DSI spécifique, non automatisée. Les redirections vers les miroirs Jenkins doivent également être autorisées. La validation TLS reste active.

Le proxy du Jenkins **en exécution** peut être configuré dans Manage Jenkins / Plugins / Advanced settings indépendamment du build. Voir la documentation [Proxy Jenkins](https://www.jenkins.io/doc/book/system-administration/http-proxy-configuration/) et [Plugin Installation Manager](https://github.com/jenkinsci/plugin-installation-manager-tool).

## Configuration après installation

Les plugins sont préinstallés, pas les identifiants et intégrations. Configurer les éléments suivants :

- Jenkins URL publique, compte administrateur, rôles et restrictions d'exécution ; OIDC Keycloak seulement après validation d'un accès de secours.
- Connexion Bitbucket Data Center, credentials, multibranch, webhook et statuts de build.
- Serveur SonarQube, token, scanner, webhook Quality Gate et édition adaptée.
- Nœud permanent `python-agent`, label `python`, WebSocket, secret dans `.env`, puis démarrer avec `-Agent` ; le contrôleur ne doit pas servir de machine de build.
- Pulp : dépôts et compte de service avec permissions minimales. Trivy : accès à sa base CVE et validation des scans. Prometheus : plugin exposant `/prometheus/`, collecte à configurer avec accès maîtrisé ; SMTP pour les notifications.

Jenkins Configuration as Code et Job DSL sont installés pour une future configuration reproductible. Ils ne sont pas activés avec une configuration écrasant les paramètres ou secrets existants. La migration automatique d'un environnement d'entreprise nécessite des informations d'identité et d'autorisation propres à celui-ci.

Références : [image Docker officielle Jenkins](https://github.com/jenkinsci/docker), [plugins Jenkins](https://plugins.jenkins.io/), [installation hors ligne](https://www.jenkins.io/doc/book/installing/offline/).
