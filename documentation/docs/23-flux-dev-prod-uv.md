---
title: Flux Python avec uv — développement et production
sidebar_position: 3
---

import Tabs from '@theme/Tabs';
import TabItem from '@theme/TabItem';

# Python avec uv : Forgejo en développement, Bitbucket en production

## Deux environnements, deux dépôts

| | Développement / homelab | Production |
| --- | --- | --- |
| Forge Git | Forgejo, module `forgejo` | Bitbucket Data Center, module `core`, avec licence valide |
| Exemple d'URL | `http://forgejo.devforge.test/demo/projet-demo.git` | URL HTTPS du dépôt Bitbucket de production fournie par l'administrateur ; le nom local `bitbucket.devforge.test` n'est qu'un exemple |
| Identifiants | Compte et jeton Forgejo de développement | Compte de service et credential Bitbucket distincts, droits minimaux |
| Déclenchement | Job Jenkins Git et scrutation ou webhook Forgejo configuré | Job Jenkins Bitbucket ou Git, plugin et webhook propres à l'édition Bitbucket et à la version retenue |
| Déploiement | Tests sur le homelab | Promotion et déploiement via un mécanisme à configurer et qualifier |

Un même `Jenkinsfile` peut utiliser les commandes `uv` dans les deux environnements, mais **les URLs, comptes, jetons, secrets, hooks et instances Jenkins ne sont pas interchangeables**. Un jeton Forgejo ne permet pas de se connecter à Bitbucket. Ce projet ne synchronise pas automatiquement les deux forges et ne déploie pas automatiquement en production. Définir explicitement la méthode autorisée de transfert du code ou, de préférence, de promotion d'un artefact vérifié. Réaliser sauvegardes, sécurité, licence, certificats et qualification avant toute production.

Les fichiers Compose actuels utilisent le nom de projet `devforge` et des noms/ports partagés. Ne lance pas les deux environnements comme deux piles indépendantes dans le même contexte Docker sans concevoir et vérifier leur isolation ; privilégie des hôtes ou contextes réellement séparés, chacun avec son propre `.env`, ses volumes et ses sauvegardes.

## Démarrer le développement sans Bitbucket

Depuis le répertoire DevForge, après avoir configuré les noms locaux :

```powershell
.\devforge.ps1 init
.\devforge.ps1 up -Modules 'forgejo,ci,security,quality,docs-integrated' -Agent
```

La première configuration de l'agent nécessite d'abord la création du nœud `python-agent`, son secret Jenkins dans `.env` et le label `python` ; voir [Utiliser la stack, section 2](./22-utiliser-stack.md). `security`, `quality` et `-Agent` peuvent être omis si non nécessaires. La sélection `all` conserve Bitbucket et n'est pas le raccourci pour « Forgejo seulement ». Un module déjà démarré ne s'arrête pas parce qu'il est omis ; ne supprime pas ses volumes pour l'arrêter.

En production, prévoir une installation distincte avec Bitbucket Data Center autorisé et sélectionner `core` avec les modules nécessaires. **Dans la version actuelle, `core` associe Bitbucket et Pulp** : Pulp seul avec Forgejo n'est pas fourni comme module séparé. Il faut une adaptation qualifiée si l'on souhaite Pulp en développement sans Bitbucket ; n'interprète pas cette dépendance Compose comme une nécessité fonctionnelle de Pulp.

## Préparer le projet Python avec uv

L'agent Python DevForge révisé intègre `uv` ; il faut reconstruire puis recréer l'agent après la mise à jour des fichiers DevForge. Vérifier la version dans le conteneur :

```powershell
docker compose -f compose.edge.yaml -f compose.ci.yaml --profile agent build jenkins-agent-python
docker compose -f compose.edge.yaml -f compose.ci.yaml --profile agent up -d --no-deps --force-recreate jenkins-agent-python
docker exec devforge-jenkins-agent-python-1 uv --version
```

Cette recréation interrompt tout build utilisant l'agent. Le secret doit déjà être correct dans `.env`. L'image inclut une version explicite de uv ; pour une production reproductible, verrouille aussi les digests des images et vérifie leur origine.

Choisis où tu développes pour vérifier `uv`. Ce choix est partagé avec la section Pulp dans ce navigateur. Un terminal dans l’éditeur DevForge est **Linux**, même si l’hôte Docker est Windows.

<Tabs groupId="devforge-environnement" defaultValue="conteneur">

<TabItem value="conteneur" label="Éditeur DevForge (Linux)">

