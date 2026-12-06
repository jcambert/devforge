# Qualification DevForge 0.4.0

Date de préparation : 2 décembre 2026. Base : archive v0.3.0 fournie dans la conversation. Conservation des volumes et des services historiques. 26 services dans le Compose principal, 1 OpenBao indépendant, 3 exporters PostgreSQL optionnels (30 déclarations distinctes au total, non simultanément actives par défaut).

## Exécuté

- 30 tests unittest (dont inventaire Java Jenkins, migration OpenBao simulée, cohérence YAML et modules, tests statiques monitoring) : 30 réussis.
- 3 tests HTTP Node du portail : 3 réussis.
- Test additionnel du générateur de cibles Python : domaine personnalisé, exclusion docs, activation coffre et TLS, retour aux valeurs par défaut.
- Contrôle des fichiers JSON, XML/SVG, syntaxe Python/Node, archive ZIP.

## Non exécuté

Docker, Compose et PowerShell ne sont pas présents sur la machine de génération. Aucun pull, build, démarrage de conteneur, test promtool/amtool, test réel d'Arcane, téléchargement des plugins Jenkins, exécution PowerShell ni compilation Docusaurus n'a été exécuté. Les tags choisis et options documentées nécessitent une recette réelle sur le réseau de l'entreprise. Le job CI monitoring-and-arcane est fourni mais non exécuté.

## Limites fonctionnelles et sécurité

- Arcane a accès au socket Docker en écriture ; restreindre à des administrateurs de confiance. Son répertoire de projets est séparé du dossier DevForge. Pas d'auto-update/auto-heal activé. OIDC à configurer et qualifier.
- OpenBao reste mono-nœud et manuel au déverrouillage. Les secrets transmis en variables d'environnement restent accessibles aux administrateurs Docker. Les secrets des trois exporters SQL optionnels nécessitent un provisionnement séparé.
- Blackbox distingue readiness, simple reachability et TCP, mais pas tous les états métiers. Les sondes TLS sont activées par script, utilisent le DNS interne et requièrent des CA valides. Une réponse HTTP 401/403 ne signifie pas une application saine. Les installations partielles doivent ajuster les cibles et les scrapes statiques selon leurs modules.
- Les dashboards sont fournis, non testés contre une vraie collecte. Les notifications externes ne partent pas avant configuration d'un receiver Alertmanager. Les métriques fines Jenkins/Trivy/Pulp/ELK, OIDC, OTLP/Tempo, Windows Exporter, rotation/PKI/sauvegardes OpenBao restent au backlog.
- Aucune mise en production avant recette complète, revue DSI et validation des sauvegardes/restaurations.

## Recette minimale sur Docker Desktop

1. Sauvegarder les données, puis initialiser sans modifier les secrets historiques.
2. Configurer CA, hosts, certificats TLS ; démarrer Traefik en premier via CLI.
3. Démarrer Arcane seul, valider son healthcheck et connexion initiale.
4. Activer les cibles correspondant aux modules installés ; vérifier Prometheus Targets et Grafana.
5. Tester une panne d'un service de recette non critique, observer alerte et résolution, vérifier le TLS.
6. Tester la migration OpenBao, les exporters facultatifs et les notifications configurées.
