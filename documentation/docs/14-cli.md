---
title: CLI PowerShell et Python
sidebar_position: 14
---
# Administrer DevForge sans Python

PowerShell 7.2+ (`pwsh`) et Docker Compose v2 sont les seuls outils nécessaires pour le CLI principal. Python 3.10+ est une alternative conservée pour Linux, la CI ou les futures intégrations. Les deux CLI utilisent les mêmes fichiers Compose et le même `.env`.

```mermaid
flowchart LR
  PS[PowerShell 7.2+] --> C[Docker Compose]
  PY[Python facultatif] --> C
  C --> M[Modules DevForge]
  E[.env et CA] --> C
```

## Premières commandes

```powershell
$PSVersionTable.PSVersion
./devforge.ps1 init
./devforge.ps1 hosts
./devforge.ps1 lock-npm -Modules docs -Corporate
./devforge.ps1 up -Modules docs -Corporate
./devforge.ps1 smoke -Modules docs -Corporate
```

Le mode Corporate exige au moins un CA `.crt` PEM approuvé. Le lock npm est construit dans Docker et exporté dans `documentation/`. Sans proxy d’entreprise, retirer `-Corporate`. Pour les sondes HTTPS PowerShell, la CA doit être approuvée dans le magasin de confiance du poste ; les CA du répertoire servent aux builds et ne sont pas importées automatiquement dans Windows. Le CLI Python charge également les CA du dossier pour ses sondes.

## Correspondance des commandes

| Action | PowerShell | Python |
|---|---|---|
| Initialiser | `./devforge.ps1 init` | `python scripts/devforge.py init` |
| DNS | `./devforge.ps1 hosts` | `python scripts/devforge.py hosts` |
| Config | `./devforge.ps1 config -Modules core` | `python scripts/devforge.py config --modules core` |
| Prévalidation | `./devforge.ps1 preflight -Modules core -Tls -Corporate` | `python scripts/devforge.py preflight --modules core --tls --corporate` |
| Démarrer | `./devforge.ps1 up -Modules core -Tls -Corporate` | `python scripts/devforge.py up --modules core --tls --corporate` |
| État | `./devforge.ps1 ps -Modules core -Tls` | `python scripts/devforge.py ps --modules core --tls` |
| Diagnostic | `./devforge.ps1 doctor -Modules all -Tls` | `python scripts/devforge.py doctor --modules all --tls` |
| Logs | `./devforge.ps1 logs -Modules core -Tls -Service bitbucket` | `python scripts/devforge.py logs --modules core --tls --service bitbucket` |
| Sondes | `./devforge.ps1 smoke -Modules core -Tls -Corporate` | `python scripts/devforge.py smoke --modules core --tls --corporate` |
| Arrêt | `./devforge.ps1 stop -Modules core -Tls` | `python scripts/devforge.py stop --modules core --tls` |
| Retrait conteneurs | `./devforge.ps1 down -Modules core -Tls` | `python scripts/devforge.py down --modules core --tls` |
| Lock npm | `./devforge.ps1 lock-npm -Modules docs` | `python scripts/devforge.py lock-npm --modules docs` |
| Lock images | `./devforge.ps1 lock-images -Modules all` | `python scripts/devforge.py lock-images --modules all` |

`-Modules` accepte une chaîne de noms séparés par des virgules : `-Modules 'edge,core,ci'`. Les switches `-Agent` et `-HostMetrics` activent les profils optionnels. `-MonitoringUI` ajoute l’override HTTPS Basic Auth (voir le guide portail) et nécessite TLS et monitoring. `up` attend le healthcheck Traefik avant les builds. `preflight` et `up` contrôlent les ports TCP locaux avec prise en compte des services existants ; les réservations système restent à contrôler. `-Attempts` permet d’ajuster le nombre de tentatives de chaque sonde PowerShell. Les commandes Docker utilisent toujours la racine du projet. Les variables publiques temporaires du CLI PowerShell sont restaurées en fin de commande. Les commandes `stop` et `down` ne suppriment pas les volumes ; ne jamais ajouter `-v`.

## Tests et limites

```powershell
pwsh -NoProfile -File tests/Test-DevForge.ps1
```

Le test de CLI ne requiert pas Python ; il vérifie le parseur PowerShell, l’initialisation et la sélection de modules avec un Docker simulé. Le pipeline CI ajoute un vrai `docker compose config` et la recette Docusaurus. Les tests Python historiques restent disponibles pour les mainteneurs. Les fichiers de verrouillage doivent être générés sur un réseau autorisé et révisés avant emploi. Les images et la compilation réelle nécessitent une qualification distincte.
