---
title: Présentation
sidebar_position: 1
slug: /
---

# DevForge

![Architecture historique orient�e Bitbucket](/img/architecture.svg)

Ce sch�ma historique repr�sente la pile Bitbucket ; pour le flux Forgejo en d�veloppement et la s�paration des environnements, consulter [Flux dev/prod et uv](./23-flux-dev-prod-uv.md).

Plateforme locale d’industrialisation logicielle, destinée en premier lieu à Python. Le socle comporte 26 services déclarés, plus un coffre OpenBao indépendant, dont un initialiseur ELK ponctuel, un agent Python, cAdvisor et une documentation intégrée optionnels. Ce laboratoire n'est pas homologué pour la production.

| Domaine | Composants |
|---|---|
| Accès | Traefik, portail DevForge, Docusaurus |
| Administration | Arcane |
| Sources | Forgejo en développement ; Bitbucket Data Center sous licence en production |
| CI/CD | Jenkins, agent Python |
| Artefacts | Pulp All-in-One |
| Qualité et sécurité | SonarQube, Trivy |
| Identité | Keycloak |
| Secrets | OpenBao (optionnel, voir guide dédié) |
| Observabilité | ELK, Prometheus, Grafana, Loki, Alloy, cAdvisor, Blackbox, Alertmanager, Node Exporter, exporters PostgreSQL optionnels |
| Persistance | PostgreSQL × 3 |

Pour une installation neuve, commencer par le [parcours de A à Z](./20-premiere-installation.md). Pour une mise en production, consulter le [dossier homologation](./21-homologation.md). Les guides Installation et Réseau et certificats complètent ce parcours. Les diagrammes décrivent les flux logiques, pas des intégrations SSO déjà activées.
