---
title: Homologation et passage en production
sidebar_position: 21
---

# Homologation de DevForge

Ce dossier est une trame de qualification technique et de décision de sécurité, inspirée de la démarche ANSSI/DINUM. Il ne constitue ni une certification ni une décision d'homologation. L'autorité désignée par l'entreprise accepte les risques résiduels selon sa PSSI et les obligations applicables. La v0.4.0 est une candidate laboratoire, non homologuée.

```mermaid
flowchart LR
  A[Périmètre et criticité] --> B[Analyse des risques]
  B --> C[Architecture et durcissement]
  C --> D[Recette technique et sécurité]
  D --> E[Plan de traitement des écarts]
  E --> F{Décision DSI RSSI}
  F -->|Go| G[Exploitation et maintien]
  F -->|No Go| C
  G --> H[Revue et réhomologation]
```

## 1. Périmètre et gouvernance

Définir propriétaire du service, exploitants, RSSI, architecte, responsables données, métiers et autorité de décision. Recenser usages, utilisateurs, données et classification, dépendances externes, frontières réseau, lieux d'hébergement, licences et support. Définir criticité et disponibilité, RPO (perte de données tolérée), RTO (durée de reprise), rétention logs et exigences de confidentialité. Examiner risques supply-chain, vol de tokens, compromission d'agent, fuite de code ou données, socket Docker, indisponibilité du coffre, altération des artefacts, perte de sauvegardes. Une méthode comme EBIOS RM peut être retenue par le RSSI.

## 2. Architecture cible et décisions

![Architecture cible production](/img/production-target.svg)

Linux dédié maintenu plutôt qu'un poste Windows de développeur ; environnement préproduction représentatif, réseaux d'administration distincts, stockage sauvegardé, agents de build isolés et éphémères, accès VPN/filtrage et DNS entreprise. Les réseaux Compose actuels ne constituent pas une séparation forte entre workloads hostiles. Kubernetes ou cluster multi-nœuds ne sont pas obligatoires par principe : dimensionner selon RTO/RPO et support des produits. La HA doit être conçue et testée ; Compose mono-hôte et OpenBao mono-nœud ne la fournissent pas. Un exemple d'objectif à discuter, non contractuel : RPO 24 h et RTO 4 h pour une plateforme non critique ; choisir des valeurs plus strictes si nécessaire.

## 3. Matrice de traitement des écarts

P0 = exigence de passage en production ou dérogation formelle avec mesure compensatoire et date d'expiration. Les états sont ceux des fichiers livrés, pas des tests runtime.

| ID | Exigence P0 | État v0.4.0 | Preuve attendue |
|---|---|---|---|
| HOM-01 | Périmètre, données, analyse de risques | À définir | Dossier signé |
| HOM-02 | Linux maintenu, patching, capacité, restrictions Docker | Laboratoire | Inventaire, benchmark et baseline |
| HOM-03 | DNS, firewall, proxy, flux autorisés | Loopback et réseaux Compose | Matrice de flux testée |
| HOM-04 | TLS entrant et interne, rotation PKI | TLS terminaison Traefik | Tests chaîne, SAN et renouvellement |
| HOM-05 | Secrets hors fichiers/env autant que possible, moindre privilège | OpenBao optionnel, variables inspectables | Inventaire, tests de refus et rotation |
| HOM-06 | Coffre résilient et reprise | Raft mono-nœud, unseal manuel | Restauration et procédure quorum |
| HOM-07 | SSO MFA RBAC et comptes de secours | Keycloak non fédéré | Matrice de rôles et tests négatifs |
| HOM-08 | Restriction API Docker | Arcane socket RW, Traefik/Alloy socket sensible | Revue des permissions, accès admin isolé |
| HOM-09 | CI isolée, pas de secrets sur PR non fiables | Agent persistant | Test isolation et rotation credentials |
| HOM-10 | Versions, provenance, SBOM, signatures, vulnérabilités | Tags partiellement flottants | Digests, rapports signés, exceptions |
| HOM-11 | Artefacts immuables, promotion et politiques de dépôt | Pulp à configurer | Publication, contrôle intégrité et rollback |
| HOM-12 | Sauvegarde chiffrée et restauration | Manuel/documenté | Rapport de restauration chronométré |
| HOM-13 | Monitoring réel et alertes externes | Sondes partielles, receiver local | Incident injecté, notification reçue |
| HOM-14 | Journalisation, contrôle d'accès, rétention | Loki/ELK partiels | Événements de test, rétention validée |
| HOM-15 | Résilience, charge, PRA | Non qualifié | Tests de charge et perte hôte |
| HOM-16 | Licences et versions supportées | À vérifier | Approbation achats/éditeur |
| HOM-17 | CI de qualification complète | Jobs livrés, runtime non exécuté | Rapports CI sur release exacte |
| HOM-18 | Gestion des changements, rollback, patching | Partiel | Runbook et exercice rollback |
| HOM-19 | Revue indépendante/pentest adapté | Non réalisé | Rapport et corrections |
| HOM-20 | Décision d'homologation | Non acquise | PV signé et durée définie |

