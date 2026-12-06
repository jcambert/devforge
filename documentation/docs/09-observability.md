---
title: Observabilité ELK et Grafana
sidebar_position: 9
---
# Logs et métriques

```mermaid
flowchart LR
 D[Docker logs] --> A[Alloy] --> L[Loki] --> G[Grafana]
 APP[Applications JSON] --> LS[Logstash] --> E[Elasticsearch] --> K[Kibana]
 C[cAdvisor optionnel] --> P[Prometheus] --> G
 T[Traefik] --> P
```

Grafana provisionne Loki, Prometheus et un tableau de bord infrastructure. Dans Explore, Loki : `{container=~".+"}` ; Prometheus : `up`. Alloy filtre les conteneurs du projet `devforge`. L'accès Docker socket est sensible, même monté en lecture seule. cAdvisor est optionnel car les montages Linux et le mode privilégié sont difficiles à garantir sous Docker Desktop. Sans cAdvisor, les panneaux CPU/RAM seront vides.

## ELK authentifié

Elasticsearch initialise l'utilisateur `elastic` via le secret de `.env`. Le service ponctuel `elastic-init` crée le mot de passe `kibana_system` et un compte dédié à Logstash. Les services Kibana/Logstash attendent sa réussite. Se connecter à Kibana avec `elastic` au premier démarrage, créer un utilisateur nominatif restreint et une data view `docker-logs-*`. Les flux internes restent HTTP ; aucun port Elasticsearch/Logstash n'est publié sur l'hôte.

Logstash reçoit explicitement des journaux JSON sur `http://logstash:8080` depuis le réseau observe. La lecture directe des fichiers Docker, non portable sous Windows, a été supprimée. Les logs Docker ne sont donc pas automatiquement dupliqués dans ELK ; ils sont collectés par Alloy vers Loki. Configurer un expéditeur applicatif ou un collecteur ELK approuvé si la duplication est nécessaire. Test d'ingestion (sur un client autorisé dans observe) : POST JSON contenant `message` et `time` ; vérifier l'index dans Kibana.

Prometheus conserve 15 jours. Définir les politiques de rétention Loki/Elastic, l'ILM, les sauvegardes et alertes avant usage durable. Les mots de passe sont stockés dans `.env` pour le laboratoire ; passer à un gestionnaire de secrets pour production.
