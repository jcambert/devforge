---
title: Forgejo, Bitbucket et Jenkins
sidebar_position: 5
---

# Sources et CI/CD

![Pipeline](/img/pipeline.svg)

## Forgejo en développement et Bitbucket en production

[Procédure distincte par environnement et uv](./23-flux-dev-prod-uv.md). Forgejo en développement utilise ses propres comptes et son URL ; Bitbucket Data Center en production utilise une licence, des comptes et une instance distincts. Aucune synchronisation automatique entre les deux dépôts n'est configurée.

## Bitbucket Data Center en production

Forgejo est une alternative libre disponible via le module `forgejo` ; voir [Utiliser la stack](./22-utiliser-stack.md). Licence Data Center valide requise pour Bitbucket. Terminer l'assistant avec PostgreSQL dédié et URL publique. Créer un projet, un dépôt, des permissions, une branche protégée et une règle de revue. Vérifier clone/push HTTP ou SSH. La recherche de code peut nécessiter OpenSearch selon version ; non fourni. Pour un client sans licence, Bitbucket Cloud est une option externe, non incluse.

## Jenkins

```bash
docker compose exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Les plugins sont désormais préinstallés au build de Jenkins (voir [Préinstallation des plugins](./15-jenkins-plugins.md)). Terminer l’assistant sans réinstaller les suggestions inutiles. Configurer Jenkins URL publique, créer des credentials Git et Sonar, un pipeline multibranche, et le mécanisme de déclenchement adapté : scrutation ou webhook Forgejo en développement ; webhook Bitbucket avec le plugin approprié en production. Vérifier séparément le retour du statut de build, non activé automatiquement. Désactiver les exécuteurs du contrôleur après disponibilité de l'agent.

Créer un nœud permanent `python-agent`, label `python`, répertoire `/home/jenkins/agent`, connexion inbound WebSocket. Reporter le secret dans `.env` sans l'exposer puis :

```bash
./devforge.ps1 up -Modules 'ci,security' -Agent -Tls -Corporate
```

Adapter -Tls et -Corporate au mode utilisé pour le reste de la stack. Vérifier que le nœud est online. Utiliser un environnement virtuel par build et des dépendances verrouillées. L'agent ne dispose pas du socket Docker : les builds OCI nécessitent un builder isolé supplémentaire.

Le fichier `examples/Jenkinsfile` est un exemple de pipeline Python avec uv, `pyproject.toml` et `uv.lock` ; il exige l'agent mis à jour avec uv. Voir [Flux dev/prod et uv](./23-flux-dev-prod-uv.md). Adapter les identifiants, les fichiers de dépendances et la politique de vulnérabilités avant usage. La publication Pulp est une étape distincte à configurer.
