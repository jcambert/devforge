---
title: Portail et diagnostic
sidebar_position: 16
---

# Portail DevForge

![Schéma du portail](/img/portal.svg)

Le portail est accessible sur `https://portal.devforge.test` en mode HTTPS, ou `http://portal.devforge.test` en mode HTTP. Il fait partie du module edge et n'expose aucun port supplémentaire sur l'hôte. Le nom doit figurer dans le DNS local et dans les SAN du certificat. Le CLI `hosts` le génère.

Il propose le lien Forgejo lorsque le module `forgejo` est sélectionné, ainsi que les liens Bitbucket, Jenkins, Pulp, SonarQube, Keycloak, Grafana, Kibana, Docusaurus et Traefik. Les sondes internes HTTP sont actualisées toutes les 30 secondes ; elles distinguent une réponse, une authentification, une redirection, une initialisation ou un échec. La version effective est affichée uniquement lorsque l'API ou l'en-tête la fournit (Jenkins, SonarQube, Grafana). Les sondes ne prouvent pas le succès de l'accès HTTPS depuis le navigateur, ni les scénarios fonctionnels, et une application absente peut simplement ne pas appartenir aux modules actifs.

```mermaid
flowchart LR
  B[Navigateur] --> T[Traefik HTTPS]
  T --> O[Portail DevForge]
  O --> A[Sondes HTTP internes fixes]
  A --> J[Jenkins]
  A --> S[SonarQube]
  A --> G[Grafana]
```

Le serveur Node intégré ne dépend d'aucun package npm externe et n'accepte pas d'URL de sonde arbitraire. Il reste réservé à un laboratoire local ; aucun SSO du portail n'est activé.

## Accès aux interfaces techniques (optionnel)

Par défaut, Prometheus, Alloy et cAdvisor ne sont pas accessibles via Traefik. Grafana est le point d'entrée de supervision. L'override `compose.monitoring-ui.yaml` permet d'ajouter les trois interfaces en HTTPS avec Basic Auth, sans publier de ports hôte supplémentaires. Il est opt-in et non homologué.

Créer un hash bcrypt via un outil approuvé. Si Docker peut télécharger l'image Apache, depuis PowerShell :

```powershell
docker run --rm -it httpd:2.4-alpine htpasswd -nB devforge-monitor
```

Saisir le mot de passe à l'invite (pas dans la ligne de commande), copier uniquement la ligne `utilisateur:hash` dans `certs/monitoring.htpasswd`, en UTF-8 sans BOM. Ce fichier est privé et exclu de Git et du contexte de build. Ne pas utiliser un mot de passe d'entreprise existant. Ajouter les noms `prometheus.devforge.test`, `alloy.devforge.test`, `cadvisor.devforge.test` au DNS/hosts et vérifier les SAN. Le fichier est monté en lecture seule et doit exister avant le lancement.

```powershell
./devforge.ps1 hosts -MonitoringUI
./devforge.ps1 up -Modules all -Tls -Corporate -MonitoringUI
```

Ajouter `-HostMetrics` uniquement si les montages privilégiés cAdvisor sont autorisés et compatibles. Le portail affiche alors les liens de monitoring supplémentaires ; cAdvisor reste indisponible s'il n'est pas lancé. Conserver `-MonitoringUI` pour administrer cette variante. Avec Docker Compose direct, utiliser `-f compose.monitoring-ui.yaml` après les fichiers de base/TLS et `--profile host-metrics` seulement si souhaité. Vérifier une réponse 401 sans identifiants sur chaque interface activée avant toute utilisation. Le Basic Auth ne remplace pas un SSO d'entreprise ni une isolation réseau renforcée.

## Diagnostic rapide

```powershell
./devforge.ps1 doctor -Modules all -Tls
./devforge.ps1 smoke -Modules all -Tls -Corporate
```

Le diagnostic affiche les états, codes de sortie, OOM et healthchecks ; les logs sont à consulter par service. `elastic-init` peut sortir à zéro après initialisation ; un agent activé directement sans secret sort à zéro sans boucle de redémarrage. Le CLI refuse `-Agent` si le secret est absent.

Traefik doit être lancé et healthy avant les builds. Le dashboard est servi par `traefik/dynamic/dashboard.yaml` via `api@internal` ; le conteneur Traefik est exclu du Docker Provider. Vérifier `/ping` sur le port admin, puis les routeurs et le réseau edge. Le contrôle préalable des ports détecte les écoutes locales concurrentes mais pas toutes les réservations Windows/WSL ou configurations de daemon distant. Ne pas exposer le port admin en dehors de la boucle locale.
