# AGENTS.md — DevForge

Ce fichier s'adresse aux assistants qui travaillent sur DevForge. Il décrit les préférences et conventions du projet ainsi que des points de départ vérifiés. Relire l'état réel du projet et de la machine avant d'agir : les versions, services et configurations peuvent avoir changé.

## Objectif et manière de travailler

- DevForge est un homelab DevSecOps modulaire pour développer, tester, sécuriser et préparer la livraison d'applications, notamment Python. L'utilisateur attend du travail concret, des résultats qui fonctionnent et un compte rendu honnête ; ne pas s'arrêter à une proposition quand la réalisation est demandée et possible.
- Expliquer en français, avec des termes accessibles à une personne qui découvre les outils. Une procédure doit dire **où** agir : Windows/PowerShell, navigateur, conteneur, agent Jenkins ou serveur ; préciser les prérequis, chemins, commandes, résultat attendu et solutions aux erreurs probables.
- Ne pas supposer qu'un service, une intégration ou un lien existe parce qu'il est dans un schéma ou une documentation historique. Vérifier la configuration et l'état effectifs. Signaler les hypothèses, les écarts et les tests non exécutés.
- Le projet est un homelab et peut évoluer ; l'utilisateur a accepté de faire évoluer ou casser un pipeline pour adopter `uv`. Cela n'autorise pas à détruire des données, écraser ses modifications ou exposer ses secrets.
- Ne pas inventer d'état de validation. Une configuration syntaxiquement valide ou un conteneur `running` ne prouve pas qu'un service ou un parcours complet fonctionne. La qualification de production exige des tests adaptés et leurs preuves.

## Répertoire et livrables

- Le projet installé est `E:\projets\Informatique\Personnel\DevForge\DevForge`. Pour un autre poste ou une copie, utiliser sa racine effective et ne pas supposer que ce chemin existe.
- Créer et conserver les documents destinés à ce projet dans cette racine ou un sous-dossier pertinent. Le site de documentation vit dans `documentation/docs` ; utiliser `livrables` pour les documents, archives et rapports qui n'ont pas leur place dans le site.
- Ne pas livrer uniquement une copie temporaire extérieure au projet. Avant de modifier un fichier existant, lire son contenu, vérifier l'état Git si possible, préserver les changements de l'utilisateur et éviter les écrasements concurrents.
- Ne pas traiter des rapports datés, anciennes archives ou le README historique comme des preuves actuelles. Ils peuvent refléter une version ou un état antérieur ; comparer avec les fichiers et services effectifs.

## Environnements et forges

- **Développement / homelab : Forgejo**, module optionnel `forgejo`. **Production envisagée : Bitbucket Data Center**, module `core`, avec licence et infrastructure à qualifier. Bitbucket Cloud est un autre produit ; ne pas lui attribuer automatiquement la configuration Data Center.
- Les environnements, dépôts, URLs, credentials, webhooks, Jenkins et secrets sont distincts. Aucune synchronisation Forgejo → Bitbucket ni promotion ou déploiement n'est configuré automatiquement. Ne pas les prétendre opérationnels sans test.
- Le CLI `devforge.ps1` ajoute `edge` automatiquement aux modules de la pile. `all` sélectionne les modules historiques, y compris `core` / Bitbucket et `docs-integrated`, mais **pas** le module optionnel `forgejo`. `docs` est autonome et doit être sélectionné seul. Les modules non sélectionnés ne sont pas forcément arrêtés.
- `core` regroupe actuellement Bitbucket, sa base et Pulp. Ne pas faire croire que le CLI expose déjà Pulp comme module indépendant ou que l'utilisation de Forgejo nécessite Bitbucket. Des contournements Compose ciblés doivent être compris et validés avant d'être recommandés.
- `-Agent` nécessite les modules `ci` et `security` ainsi qu'un nœud Jenkins et son secret. `-HostMetrics` et `-MonitoringUI` sont optionnels et ont leurs propres prérequis ; conserver les mêmes options et fichiers Compose lors du diagnostic.
- Les fichiers Compose utilisent des noms de projet, réseaux, ports et volumes partagés. Ne pas présumer que `docker compose -p` isole tout : par exemple, le réseau `devforge-edge` est nommé explicitement. Les environnements dev et prod demandent une isolation réellement conçue et vérifiée.

## Carte du projet

