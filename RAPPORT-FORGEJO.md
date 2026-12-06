# DevForge — intégration Forgejo, candidate

Base : archive DevForge v0.4.1 candidate. Cette révision ajoute le module optionnel `forgejo`, PostgreSQL dédié et volumes distincts, un lien portail conditionnel et une page expliquant le parcours de développement et la préparation de production. Bitbucket reste présent dans le module `core` et dans `all`. Aucune migration des données Bitbucket n'est effectuée.

## Vérifications effectuées le 3 décembre 2026

- Parseur PowerShell : tous les scripts analysés sans erreur ; test CLI existant réussi, avec contrôle de la sélection Forgejo sans core.
- 31 tests unittest Python réussis, 2 tests Pester réussis, 4 tests HTTP Node du portail réussis.
- Configuration Compose du module Forgejo acceptée ; compilation Docusaurus réussie avec le nouveau guide.
- Instance Docker isolée : PostgreSQL sain, page d'installation de Forgejo 15.0.12 accessible ; installation par formulaire, création d'un administrateur fictif et d'un dépôt privé via API HTTP 201. Les conteneurs et volumes de test ont été supprimés.
- Le workflow CI a été enrichi d'un test Forgejo ; son exécution sur GitHub Actions n'a pas été vérifiée.

## Limites

Le test isolé n'a pas qualifié l'intégration complète Forgejo/Jenkins, l'authentification fédérée, les webhooks, la migration Bitbucket, les sauvegardes/restaurations, ni une configuration TLS d'entreprise. Le guide indique les étapes restant à configurer. Les tests précédents de la v0.4.1 ne valent pas une homologation de l'ensemble de la pile. L'image Forgejo est une version LTS fixée par tag mais pas par digest ; vérifier les mises à jour et qualifier les images avant usage.

Forgejo exige l'initialisation par un administrateur : le formulaire préremplit notamment la connexion à la base. Ne pas exposer l'installation à des tiers avant sa configuration. Le port SSH n'est pas publié. L'authentification Forgejo par en-têtes de proxy est désactivée. L'ensemble reste une candidate locale et ne doit pas être considéré comme prêt pour la production sans qualification appropriée.

Documentation officielle : https://forgejo.org/docs/v15.0/admin/installation/docker/ et https://forgejo.org/releases/.