Dans [l’éditeur DevForge](http://localhost:8090), ouvre ton dépôt sous `/workspace`, puis clique sur l’icône **DevForge**. `uv` est inclus dans l’image : utilise les actions **Préparer les dépendances**, **Vérifier le code**, **Exécuter les tests** et **Construire le paquet**, sans saisir de commande. Pour un dossier neuf, choisis **Initialiser un projet** ; pour modifier ses dépendances, choisis **Ajouter une dépendance** ou **Retirer une dépendance**.
</TabItem>

<TabItem value="linux" label="Linux natif">

Dans un terminal Linux, installe `uv` si nécessaire en suivant les [instructions officielles](https://docs.astral.sh/uv/getting-started/installation/), puis ouvre ton dépôt et vérifie :

```bash
uv --version
```

</TabItem>

<TabItem value="windows" label="Windows (PowerShell)">

Dans PowerShell sur Windows, installe `uv` s’il est absent, après validation de ta politique réseau, puis rouvre PowerShell :

```powershell
winget install --id=astral-sh.uv -e
uv --version
```

</TabItem>

</Tabs>

L’agent Jenkins est un environnement distinct du poste ou de l’éditeur. Utilise une version uv compatible avec celle validée pour le projet, et configure les CA et index approuvés sans désactiver TLS.

Dans le dépôt de ton application, conserve `pyproject.toml` et `uv.lock` dans Git. Choisis l’environnement ci-dessus :

<Tabs groupId="devforge-environnement" defaultValue="conteneur">

<TabItem value="conteneur" label="Éditeur DevForge (Linux)">

Dans le panneau **DevForge**, ouvre ton projet puis utilise **Ajouter une dépendance** en sélectionnant le groupe **Développement** pour les outils nécessaires. Ensuite, clique **Vérifier le projet** puis **Construire le paquet**. Pour un dossier vide, **Initialiser un projet** crée une base avec pytest, pytest-cov et Ruff après confirmation. Chaque action affiche son résultat ; ouvre **Voir les détails** en cas d’échec. Ces actions ne publient pas de paquet.

</TabItem>

<TabItem value="linux" label="Linux natif">

Dans le terminal, à la racine du projet :

```bash
uv add --dev pytest pytest-cov ruff
uv lock
uv sync --locked --group dev
uv run --locked ruff check .
uv run --locked pytest --junitxml=pytest.xml --cov --cov-report=xml
uv build
```

</TabItem>

<TabItem value="windows" label="Windows (PowerShell)">

Dans PowerShell, à la racine du projet :

```powershell
uv add --dev pytest pytest-cov ruff
uv lock
uv sync --locked --group dev
uv run --locked ruff check .
uv run --locked pytest --junitxml=pytest.xml --cov --cov-report=xml
uv build
```

</TabItem>

</Tabs>

L’ajout ou le retrait de dépendances modifie `pyproject.toml` et `uv.lock` : fais-le dans une branche, relis le diff et committe les deux fichiers. `uv sync --locked` échoue si le verrou est absent ou incohérent ; il ne le régénère pas en CI. `uv build` crée `dist/` et utilise le backend de construction déclaré dans `pyproject.toml` ; qualifier aussi ses dépendances et l'accès au registre, car le verrou de projet seul ne garantit pas la reproductibilité complète du build. Voir [synchronisation uv](https://docs.astral.sh/uv/concepts/projects/sync/) et [installation uv](https://docs.astral.sh/uv/getting-started/installation/).

L'exemple DevForge contient maintenant `examples/calculatrice.py`, `tests/test_calculatrice.py`, `pyproject.toml`, `uv.lock` et `Jenkinsfile`. Pour essayer ce pipeline, copie ces fichiers à la **racine d'un dépôt témoin**, puis committe-les dans une branche. `requirements-dev.txt` est conservé comme ancien exemple pip et n'est plus lu par le Jenkinsfile uv. L'exemple contient aussi un `.gitignore` : si ton dépôt en a déjà un, fusionne les règles nécessaires au lieu de l'écraser. N'écrase pas les fichiers d'un projet existant sans les adapter.

## Jenkins : un pipeline uv, deux configurations Git

L'exemple `examples/Jenkinsfile` utilise le label `python`, `uv sync --locked --group dev`, Ruff, pytest et son rapport JUnit, Trivy et `uv build`. Les étapes SonarQube et publication Pulp ne sont pas automatiquement ajoutées. Trivy doit pouvoir obtenir sa base de vulnérabilités ; une vulnérabilité ou une indisponibilité du registre peut faire échouer le build. L'agent n'a pas accès au socket Docker.

1. Dans **Jenkins → Nouvel item → Pipeline**, choisis **Pipeline script from SCM → Git** et indique la branche ainsi que `Jenkinsfile` comme chemin.
2. Pour **développement**, utilise l'URL de ton dépôt Forgejo et un credential Jenkins de lecture créé avec le compte/jeton Forgejo. Le compte doit effectivement avoir accès au dépôt privé. Teste un premier build, puis configure éventuellement une scrutation ou un webhook Forgejo.
3. Pour **production**, crée un job et un credential distincts avec l'URL HTTPS du dépôt **Bitbucket Data Center**, le compte de service et la méthode d'authentification Bitbucket approuvés. Le plugin Bitbucket Branch Source de l'image est destiné à cette intégration ; pour un job Git simple, vérifier la compatibilité des credentials et utiliser l'URL de clonage Bitbucket fournie par l'instance. Configurer et tester séparément la découverte de branches, le webhook et le retour des statuts. Bitbucket Cloud est un autre produit ; ses URL et mécanismes doivent être adaptés.
4. Ne recopie pas un `.env`, des secrets ou un token d'un environnement à l'autre. Pour tester SonarQube, configure dans chaque Jenkins le serveur et son credential SonarQube correspondants. Voir [section 2.7](./22-utiliser-stack.md) ; l'exemple générique ne constitue pas un Quality Gate bloquant par défaut.

## Publications et exploitation

Pour construire un paquet Python, utiliser `uv build` après les vérifications, puis valider le contenu et l'empreinte avant promotion. Si Pulp est utilisé, configurer ses dépôts, distributions et comptes séparément dans chaque environnement ; n'utiliser l'URL de dépôt et les credentials de production que dans le job de publication autorisé. Le transfert entre Forgejo et Bitbucket, l'authentification SSO, les webhooks, la publication Pulp et le déploiement restent à configurer et tester.

Liens : [uv — intégration Docker](https://docs.astral.sh/uv/guides/integration/docker/), [Forgejo](https://forgejo.org/docs/v15.0/user/), [Jenkins Pipeline](https://www.jenkins.io/doc/book/pipeline/), [Bitbucket Data Center](https://confluence.atlassian.com/bitbucketserver/) et [Pulp Python](https://pulpproject.org/pulp_python/).
