---
sidebar_position: 19
---
# Monitoring des services et alertes

![Architecture monitoring](/img/monitoring.svg)

Prometheus collecte les métriques et les résultats des sondes Blackbox. Grafana affiche les dashboards ; Alertmanager regroupe les incidents. Alloy envoie les journaux Docker à Loki, ELK conserve sa fonction de collecte applicative distincte.

```mermaid
flowchart TD
  A[Services DevForge] --> B[Blackbox et exporters]
  B --> C[Prometheus]
  C --> D[Grafana]
  C --> E[Alertmanager]
  A --> F[Alloy]
  F --> G[Loki]
  G --> D
  H[Administrateur] --> I[Arcane]
  I --> A
```

## Activation

Les sondes internes sont actives dans le module monitoring, avec une liste par défaut correspondant à la stack complète. Une installation partielle doit exclure les services non installés. Les contrôles TLS, OpenBao, Jenkins métriques, cAdvisor/Node Exporter et PostgreSQL sont activables indépendamment.

```powershell
.\scripts\Configure-Monitoring.ps1 -Tls -Vault -Domain devforge.test
.\devforge.ps1 up -Modules all -Tls -Corporate
```

Pour OpenBao, démarrer le projet coffre avec `compose.secrets.yaml` et `compose.secrets-tls.yaml` après Traefik ; ces fichiers raccordent le coffre au réseau edge. En mode HTTP local, utiliser à la place `compose.secrets-monitoring.yaml`. La sonde 200 détecte notamment un coffre scellé (503) ou non initialisé (501). Les contrôles TLS utilisent les CA du bundle embarqué, pas une désactivation de validation. Toute CA privée émettant le certificat DevForge doit être placée dans `certs/ca` avant le build Blackbox. Les fichiers JSON `monitoring/targets` sont relus automatiquement par Prometheus. Les ports publics standard 80/443 sont supposés ; adapter les cibles pour un autre port. Les sondes HTTPS vérifient le routage depuis Docker, pas le fichier hosts ni le proxy du navigateur Windows.

Les sondes distinguent : succès HTTP, simple accessibilité (redirections ou authentification), validation du corps SonarQube, connectivité TCP Trivy, expiration TLS. Une réponse 401 d'Elasticsearch signifie accessible, non cluster sain. Les métriques Keycloak sont activées sur son port de management interne 9000. Les scrapes Jenkins nécessitent le plugin Prometheus et sa configuration d'accès ; ne pas ouvrir les métriques publiquement. Les sondes internes ne remplacent pas des tests de bout en bout.

## Exporters facultatifs

`-HostMetrics` du CLI active cAdvisor et Node Exporter. Ajouter `-HostMetrics` au script de cibles pour les collecter. Ils observent la VM Linux Docker Desktop, pas le poste Windows. Vérifier les montages privilégiés et les autorisations DSI. Pour PostgreSQL, créer un utilisateur `devforge_monitor` LOGIN distinct sur chaque instance, lui attribuer `pg_monitor`, vérifier CONNECT sur la base et fournir les trois variables `BITBUCKET_MONITOR_PASSWORD`, `SONAR_MONITOR_PASSWORD`, `KEYCLOAK_MONITOR_PASSWORD` via un canal protégé. Ne pas utiliser les comptes administrateurs. Les secrets de ces trois exporters optionnels ne sont pas encore gérés automatiquement par OpenBao. L'overlay `compose.postgres-monitoring.yaml` est destiné à la stack complète, avec ses trois réseaux privés. Activer ensuite les cibles avec `-Postgres`. Ne pas publier les ports 9187.

## Alertes et validation

Alertmanager est interne (`alertmanager:9093`). Le receiver local ne transmet aucune notification externe par défaut. Configurer un receiver SMTP ou webhook approuvé et protéger ses identifiants avant activation. Les alertes sont visibles dans Grafana via la série `ALERTS` et dans Prometheus. Les dashboards provisionnés sont accessibles depuis Grafana, dossier General. Les données absentes ne signifient pas bonne santé. Pour tester une alerte, arrêter seulement `docs` dans un environnement de recette, vérifier l'échec de sonde puis la résolution après redémarrage. Ne pas arrêter un service de production pour ce test.

```powershell
docker compose exec -T prometheus promtool check config /etc/prometheus/prometheus.yml
docker compose exec -T alertmanager amtool check-config /etc/alertmanager/alertmanager.yml
```

Le monitoring avancé des files Jenkins, de la fraîcheur Trivy, des tâches Pulp, de la santé Elasticsearch authentifiée, des traces Tempo et des métriques OTel Arcane reste à intégrer/qualifier. Les notifications externes, l'OIDC et les redémarrages automatiques sont désactivés ou non provisionnés.