## 4. Durcissement concret

- Retirer les ports d'administration de toute interface non autorisée ; conserver le dashboard Traefik privé. Restreindre les routes à des utilisateurs autorisés, appliquer TLS backend ou mesures compensatoires approuvées. Désactiver accès anonymes, limiter les sorties réseau et protéger les fichiers de configuration.
- Traiter le socket Docker comme un accès administrateur : montage `:ro` ne rend pas les opérations API inoffensives. Isoler Arcane, évaluer proxy de socket à permissions minimales, séparer agents et contrôleur, interdire les conteneurs privilégiés hors justification. Tester les permissions réelles des comptes, y compris les routes de management.
- OpenBao : politique par service/projet, jetons courts, rotation coordonnée des mots de passe dans le service ET le coffre, procédure de déverrouillage et récupération, audit, authentification machine et admin non-root. Ne pas mettre root token ou fragments Shamir dans Git, CI ou `.env`. Éliminer ou justifier les variables Docker inspectables ; Docker Secrets sur Compose reste un montage de fichiers, pas un coffre chiffré. Prévoir TLS interne et stratégie de haute disponibilité/auto-unseal selon exigences.
- Jenkins : contrôleur sans builds, agents dédiés par niveau de confiance, permissions par dossier, revues de Jenkinsfile, clés SSH/tokens à portée minimale, interdiction d'injecter des credentials sur code non approuvé, validation des plugins et mises à jour. Pour OCI, builder dédié non privilégié si possible. Scanner images, code et dépendances ; générer SBOM, signer les artefacts et vérifier les signatures avant promotion.
- Figer tous les composants (images officielles ET bases des Dockerfiles, plugins Jenkins transitifs, lock npm, packages Python). Le générateur `lock-images` actuel produit un inventaire et des fichiers partiels à appliquer manuellement ; il ne garantit pas la couverture de toutes les nouvelles images Arcane/OpenBao/exporters. Compléter et vérifier les digests sur le registre approuvé. Ne pas pousser un lock contenant des secrets. Tester la reconstruction à partir de caches/miroirs approuvés.
- Vérifier les licences et fins de support de chaque image et plugin, notamment Bitbucket 9.4.0 et les tags flottants Pulp/Jenkins/Sonar. Ne pas confondre disponibilité d'un tag et support de sécurité. Documenter les exceptions CVE, propriétaire, justification et échéance.

## 5. Sauvegardes et PRA

| Composant | Éléments à protéger | Test de restauration |
|---|---|---|
| Bitbucket | Dépôts, home, DB PostgreSQL, configuration | Clone, commit, permissions |
| Jenkins | JENKINS_HOME, clés de chiffrement, plugins et jobs | Job et credential témoin |
| Pulp | DB, artefacts, clés et configuration cohérentes | Télécharger un artefact et vérifier hash |
| SonarQube / Keycloak | DB et configuration, clés et realms | Analyse et login |
| OpenBao | Snapshot Raft, config, fragments séparés | Unseal et lecture d'un secret témoin |
| Arcane | Volume de données et clé de chiffrement | Accès admin et inventaire |
| ELK | Snapshots Elasticsearch, configuration et clés Kibana | Recherche et dashboard |
| Grafana / Prometheus / Loki | Config, dashboards, données nécessaires selon rétention | Requête historique et alerte |
| DevForge | Compose, Dockerfiles, digests, lockfiles, PKI privée protégée | Rebuild sur hôte vierge |

Utiliser les outils éditeurs (pg_dump/restore ou sauvegarde physique cohérente, snapshots Elastic, snapshot Raft OpenBao). Ne pas copier à chaud des volumes de bases comme s'il s'agissait de sauvegardes cohérentes. Stockage chiffré, accès distincts, copie hors hôte et protection contre effacement, vérification d'intégrité et rotation. Tester sur réseau isolé ; ne jamais écraser l'instance active. Mesurer RPO/RTO effectivement obtenus, comparer aux objectifs signés. Les clés de récupération doivent être disponibles même si DevForge est hors service.

## 6. Plan de recette et preuves

Les statuts initiaux sont tous **À exécuter**. Conserver date, version/digests, environnement, exécutant, attendu/observé, preuve expurgée et ticket d'écart. Aucun secret dans les rapports.

