---
title: Qualité et sécurité
sidebar_position: 7
---

# SonarQube et Trivy

SonarQube : ouvrir l'interface, changer le mot de passe initial, créer un projet et un token de service, configurer le scanner Jenkins et le Quality Gate. Publier les rapports pytest/coverage XML ; certaines fonctionnalités PR nécessitent une édition commerciale. Configurer un webhook Sonar vers Jenkins si `waitForQualityGate` est utilisé.

Trivy : le serveur central est accessible sur `http://trivy:4954`. L'agent embarque aussi le binaire pour les scans locaux, notamment secrets et misconfigurations. Valider le téléchargement des bases CVE via le proxy autorisé.

```bash
trivy fs --scanners vuln,secret,misconfig --severity HIGH,CRITICAL --exit-code 1 .
trivy fs --format cyclonedx --output sbom.json .
```

Définir une politique d'exceptions avec propriétaire, justification et expiration. Ne pas diffuser les rapports contenant des secrets. Les scans locaux n'utilisent pas automatiquement le serveur central ; activer `--server` uniquement pour les modes supportés. Planifier des rescans des versions déjà publiées. Aucun scan ne prouve l'absence de vulnérabilité.
