---
sidebar_position: 24
sidebar_label: Développer en Python dans le navigateur
---

import Tabs from '@theme/Tabs';
import TabItem from '@theme/TabItem';

# Développer en Python depuis un navigateur

Ce guide crée un poste de travail Python dans DevForge. **L’éditeur s’ouvre dans le navigateur** ; Python, Git et `uv` sont installés dans le conteneur. Tes fichiers sont enregistrés dans le dossier `workspaces` de DevForge sur le serveur Docker et survivent à l’arrêt du conteneur.

L’éditeur est **code-server**, une version web fondée sur le code de VS Code. Ce n’est ni le VS Code officiel installé sur Windows, ni l’extension Microsoft Dev Containers : certaines extensions ou fonctionnalités peuvent différer. Un modèle Dev Container pour VS Code est proposé plus bas.

## 1. Prérequis et emplacement

- Docker avec les conteneurs Linux et PowerShell 7 sont nécessaires sur le serveur pour administrer DevForge. Le PC qui accède à l’éditeur a besoin d’un navigateur ; il n’a besoin ni de Python ni de `uv`.
- La configuration ci-dessous écoute **uniquement sur le serveur Docker**, sur `127.0.0.1:8090`. Si le navigateur est sur une autre machine, `localhost` désigne cette autre machine : il faut une solution d’accès distant sécurisée configurée séparément. N’expose pas directement cet éditeur sur Internet ; il permet d’exécuter des commandes et de modifier des fichiers.
- Les commandes d’administration se lancent sur le serveur Docker, Windows ou Linux, dans le dossier DevForge. Les commandes `git`, `python3` et `uv` du projet se lancent dans le terminal de l’éditeur, **dans le conteneur Linux**, quel que soit le système du serveur.
- Pour cloner un dépôt Forgejo, le service Forgejo doit être démarré, configuré et le dépôt doit exister. Ses noms, comptes et jetons sont distincts de Bitbucket de production.

## 2. Démarrer l’éditeur