| Test | Scénario | Critère de réussite |
|---|---|---|
| REC-01 | Hôte vierge avec proxy et CA entreprise | Tous pulls et builds réussissent sans bypass TLS |
| REC-02 | Compose complet et modules séparés | Traefik healthy, services attendus disponibles, init ELK exit 0 |
| REC-03 | DNS/TLS de chaque URL | Certificat valide, SAN correct, redirection et refus des accès interdits |
| REC-04 | Bitbucket | Clone/push, PR protégée, webhook, build status |
| REC-05 | Jenkins Python | Agent online, plugins actifs, pipeline succès et échec contrôlé |
| REC-06 | Sonar/Trivy | Quality Gate bloquant, CVE de fixture détectée, SBOM |
| REC-07 | Pulp | Upload, téléchargement, hash et installation, accès interdit refusé |
| REC-08 | Keycloak/SSO | MFA, rôle autorisé, rôle interdit, révocation, compte de secours |
| REC-09 | OpenBao | Migration, refus conflit, refus ACL, expiration token, unseal, snapshot/restauration |
| REC-10 | Arcane et API Docker | Admin autorisé, non-admin refusé, pas d'auto-update |
| REC-11 | Monitoring | Cibles correctes, arrêt docs de recette, alerte reçue, résolution, TLS expiration simulée |
| REC-12 | ELK/Loki | Log témoin recherché, accès, rétention et données sensibles filtrées |
| REC-13 | Sauvegardes | Reconstruction isolée, intégrité, RPO/RTO mesurés |
| REC-14 | Charge | Charge représentative, latence, files CI, RAM/disque, pas d'OOM selon seuils convenus |
| REC-15 | Défaillance hôte/réseau | Reprise selon objectifs, procédure opérateur documentée |
| REC-16 | Mise à jour/rollback | Migration supportée, rollback testé y compris données |
| REC-17 | Sécurité | Scan images et dépendances, revue réseau/RBAC, pentest adapté, exceptions approuvées |
| REC-18 | Documentation | Build Docusaurus et parcours exécuté par une autre personne |

### Collecter des preuves techniques sans divulguer les secrets

```powershell
docker version
docker compose version
docker ps -a --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
docker stats --no-stream
.\devforge.ps1 doctor -Modules all -Tls -Corporate
.\devforge.ps1 smoke -Modules all -Tls -Corporate
docker exec devforge-prometheus-1 promtool check config /etc/prometheus/prometheus.yml
docker exec devforge-alertmanager-1 amtool check-config /etc/alertmanager/alertmanager.yml
```

Les commandes CLI nécessitent des secrets disponibles ; après nettoyage utiliser le coffre pour les démarrages et les diagnostics ciblés Docker. Ne pas joindre `docker inspect` complet, `docker compose config` non expurgé ou `.env`. Lancer la CI `.github/workflows/qualify.yml` sur des runners approuvés et compléter les jobs end-to-end manquants. Les tests existants ne sont pas une preuve de bon fonctionnement de tous les conteneurs.

## 7. Critères Go / No-Go

Go uniquement si la recette est signée, les risques et les écarts P0 traités ou explicitement dérogés par l'autorité compétente, les licences validées, les sauvegardes restaurées, les seuils de charge et de disponibilité respectés, les alertes reçues, les responsabilités et l'astreinte définies, le rollback documenté et testé. Aucune vulnérabilité critique non traitée ou non acceptée formellement. Pas de Go sur la seule base de tests statiques.

Dossier de décision : périmètre et version, diagrammes et matrice des flux, analyse de risques, mesures de sécurité, inventaire/SBOM, preuves de recette, rapports d'audit, PRA/PCA, contrats de support, plan de traitement et dérogations, avis RSSI, décision du responsable habilité, durée et conditions de réexamen. Revoir après incident majeur, changement de périmètre, mise à niveau structurante ou échéance de la décision.

## 8. Maintien en conditions opérationnelles et de sécurité

Nommer responsables par brique, suivre les avis éditeurs et CVE, réviser les droits, tester les sauvegardes périodiquement, renouveler certificats et secrets, contrôler la capacité et la rétention, tenir un registre des changements et incidents. Définir des fréquences avec la DSI, par exemple surveillance quotidienne, revue des vulnérabilités hebdomadaire, restauration trimestrielle et exercice PRA annuel selon criticité. Maintenir une supervision externe au stack (une panne de DevForge ne doit pas rendre toutes les alertes muettes).

## Références officielles

- [ANSSI — Homologation de sécurité](https://cyber.gouv.fr/securisation/homologation-de-securite/)
- [Docker — CA certificates](https://docs.docker.com/engine/network/ca-certs/)
- [Atlassian — fin de vie Data Center et licence hybride](https://www.atlassian.com/licensing/data-center-end-of-life)
- [Bitbucket 9.4 — plateformes supportées](https://confluence.atlassian.com/bitbucketserver094/supported-platforms-1489803095.html)
- [OpenBao — documentation](https://openbao.org/docs/)
- [Jenkins — sécurité](https://www.jenkins.io/doc/book/security/)

La décision d'homologation appartient à l'entreprise. Aucun audit indépendant, test Docker réel ou décision de production n'est fourni par cette révision documentaire.
