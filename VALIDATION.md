# DevForge — rapport de validation historique et v0.2.2

Statut : candidate de qualification, non homologuée. Audit réalisé à partir de l'archive v0.1.0 fournie dans la conversation.

## Corrections

| ID | Défaut initial | Remédiation |
|---|---|---|
| DF-001 | Interpolation globale des secrets pour docs | Compose docs autonome et modules séparés |
| DF-002 | Contexte de build incorrect | Contexte racine partout |
| DF-003 | Répertoire CA absent | Installateur commun, mkdir, détection système |
| DF-004 | apk avant confiance | Node Debian complet, aucun téléchargement avant CA |
| DF-005 | Mermaid ELK absent | Dépendance directe 0.1.9 |
| DF-006 | Versions flottantes | Candidats explicites + générateurs de lock npm/digests ; locks non résolus ici |
| DF-007 | Pas de recette | Tests statiques, CLI preflight/smoke, pipeline CI docs, recette manuelle |
| DF-008 | TLS incohérent | Mode central CLI, override complet, redirection, paramètres publics |
| DF-009 | Traefik dépendant du build global | CLI le démarre en premier, healthcheck /ping |
| DF-010 | ELK sans authentification | Sécurité activée, init ponctuel, identités dédiées |
| DF-011 | Logs Docker via chemin Linux non portable | Alloy API Docker vers Loki ; ELK ingestion JSON distincte |
| DF-012 | Prérequis SonarQube | Ulimits, guide paramètres noyau |
| DF-013 | Migration secrets absente | Initialisation additive, volumes conservés |

## Limites et risques résiduels

- Docker CLI/Engine absent ; impossible de construire ou démarrer les images, de vérifier la fusion par le vrai Compose, les utilisateurs des images, les healthchecks ou la licence Bitbucket. Les contrôles Python ne sont pas une preuve de compatibilité réelle.
- Registre npm inaccessible depuis cet environnement ; compilation réelle Docusaurus non exécutée, package-lock.json à générer sur le réseau cible. Les digests ne sont pas inventés.
- CA des services effectuant des connexions externes supplémentaires, proxy Java applicatif, compatibilité Pulp/FUSE et cAdvisor, plugins Jenkins/Sonar/Pulp à valider. Les images historiques peuvent avoir des CVE ; aucune certification de sécurité.
- ELK interne HTTP authentifié, pas de TLS interservices ; accès au socket Docker pour Traefik/Alloy, cAdvisor privilégié en option. SSO Keycloak par service non automatisé. Secrets en .env pour laboratoire. Les sauvegardes/restaurations ne sont pas automatisées. Pas de haute disponibilité.
- Pas de duplication automatique Loki/ELK : Logstash reçoit les journaux applicatifs explicitement. Les probes couvrent les routes HTTP, pas tous les scénarios fonctionnels.
- L'ancien .env est préservé y compris ses tags ; revoir ceux-ci avant déploiement. Une mise à jour des images sur volumes existants nécessite validation éditeur et sauvegarde. Aucun changement de données effectué ici.

## Références techniques

- https://doc.traefik.io/traefik/migrate/v3/ (compatibilité API Docker)
- https://pulpproject.org/pulp-oci-images/docs/admin/tutorials/quickstart/ (image all-in-one)
- https://docs.sonarsource.com/sonarqube-community-build/server-installation/pre-installation/linux (prérequis)
- https://github.com/facebook/docusaurus/issues/11430 (Mermaid ELK)
- https://grafana.com/docs/loki/latest/send-data/alloy/ (collecte Docker)

## Résultats effectivement exécutés

- 11 tests unitaires statiques Python : réussis (YAML, chemins, modules, TLS, ordre CA, npm, ELK, migration, sélection CLI, absence de secrets).
- Syntaxe Python (`py_compile`), shell POSIX (`sh -n`), Bash (`bash -n`), JS Docusaurus (`node --check`), parsing JSON et XML/SVG : contrôlés.
- Docker Compose réel, builds, intégration réseau et npm : non exécutés.


## Addendum v0.2.1

- Nouveau CLI PowerShell 7.2+ indépendant de Python ; tous les scripts Python historiques sont conservés sans changement.
- Aucun fichier Compose, Dockerfile, image ou nom de volume modifié dans cette version.
- Les 11 tests statiques Python ont été réexécutés avec succès. Ils ne valident pas le code PowerShell.
- PowerShell et Docker sont absents de l’environnement de génération : ni parsing PowerShell par le moteur réel, ni exécution du CLI ou des builds n’ont pu être réalisés. Le test `tests/Test-DevForge.ps1` et un job CI Windows/Linux sont livrés mais non exécutés ici.
- Différence de confiance : les sondes PowerShell utilisent le magasin système du poste, sans import automatique de CA ; les sondes Python chargent aussi les CA du dossier. Les SAN sont contrôlés par le CLI PowerShell si l’API .NET est disponible, sinon manuellement. Tous les risques résiduels v0.2.0 restent applicables.


## Addendum v0.2.2

| ID | Correction ou ajout |
|---|---|
| DF-014 | Dashboard File Provider et `traefik.enable=false` ; ne prétend pas résoudre toutes les erreurs réseau Docker |
| DF-015–018 | Priorité Traefik, `--wait` et `/ping`, contrôle local heuristique des ports, diagnostic état/exit/OOM/health |
| DF-019 | Agent opt-in dans le CLI, secret absent => sortie 0 si profil forcé, retries bornés |
| DF-020 | Portail Node sans dépendances npm et sondes internes ; versions seulement lorsque disponibles ; docs dans all |
| DF-021 | 26 plugins Jenkins directs, installés après CA ; dépendances résolues et contrôlées au build, inventaire/lock exportables |
| DF-022 | Override monitoring UI opt-in HTTPS Basic Auth, fichier htpasswd privé |

**Exécuté réellement :** suite Python de 17 tests incluant un test Java 21 sur archives synthétiques (inventaire, verrou exact, plugin absent), deux tests HTTP Node du portail, analyse YAML, JSON, SVG, syntaxe JS et shell. Voir `tests/RESULTATS.txt` pour la sortie réelle. Les tests synthétiques ne démontrent pas la compatibilité de plugins téléchargés.

**Non exécuté :** Docker/Compose (absents), PowerShell (absent), construction des images, récupération des plugins et vérification de leur activation, CI, authentification réelle monitoring, Docusaurus (le registre npm échoue avec EAI_AGAIN ici). Les 26 noms sont déclarés mais les versions transitives n'ont pas été résolues. Le lock Jenkins est à exporter après un vrai build réussi ; idem lock npm et digests. `Check-Ports` est un contrôle indicatif des ports TCP, ne détecte pas toutes les réservations Windows, et est ignoré sur daemon distant. L'ajout d'un SAN portal est nécessaire si le certificat serveur n'est pas wildcard. Le portail montre des réponses internes, pas une preuve de disponibilité fonctionnelle ni de TLS depuis le navigateur. Les interfaces de monitoring optionnelles sont privées par défaut et doivent être testées avec/sans credentials avant usage. Proxy authentifié complexe et SSO global non configurés. L'assistant Jenkins reste actif, aucun compte ni secret réel injecté. Les sauvegardes et la validation CVE restent à réaliser. Le tag Jenkins LTS peut changer ; épingler le core compatible et son digest avant recette. Aucun changement de volumes ni de données exécuté ici.

Les limites historiques ci-dessus continuent de s'appliquer sauf correction explicitement décrite. Références supplémentaires : https://github.com/jenkinsci/docker et https://github.com/jenkinsci/plugin-installation-manager-tool.