Si le module est déjà démarré, ouvre directement [http://localhost:8090](http://localhost:8090) sur le serveur et connecte-toi. S’il a déjà été créé puis arrêté, tu peux aussi le relancer dans **Docker Desktop → Containers**, en ouvrant le groupe DevForge et en utilisant le bouton de démarrage du conteneur `python-dev`. La création initiale ou la reconstruction de l’image relève de l’administration du serveur ; les commandes ci-dessous sont fournies pour cette opération, pas pour travailler dans l’éditeur.

Choisis le système du **serveur Docker** et exécute les commandes dans son dossier DevForge. Ce choix est indépendant du système dans lequel tu codes.

<Tabs groupId="devforge-serveur-os" defaultValue="windows">

<TabItem value="windows" label="Serveur Windows">

Dans PowerShell 7 :

```powershell
cd E:\projets\Informatique\Personnel\DevForge\DevForge
.\devforge.ps1 init
.\devforge.ps1 up -Modules python-dev
```

</TabItem>

<TabItem value="linux" label="Serveur Linux">

Dans un terminal Linux, adapte le chemin à ton installation ; PowerShell 7 (`pwsh`) et Docker doivent être disponibles :

```bash
cd /chemin/vers/DevForge
pwsh ./devforge.ps1 init
pwsh ./devforge.ps1 up -Modules python-dev
```

</TabItem>

</Tabs>

La première commande d’initialisation ajoute `PYTHON_DEV_PASSWORD` dans `.env` s’il manque, sans remplacer les secrets existants. La construction initiale télécharge les images et installe les outils ; elle peut prendre plusieurs minutes. Si tu utilises déjà Forgejo et souhaites conserver son lien dans le portail, sélectionne les deux modules ensemble avec `-Modules 'forgejo,python-dev'` sur le serveur. Utilise également cette sélection lors de la reprise de l’éditeur. Le module `python-dev` est optionnel, hors de `all`. La commande démarre aussi `edge` et son portail, selon le fonctionnement habituel de DevForge. Elle ne démarre pas Forgejo automatiquement.

Dans le navigateur **sur le serveur**, ouvre [http://localhost:8090](http://localhost:8090). Si tu ne connais plus le mot de passe, tu peux ouvrir le fichier `.env` du dossier DevForge dans un éditeur de texte sur le serveur et rechercher `PYTHON_DEV_PASSWORD` ; ne modifie pas les autres lignes et ne partage pas son contenu. Les commandes d’administration suivantes permettent aussi de l’afficher sur ton propre écran :

<Tabs groupId="devforge-serveur-os" defaultValue="windows">

<TabItem value="windows" label="Serveur Windows">

```powershell
(Get-Content .env | Where-Object { $_ -match '^PYTHON_DEV_PASSWORD=' }) -replace '^PYTHON_DEV_PASSWORD=', ''
```

</TabItem>

<TabItem value="linux" label="Serveur Linux">

```bash
sed -n 's/^PYTHON_DEV_PASSWORD=//p' .env
```

</TabItem>

</Tabs>

Ne publie pas ce mot de passe et ne le colle pas dans un ticket. L’éditeur utilise ce mot de passe pour protéger l’accès ; le port local utilise HTTP, pas HTTPS. Le dossier `/workspace` affiché dans l’éditeur correspond au dossier `workspaces` de DevForge sur le serveur. Il est exclu de Git et du contexte de construction Docker de DevForge : sauvegarde-le séparément ainsi que tes dépôts et tes fichiers non publiés.

Si la page ne répond pas, vérifie depuis le serveur :

<Tabs groupId="devforge-serveur-os" defaultValue="windows">

<TabItem value="windows" label="Serveur Windows">

```powershell
.\devforge.ps1 ps -Modules python-dev
.\devforge.ps1 logs -Modules python-dev -Service python-dev
```

</TabItem>

<TabItem value="linux" label="Serveur Linux">

```bash
pwsh ./devforge.ps1 ps -Modules python-dev
pwsh ./devforge.ps1 logs -Modules python-dev -Service python-dev
```

</TabItem>

</Tabs>

Vérifie que Docker est démarré et que le port local 8090 est libre. En cas d’erreur de mot de passe, vérifie `PYTHON_DEV_PASSWORD` dans `.env`, puis recrée le seul service avec `docker compose -f compose.edge.yaml -f compose.python-dev.yaml up -d --force-recreate python-dev` depuis la racine DevForge. Cela interrompt les sessions de cet éditeur ; les fichiers du dossier `workspaces` ne sont pas supprimés.

## 3. Ouvrir ou cloner ton projet sans commande

1. Ouvre [l’éditeur DevForge](http://localhost:8090) et connecte-toi. Dans la barre latérale, clique sur l’icône **DevForge** : le panneau **Actions Python et Pulp** apparaît. Si elle n’apparaît pas, recharge la page et vérifie que le dossier a été accepté comme espace de travail de confiance, uniquement s’il provient d’une source fiable.
2. Pour un dépôt Forgejo existant, ouvre sa page dans Forgejo et copie son adresse HTTP de clonage, par exemple `http://forgejo.devforge.test/demo/projet-demo.git`. Dans le panneau DevForge, clique **Cloner un dépôt**, colle l’adresse et choisis un dossier sous `/workspace`. Ouvre ensuite le dossier cloné lorsque l’éditeur le propose. Adapte les noms à ton dépôt réel.
3. Si ton projet est déjà présent, utilise **File → Open Folder** et ouvre sa racine, par exemple `/workspace/projet-demo`. Accepte la confiance du dossier seulement si tu en connais l’origine.
4. Dans **DevForge → Ouvrir Git**, utilise les boutons de l’éditeur pour créer une branche, vérifier les modifications, préparer les fichiers, faire un commit et envoyer ta branche. Le compte et le jeton Forgejo peuvent être demandés par l’éditeur ; ne les colle pas dans une URL ni dans le code. En homelab HTTP, ces échanges ne sont pas chiffrés sur le réseau Docker : utilise TLS et une configuration adaptée avant un accès distant ou sensible.

Le panneau s’applique au **dossier de projet ouvert**, celui qui contient `pyproject.toml` et `uv.lock`. Si plusieurs dossiers sont ouverts, l’assistant te demande lequel utiliser. Si ton dossier n’a pas encore de projet Python, clique **Initialiser un projet**, puis confirme : l’assistant crée un projet uv et ajoute pytest, pytest-cov et Ruff comme dépendances de développement. Un échec après la première étape peut laisser des fichiers créés ; examine le dossier avant de recommencer. Cette action est refusée si un `pyproject.toml` existe déjà.

## 4. Développer en Python avec les actions DevForge

Dans la barre latérale, clique **DevForge**, puis choisis une action dans **Projet Python** :

| Action | Résultat et conditions |
| --- | --- |
| **Initialiser un projet** | Dans le dossier ouvert sans `pyproject.toml`, crée après confirmation un projet uv et des dépendances de développement. |
| **Ajouter une dépendance** / **Retirer une dépendance** | Choisis le groupe Application ou Développement et saisis un nom de paquet simple. Après confirmation, `pyproject.toml` et `uv.lock` sont mis à jour. Pour une source ou une contrainte avancée, adapte la configuration du projet. |
| **Préparer les dépendances** | Synchronise le projet à partir de `uv.lock` avec le groupe `dev`. |
| **Vérifier le code** | Exécute les contrôles Ruff prévus par le projet. |
| **Exécuter les tests** | Lance pytest ; un échec est signalé, notamment si aucun test n’est trouvé. |
| **Vérifier le projet** | Prépare les dépendances, vérifie le code, puis lance les tests ; l’action s’arrête à la première erreur. |
| **Exécuter le fichier ouvert** | Enregistre puis exécute le fichier `.py` ouvert dans le projet. L’action affiche le résultat dans le panneau DevForge ; elle ne prend pas en charge les programmes qui demandent une saisie interactive. |
| **Formater le code** | Après confirmation, Ruff peut modifier les fichiers Python du projet. Relis les modifications dans Git. |
| **Construire le paquet** | Crée les fichiers dans `dist`. Si ce dossier existe, une confirmation prévient que des fichiers peuvent être remplacés. Aucune publication n’est faite à cette étape. |

Chaque action affiche une notification de réussite ou d’échec. Clique **Voir les détails** pour ouvrir le journal **DevForge** ; ne partage pas un journal sans vérifier qu’il ne contient pas de données de ton projet. Les actions de préparation et de vérification supposent un `pyproject.toml`, un `uv.lock` cohérent et, pour les outils de développement, un groupe `dev` contenant les outils nécessaires. Un projet différent peut demander une adaptation. L’environnement `.venv` est créé dans le dossier du projet sous `/workspace`, sans installation sur ton poste.

### 4.1 Les extensions fournies

Dans **Extensions**, tu peux voir les extensions fournies : Python, Python Environments et Python Debugger ; basedpyright pour les suggestions et les types ; Ruff ; YAML ; Even Better TOML ; Better Dockerfile Syntax ; EditorConfig ; et SonarQube for IDE. Le support Git et la coloration Groovy sont inclus dans l’éditeur. Pour un `Jenkinsfile`, sélectionne **Groovy** en bas à droite si nécessaire. Les extensions déjà installées sont conservées lors des mises à jour.

Pour le débogage, ouvre ton fichier Python, sélectionne l’interpréteur `.venv/bin/python` avec **Ctrl+Maj+P → Python: Select Interpreter**, clique dans la marge pour poser un point d’arrêt, puis utilise **Run and Debug** ou **F5**. Ce débogage dépend de l’extension Python Debugger et des besoins de ton application. Les programmes interactifs peuvent utiliser le terminal ou leur configuration de débogage habituelle.

L’éditeur repose sur code-server et Open VSX : certaines extensions propriétaires ou fonctions de VS Code Desktop, notamment Dev Containers, ne sont pas disponibles ici. Une extension ne crée pas automatiquement de connexion à Forgejo, Jenkins ou SonarQube.

### 4.2 Pulp sans commande

Les outils Pulp et Twine sont déjà présents dans l’image : aucune installation ou création d’un environnement séparé n’est nécessaire dans ton projet. Dans **DevForge → Pulp** :

1. Clique **Vérifier Pulp** et valide son adresse ; le panneau indique si le service répond. Pulp doit être démarré ; il appartient actuellement au module `core`, qui comprend également Bitbucket.
2. Pour créer de nouveaux objets, clique **Créer un dépôt et une distribution**. Tu peux aussi choisir de créer seulement une distribution pour un dépôt existant. Renseigne les noms simples demandés, l’adresse du serveur, puis ton compte et ton mot de passe Pulp. Vérifie le récapitulatif et confirme **Créer**. Si la distribution échoue après création du dépôt, l’assistant le signale : vérifie les objets existants avant de recommencer.
3. Pour publier, ouvre ton projet et utilise d’abord **Construire le paquet**. Clique **Publier un paquet**, sélectionne les fichiers proposés, renseigne l’adresse Pulp, le chemin simple de la distribution, puis ton compte et ton mot de passe Pulp. Le récapitulatif affiche les fichiers et la destination. Seul le bouton **Publier** déclenche l’envoi ; **Annuler** n’envoie rien. Les noms de distribution de cet assistant utilisent lettres, chiffres, point, tiret ou souligné.

Les identifiants sont demandés à chaque action, ne sont pas ajoutés au dépôt et ne figurent pas dans les arguments affichés. Pour la création, un fichier temporaire privé est supprimé à la fin normale ; un arrêt brutal peut le laisser dans le conteneur. La publication utilise des variables d’environnement temporaires du processus. Utilise un compte Pulp distinct de ton compte Forgejo et une connexion HTTPS avec CA approuvée hors d’un homelab isolé ; le HTTP local n’est pas chiffré. L’assistant ne configure pas automatiquement Jenkins ni la production.

### 4.3 SonarQube dans l’éditeur

L’analyse locale de l’extension est distincte de celle de Jenkins. Pour utiliser les règles de ton serveur, démarre `quality`, ouvre `http://sonarqube.devforge.test`, connecte-toi, puis crée un **User Token** personnel dans **My Account → Security**. Dans l’éditeur, ouvre **SonarQube Setup → Connected Mode → Add SonarQube Server Connection**, saisis l’adresse du serveur, le jeton et un nom de connexion, puis associe le dossier au projet SonarQube. Ne partage pas le jeton et ne réutilise pas automatiquement celui de Jenkins. Le mode connecté et les droits sont à vérifier dans ton environnement ; il ne publie pas une analyse Jenkins.

SonarQube for IDE collecte par défaut des données d’utilisation anonymes ; tu peux les désactiver dans **Settings**, en recherchant `SonarLint: Disable Telemetry`.

### 4.4 En cas de difficulté

- **Le panneau DevForge manque** : recharge l’éditeur, vérifie que l’extension **DevForge : actions Python** est activée et que le dossier est approuvé si tu lui fais confiance.
- **Fichier ou verrou absent** : ouvre la racine du bon projet. Pour un dossier neuf, utilise **Initialiser un projet** ; pour un projet existant, conserve ses fichiers et adapte son verrou avant de lancer les actions.
- **Ruff ou pytest échoue** : vérifie que le groupe `dev` du projet contient ces outils et ouvre **Voir les détails**. Le résultat dépend du projet ; l’assistant ne transforme pas un échec en réussite.
- **Pulp refuse la connexion** : vérifie son adresse, son état, le compte et ses droits. Un 401 indique notamment un problème d’identifiants ; un 502 demande d’examiner le service et le proxy. Ne partage ni mot de passe ni configuration contenant des secrets.
- **Une publication a échoué partiellement** : vérifie les fichiers déjà présents dans Pulp avant de réessayer ; l’assistant ne supprime pas automatiquement les éléments déjà reçus.

## 5. Arrêter et reprendre

Sur le serveur Docker, depuis le dossier DevForge, arrête **uniquement l’éditeur**, puis reprends-le lorsque tu en as besoin :

<Tabs groupId="devforge-serveur-os" defaultValue="windows">

<TabItem value="windows" label="Serveur Windows">

```powershell
.\devforge.ps1 stop -Modules python-dev -Service python-dev
# Plus tard :
.\devforge.ps1 up -Modules python-dev
```

</TabItem>

<TabItem value="linux" label="Serveur Linux">

```bash
pwsh ./devforge.ps1 stop -Modules python-dev -Service python-dev
# Plus tard :
pwsh ./devforge.ps1 up -Modules python-dev
```

</TabItem>

</Tabs>

Ne supprime pas le dossier `workspaces` ni les volumes de l’éditeur si tu veux conserver projets, réglages et extensions. L’éditeur n’est pas l’agent Jenkins : les tests que tu lances ici ne déclenchent pas automatiquement la CI.

## 6. Variante facultative : VS Code et Dev Containers

Si tu préfères le VS Code de bureau, il faut installer **VS Code et l’extension Dev Containers** sur le poste, ainsi que l’accès à un moteur Docker. C’est une solution différente de l’éditeur navigateur ci-dessus.

Le modèle se trouve dans `examples/devcontainer-python/.devcontainer`. Copie ce dossier `.devcontainer` **à la racine du dépôt à développer**, ouvre ce dépôt dans VS Code, puis lance **Dev Containers: Reopen in Container**. La première ouverture construit une image Python 3.12 avec `uv` et installe les extensions listées. Ce modèle installe les extensions listées mais ne fournit pas encore le panneau d’actions DevForge de l’éditeur navigateur. Pour utiliser les boutons décrits ci-dessus sans commande, utilise l’éditeur navigateur. Le modèle est à ajouter au dépôt si toute l’équipe doit le partager ; il ne modifie pas automatiquement ton dépôt Forgejo.

Références : [configuration SonarQube pour IDE](https://docs.sonarsource.com/sonarqube-for-vs-code/connect-your-ide/setup), [extensions Ruff](https://docs.astral.sh/ruff/editors/setup/), [code-server et Docker](https://coder.com/docs/code-server/install), [sécuriser code-server](https://coder.com/docs/code-server/guide), [Dev Containers](https://containers.dev/), [uv et Docker](https://docs.astral.sh/uv/guides/integration/docker/).