| Emplacement | Rôle |
| --- | --- |
| `devforge.ps1` | CLI principal PowerShell 7.2+ pour initialiser, sélectionner les modules, vérifier et démarrer. |
| `scripts/devforge.py`, `scripts/smoke.py` | CLI Python alternatif et contrôles HTTP ; préserver la cohérence avec PowerShell lors d'un changement partagé. |
| `compose.*.yaml`, `compose.yaml` | Fichiers modulaires, overlays et définition historique complète. Vérifier quelles combinaisons le CLI utilise. |
| `compose.forgejo.yaml` | Forgejo, PostgreSQL et volumes dédiés ; le portail reçoit son option Forgejo par fusion Compose. |
| `agent/Dockerfile`, `agent/start.sh` | Image et amorçage de l'agent Jenkins Python ; `uv` est installé dans l'image, pas automatiquement sur Windows. |
| `examples/` | Exemple Python, `pyproject.toml`, `uv.lock`, tests et `Jenkinsfile` utilisant uv. Ce dossier local n'est pas le dépôt Forgejo. |
| `images/`, `jenkins/`, `portal/` | Images personnalisées, configuration/plugins Jenkins et portail Node. |
| `documentation/` | Site Docusaurus. Guides pratiques `docs/22-utiliser-stack.md` et `docs/23-flux-dev-prod-uv.md`. |
| `openbao/`, `secrets.ps1` | Configuration et outils du coffre ; le coffre est indépendant de la sélection habituelle. |
| `tests/`, `.github/workflows/qualify.yml` | Tests et workflow de qualification. Leur présence ne prouve pas une exécution réussie. |
| `monitoring/`, `prometheus/`, `grafana/`, `alloy/`, `elastic/`, `logstash/` | Configuration de l'observabilité et des journaux. |

## Python, uv et Jenkins

- Utiliser `uv` pour les projets Python. Conserver `pyproject.toml` et `uv.lock` dans le dépôt concerné ; utiliser `uv sync --locked --group dev` et `uv run --locked` pour la CI lorsque le projet est configuré pour cela. Ne pas confondre le verrou du projet et la qualification complète des dépendances du backend de build.
- `examples/requirements-dev.txt` correspond à l'ancien exemple pip ; le `examples/Jenkinsfile` actuel utilise `uv`. Ne pas affirmer qu'un dépôt Forgejo a été mis à jour parce que les fichiers locaux `examples/` ont changé.
- L'exemple utilise l'agent portant le label `python`, Ruff, pytest/coverage, Trivy et `uv build`. SonarQube, Quality Gate bloquant, publication Pulp, webhooks et déploiement nécessitent une configuration et des tests supplémentaires. Un succès isolé de l'exemple ne prouve pas la réussite d'un job réel.
- Après modification de `agent/Dockerfile`, reconstruire et recréer seulement l'agent si cette action entre dans la demande ; cela interrompt les builds qui l'utilisent. Vérifier qu'il se reconnecte et que `uv --version` répond. Ne pas modifier automatiquement les jobs ou dépôts de l'utilisateur.

## Réseau et documentation

- Par défaut, la documentation autonome est accessible sur `http://localhost:3000` avec `-Modules docs`. La documentation intégrée utilise le module `docs-integrated` mais le nom d'hôte `docs.devforge.test` ; Forgejo utilise `forgejo.devforge.test` si `DOMAIN` est resté à sa valeur par défaut.
- Les noms et les ports dépendent de la configuration réelle. En cas d'échec, distinguer la résolution Windows (`hosts`/DNS), l'état du conteneur, le routage Traefik, la réponse HTTP et le TLS. Un `502` n'identifie pas à lui seul la cause. Ne pas modifier le fichier `hosts`, les certificats ou le réseau sans vérifier le contexte et les droits.
- Après une modification de `documentation/docs`, vérifier la compilation Docusaurus et, si la publication locale est demandée, reconstruire et redémarrer **le seul service documentaire**, puis vérifier l'URL et le contenu. Préciser si l'image ou le site servi n'a pas été mis à jour.
- Pour une procédure destinée aux débutants, préciser si un environnement virtuel et les commandes Pulp sont sur Windows, sur une machine d'administration ou dans un agent Jenkins. Les données Pulp restent sur son serveur et ses volumes.

## Sécurité et données persistantes

- Préserver `.env`, les volumes, bases, clés, certificats, dépôts et modifications locales. Ne jamais afficher ou copier leurs secrets dans les journaux, captures, fichiers livrables, messages ou rapports. Ne pas publier `docker inspect` complet ni `docker compose config` non expurgé.
- Ne pas supprimer de volumes, utiliser `down -v`, `--remove-orphans`, réinitialiser une base ou révoquer des accès comme simple dépannage. Déterminer le périmètre et les conséquences ; obtenir l'accord requis pour toute opération destructive ou durable sur des données.
- Un mot de passe modifié dans `.env` ne modifie pas automatiquement un compte PostgreSQL déjà initialisé dans un volume. Diagnostiquer la valeur et l'authentification réseau sans afficher les secrets ; une connexion locale `trust` ne prouve pas l'authentification entre conteneurs. Une modification de compte doit être ciblée, justifiée et vérifiée.
- Avant une migration de base ou une mise à niveau potentiellement irréversible, déterminer la version d'origine et le chemin de mise à jour compatible, préparer une sauvegarde et obtenir l'accord nécessaire. Une sauvegarde lisible n'est pas une restauration testée. Les tags d'images flottants peuvent changer entre deux builds.
- Les CA et le proxy d'entreprise doivent être pris en compte sans désactiver la validation TLS. Ne jamais transférer de secrets dev en production par défaut.

