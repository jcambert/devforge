# DevForge v0.4.1 — rapport de stabilisation

Date : 2 décembre 2026. Statut : **candidat non qualifié pour la production**. La réussite des contrôles ci-dessous ne démontre pas le bon fonctionnement de l'ensemble de la pile.

## Origine et modifications

Archive source `DevForge-v0.4.0-docs-r1.zip`, SHA-256 `321820f895f9b573f650c3cd8773e69bd584105cb382556c17424d340ad85361`.

- Deux apostrophes typographiques provoquaient des erreurs du parseur dans `devforge.ps1` et `scripts/Protect-Secrets.ps1` : chaînes corrigées.
- La restauration d'une variable d'environnement initialement absente conservait une variable vide sur le Windows testé : elle est désormais supprimée ; les valeurs préexistantes sont restaurées.
- Ajout d'un verrou npm pour la documentation, d'un contrôle de syntaxe de tous les scripts, de deux tests Pester et d'un contrôle PSScriptAnalyzer des erreurs. Le changelog précise le statut de candidat.
- CI GitHub Actions : les jobs existants sont conservés et complétés par les contrôles PowerShell et un résultat agrégé. Le job qui produit l'artefact de CI dépend de la réussite de tous les jobs ; il archive le commit testé. Les constructions documentaires utilisent le verrou livré.

## Résultats effectivement obtenus

- Parseur PowerShell officiel : tous les scripts du projet analysés sans erreur après correction. Avant correction, les deux fichiers mentionnés échouaient.
- Test PowerShell existant : réussi sous Windows ; initialisation, conservation de valeurs, idempotence, sélection des modules, TLS et restauration de variable avec Docker simulé.
- Pester 5.7.1 : 2 tests réussis sous Windows. PSScriptAnalyzer 1.24.0 : aucune erreur ; les avertissements et recommandations ne constituent pas ici un critère de réussite.
- Python 3.12 : 30 tests unittest réussis. Une première exécution a échoué parce que la vérification exige l'absence de `.env` et qu'un contrôle précédent l'avait créé ; après suppression du fichier temporaire, les 30 passent.
- Portail : 3 tests Node HTTP réussis avec accès local aux ports.
- Docker Compose : `config -q` réussi pour docs, all et chaque module sélectionnable individuellement avec les paramètres par défaut ; `compose.secrets.yaml` et la combinaison complète avec les overlays corporate et TLS ont aussi été acceptés. Ces vérifications n'exécutent pas les services.
- Tests statiques existants : analyse YAML avec prise en charge de `!reset`, équivalence des modules, chemins Dockerfile du fichier complet, dépendances et certains contrôles de configuration, des certificats et des plugins Jenkins. Ils ne constituent pas un audit de sécurité ni une qualification de toutes les combinaisons.
- Image documentaire : construction Docker réussie avec Node 22 et nginx ; réponse HTTP interne réussie, puis réponse HTTP 200 depuis Windows sur un port local attribué automatiquement. Une première requête hôte a échoué avec une réponse interrompue ; une seconde exécution isolée a réussi. Le conteneur temporaire a été arrêté.
- Documentation : `npm ci` puis `npm run build` réussis sur Windows avec Node 26.4.0 et npm 11.17.0. Une première tentative npm a échoué sur la résolution DNS dans l'environnement restreint ; la reprise avec accès réseau a réussi. Le paquet documentaire conserve sa version interne 0.4.0.

## Limites et critères restant ouverts

- La CI modifiée n'a pas été exécutée sur GitHub Actions. Un job agrégé ne peut pas imposer à lui seul la protection d'une branche ni bloquer une publication effectuée en dehors de ce workflow : configurer `qualification-result` comme contrôle obligatoire et faire dépendre tout processus de publication de ce résultat. L'artefact CI reste un candidat, pas une homologation de production.
- La CI existante ne couvre pas encore intégralement tous les services et toutes les combinaisons, ni une recette complète de première installation Windows 11 sans Python, ni l'ensemble des scénarios TLS et CA d'entreprise. Il faut ajouter ces recettes et les rendre obligatoires avant toute publication de production.
- Installation effective des plugins Jenkins, tous les builds d'images, démarrage de l'ensemble des services, routage HTTPS et confiance CA d'entreprise, initialisation OpenBao, alertes et non-régression de bout en bout : non démontrés localement. Les tests statiques et les jobs CI prévus ne remplacent pas leurs résultats d'exécution.
- Les images restent référencées par tags ; le verrouillage et la qualification des images effectives restent nécessaires pour une livraison reproductible.

Ne pas déployer cette candidate en production avant réussite documentée des contrôles manquants et revue des résultats CI.
