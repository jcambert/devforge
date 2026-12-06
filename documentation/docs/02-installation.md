---
title: Installation
sidebar_position: 2
---
# Installer DevForge v0.2.2

Docker Engine Linux ou Docker Desktop WSL2, Compose v2 récent, PowerShell 7.2+ (ou Python 3.10+ pour le CLI alternatif). Prévoir 32 Go de RAM pour le laboratoire complet, davantage pour les builds. Licence Bitbucket Data Center nécessaire uniquement si le module `core` / Bitbucket est sélectionné ; Forgejo est le choix de développement dans le module distinct `forgejo`. Sur Linux, vérifier `vm.max_map_count >= 524288`, `nofile >= 131072`, `nproc >= 8192` pour SonarQube ; sur Docker Desktop, faire valider les réglages de la VM Linux. L'option cAdvisor requiert des accès privilégiés.

## Initialisation

```powershell
./devforge.ps1 init
./devforge.ps1 hosts
```

Ajouter la ligne hosts générée (Windows : `C:\Windows\System32\drivers\etc\hosts`). En cas de migration, arrêter l'ancienne stack et sauvegarder `.env`, clés et volumes ; recopier les secrets et CA existants, conserver les noms de volumes et valider les migrations éditeurs. Ne jamais utiliser `down -v` pour une mise à jour.

## Documentation autonome

```powershell
./devforge.ps1 lock-npm -Modules docs
./devforge.ps1 up -Modules docs
./devforge.ps1 smoke -Modules docs
```

Ouvrir http://localhost:3000. Le fichier `compose.docs.yaml` n'exige aucun secret des autres services. Le verrou npm est généré dans Docker après installation des CA. Le garder dans Git. Le build utilise Node 22 Debian et Nginx pour le runtime.

## Modules

| Module | Services |
|---|---|
| edge | Traefik, portail DevForge |
| forgejo | Forgejo et sa base PostgreSQL, optionnel, développement |
| core | Bitbucket Data Center, PostgreSQL, Pulp ; prévu ici pour la production |
| ci | Jenkins, agent Python optionnel |
| quality | SonarQube, PostgreSQL |
| security | Trivy |
| identity | Keycloak, PostgreSQL |
| monitoring | Grafana, Loki, Alloy, Prometheus, cAdvisor optionnel |
| elk | Elasticsearch, initialiseur, Logstash, Kibana |
| docs-integrated | Documentation derrière Traefik |

Le CLI ajoute edge automatiquement. Il sélectionne seulement les fichiers nécessaires. `all` sélectionne tous les modules, y compris docs-integrated ; agent et cAdvisor restent optionnels. Ajouter `-Agent` après configuration du nœud ; `-HostMetrics` sur un hôte approuvé.

```powershell
./devforge.ps1 up -Modules edge
./devforge.ps1 up -Modules 'edge,core'
./devforge.ps1 up -Modules all
```

HTTP est réservé au laboratoire local. Pour HTTPS, suivre le guide certificats et ajouter `-Tls -Corporate` aux commandes. Garder les mêmes paramètres pour `ps`, `logs`, `stop`. Les modules non sélectionnés ne sont pas arrêtés automatiquement.


Pour une installation entièrement neuve, suivre le [parcours de première installation](./20-premiere-installation.md), qui réunit la configuration de tous les services.
