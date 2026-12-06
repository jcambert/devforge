# v0.4.1 — candidate de stabilisation

- Répare la syntaxe PowerShell et la restauration des variables d'environnement absentes sous Windows.
- Ajoute la vérification de syntaxe globale, des tests Pester, PSScriptAnalyzer et un verrou npm.
- Ajoute un résultat agrégé à la CI ; l'artefact CI dépend de la réussite des contrôles existants. La qualification complète reste à effectuer : voir RAPPORT-0.4.1.md.
# v0.2.2 — candidate

- Dashboard Traefik via File Provider, auto-découverte exclue (DF-014).
- Démarrage prioritaire et healthcheck bloquant dans les deux CLI, contrôle indicatif des ports, commande doctor (DF-015 à DF-018).
- Agent Python opt-in, garde de secret et redémarrage borné (DF-019).
- Portail DevForge avec sondes HTTP et versions détectées, documentation intégrée dans all (DF-020).
- 26 plugins Jenkins directs et transitifs préinstallés après les CA, proxy Java simple, inventaire réel et verrou optionnel (DF-021).
- Interfaces Prometheus/Alloy/cAdvisor optionnelles derrière TLS et Basic Auth (DF-022).
- PowerShell et Python conservés, volumes historiques inchangés, deux nouveaux guides Docusaurus et illustrations.
- Tests locaux Python/Java et Node ; qualification Docker et PowerShell sur infrastructure réelle requise.

# v0.2.1

- CLI PowerShell 7.2+ sans dépendance Python sur l’hôte.
- CLI Python conservé.
- Documentation PowerShell et qualification CI dédiée.
- Aucun changement des services, images ou volumes.
- Qualification runtime toujours requise.

# Changelog

## 0.2.0 — candidate

- Compose modulaire et documentation autonome, CLI d'administration.
- Import de CA avant opérations réseau, gestion TLS cohérente, démarrage préalable de Traefik.
- Dépendances Mermaid explicites, génération de package-lock et inventaire/digests des images.
- ELK authentifié, logs Docker via Alloy, cAdvisor optionnel, tableau de bord Grafana.
- Migration additive des secrets, tests statiques et CI Docusaurus, guide de recette.
- Voir VALIDATION.md : aucune qualification d'intégration complète effectuée.

## 0.3.0 — Secrets management (candidate)
- OpenBao indépendant, Raft, politiques KV v2 et audit manuel.
- Migration sans écrasement (CAS), lecture de contrôle, retrait explicite des valeurs du `.env`.
- Démarrage avec injection en mémoire via PowerShell ou Python ; prévalidation adaptée.
- Exemple AppRole Jenkins, guide Docusaurus et illustration.
- Overlay HTTPS et lien portail optionnels, overlay Docker Secrets expérimental.

## 0.4.0

- Arcane 3.2.1, clé de chiffrement dans le mapping OpenBao, portail, DNS, CA et healthcheck.
- Blackbox, Alertmanager, Node Exporter (profil), PostgreSQL Exporters (overlay), règles et dashboards.
- Cibles configurables en PowerShell ou Python, documentation et diagramme SVG.
- Sécurité : aucune exposition directe des exporters, mises à jour/redémarrages Arcane désactivés.
- OIDC, OTLP/Tempo, métriques applicatives avancées, notification réelle et qualification Docker restent à faire.