## Vérifications selon le changement

Exécuter les contrôles pertinents, depuis la racine adaptée au test, et signaler précisément les échecs et limites :

```powershell
.\scripts\Test-PowerShellSyntax.ps1
.\tests\Test-DevForge.ps1
Invoke-Pester -Path .\tests\Qualification.Tests.ps1 -CI
Invoke-ScriptAnalyzer -Path . -Recurse -Severity Error -EnableExit
python -m unittest discover -s tests -v
node --test portal/test.mjs
```

- Pester, PSScriptAnalyzer, Python, Node, Docker et le réseau ne sont pas nécessairement disponibles. Ne pas les déclarer réussis sans exécution ; la CLI principale ne nécessite pas Python sur Windows.
- Les tests Python historiques comprennent un contrôle qui exige l'absence de `.env`. Ne pas supprimer ou renommer le `.env` réel de l'utilisateur pour faire passer les tests : utiliser une copie de test isolée, sans secrets ni données, et expliquer la méthode.
- Pour Compose, préférer `config -q` avec les modules pertinents et des valeurs de test ; cela ne vérifie pas le démarrage. Pour le runtime, isoler les ressources, éviter les noms/réseaux/ports en conflit et ne nettoyer que les ressources de test identifiées. Ne pas arrêter les autres projets.
- Pour les images et le pipeline uv : vérifier le build, le verrou, les tests, les artefacts et, si disponible, le scan. Un échec ou une règle Trivy ignorée doit être rapporté. La CI `.github/workflows/qualify.yml` est une configuration de qualification ; les protections et publications externes dépendent aussi de leur configuration effective.

## Contexte à revalider

- La branche demandée pour ajouter l'exemple au dépôt Forgejo `demo/projet-demo` n'avait pas été créée lors du dernier échange sur ce sujet. Avant de reprendre, vérifier l'état du dépôt et les instructions les plus récentes ; ne pas fusionner à la place de l'utilisateur.
- Des difficultés locales de résolution des noms DevForge ont été observées ; ne pas supposer qu'elles persistent ou qu'elles sont résolues sans tester. La documentation peut être accessible via le service alors que le nom ne se résout pas depuis Windows.
- Des écarts entre secrets configurés et bases PostgreSQL persistantes, ainsi qu'une migration SonarQube, ont déjà été rencontrés. Ces événements sont un contexte de diagnostic, pas une permission de répéter automatiquement les interventions.


## Développement Python dans le navigateur

- Le module optionnel `python-dev`, absent de `all`, propose code-server sur `http://localhost:8090`, avec Python, Git et uv. Ce n’est pas VS Code Desktop ni l’extension Dev Containers. L’accès est limité au serveur Docker et protégé par `PYTHON_DEV_PASSWORD` généré par `init`. Ne jamais afficher ce secret dans les rapports ou logs.
- Les projets dans `workspaces/` sont des données de l’utilisateur, exclus de Git et du contexte Docker ; ne pas les supprimer ni les copier dans les rapports. La documentation est `documentation/docs/24-developpement-python-navigateur.md`. Le modèle facultatif VS Code Dev Containers est dans `examples/devcontainer-python/.devcontainer`.

- Les extensions de base de `python-dev` sont fournies par l’image et initialisées dans le volume persistant au démarrage sans remplacer une extension déjà installée. Les versions et leur fonctionnement avec Open VSX sont à vérifier lors des mises à jour. `scripts/python-dev-seed-extensions.py` doit préserver les réglages, extensions et projets de l’utilisateur. SonarQube for IDE dispose de Java mais sa connexion au serveur et ses analyses ne sont pas automatiquement configurées.

- Dans les guides de développement couvrant plusieurs environnements, utiliser les onglets Docusaurus synchronisés `groupId="devforge-environnement"`, avec les valeurs `conteneur`, `linux` et `windows`. Le terminal de l’éditeur navigateur est Linux même si l’hôte est Windows ; distinguer ce terminal, Linux natif et PowerShell Windows, leurs chemins et leurs prérequis. Ne pas annoncer qu’une section non adaptée change automatiquement avec le sélecteur.
- Pour les commandes qui administrent le serveur Docker, utiliser le groupe distinct `devforge-serveur-os` (`windows`, `linux`) : le système du serveur et celui du terminal de développement peuvent différer.

- L’éditeur Python comprend l’extension locale `devforge.assistant-devforge` dans `python-dev-extension/` : actions uv et Git, contrôle Pulp, création guidée et publication après confirmation. Préserver les projets et extensions existants ; les identifiants sont saisis à chaque action, non ajoutés aux arguments ou aux dépôts. Les outils Pulp de l’image sont distincts des environnements des projets et de Jenkins. Tester les annulations et indiquer les intégrations Pulp non qualifiées de bout en bout.
