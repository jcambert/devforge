---
title: Dépannage et recette
sidebar_position: 11
---

# Dépannage

| Symptôme | Vérification |
|---|---|
| x509 unknown authority | CA du daemon, du build et du runtime ; SAN, chaîne, expiration |
| Proxy 407 | Authentification et politique DSI |
| Traefik absent ou arrêté | Démarrer Traefik seul, attendre `/ping`, exécuter `doctor`, contrôler ports et logs |
| Traefik 404 | Host, entrypoint, DNS, labels, fichier TLS |
| Traefik 502 | Port interne, réseau edge, service prêt |
| Plugins Jenkins incompatibles | Vérifier le core, les versions résolues, le proxy et les CA ; ne pas effacer le volume |
| Agent offline | Secret, nom, WebSocket, URL Jenkins, CA |
| Elasticsearch/SonarQube arrêté | RAM, vm.max_map_count, logs |
| Pulp ne démarre pas | FUSE, droits, image et settings |
| Logs ELK absents | Envoyer un événement JSON à Logstash, contrôler elastic-init et les identifiants |
| OIDC issuer mismatch | URL publique, proxy headers, CA, DNS |
| Image manifest unknown | Tag disponible, architecture, miroir autorisé |

## Recette minimale

- Vérifier les images de base et leurs digests puis utiliser `./devforge.ps1 config -Modules all`.
- Contrôler tous les services et leur URL de santé ; tester la chaîne TLS sans désactiver la vérification.
- Créer un dépôt, pousser un commit, constater le webhook et exécuter un build sur l'agent.
- Vérifier les rapports Sonar, le résultat Trivy, la publication Pulp puis installer le paquet.
- Produire un log et une métrique ; retrouver les données dans Loki, Kibana et Prometheus.
- Vérifier les refus d'accès, sauvegarder et restaurer un projet test.

## État de validation

Archive et YAML vérifiés statiquement ; aucun démarrage Docker ni build Docusaurus exécuté dans l'environnement de génération (Docker absent et registre npm inaccessible). Les versions exactes, certificats, proxy, licences et intégrations doivent être validés sur le réseau cible.
