---
title: Architecture et réseau
sidebar_position: 4
---

# Architecture et flux

![Architecture historique orient�e Bitbucket](/img/architecture.svg)

Ce sch�ma historique repr�sente Bitbucket ; le diagramme ci-dessous indique aussi Forgejo en d�veloppement.

```mermaid
flowchart LR
  U[Poste] --> T[Traefik]
  T --> O[Portail DevForge]
  T --> D[Docusaurus]
  T --> F[Forgejo - developpement]
  T --> B[Bitbucket Data Center - production]
  T --> J[Jenkins]
  T --> K[Keycloak]
  T --> P[Pulp]
  F -. CI dev a configurer .-> J
  B -. CI prod a configurer .-> J
  J --> A[Agent Python]
  A --> S[SonarQube]
  A --> V[Trivy]
  A --> P
  F --> DB0[(PostgreSQL Forgejo)]
  B --> DB1[(PostgreSQL Bitbucket)]
  S --> DB2[(PostgreSQL Sonar)]
  K --> DB3[(PostgreSQL Keycloak)]
```

| Réseau | Rôle |
|---|---|
| edge | Traefik et interfaces web, alias DNS publics |
| core | Services CI/CD et échanges applicatifs |
| observe | Télémétrie et stockage logs/métriques |
| réseaux DB | Bases dédiées, internes, non publiées |

Les flux ci-dessus sont logiques : utiliser des environnements séparés, sans transfert automatique Forgejo → Bitbucket. Voir [Flux dev/prod et uv](./23-flux-dev-prod-uv.md).

Ports internes : portail 3000, Jenkins 8080, Forgejo 3000, Bitbucket 7990 / SSH 7999, Pulp 80, SonarQube 9000, Keycloak 8080, Trivy 4954, Grafana 3000, Kibana 5601, Elasticsearch 9200, Loki 3100, Prometheus 9090, cAdvisor 8080. Dashboard Traefik sur localhost:8080. Le socket Docker reste un accès sensible même monté en lecture seule.

Les URL publiques utilisent le domaine de `.env`. Pour les services backend sans interface publique, utiliser leurs noms Docker. Les noms publics peuvent être résolus par l'alias Traefik sur edge ; les certificats doivent être approuvés par les clients.
