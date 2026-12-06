---
title: Utiliser la stack en développement et en production
sidebar_position: 2
---

import Tabs from '@theme/Tabs';
import TabItem from '@theme/TabItem';

# Utiliser DevForge : du code au service en production

DevForge réunit plusieurs outils ; ils ne sont pas automatiquement reliés. **En développement**, Forgejo héberge le code ; **en production**, la forge prévue est Bitbucket Data Center, avec licence et infrastructure distinctes. Les deux dépôts et leurs identifiants ne sont pas synchronisés automatiquement. Voir [Flux dev/prod avec uv](./23-flux-dev-prod-uv.md). En développement, un parcours simple : **Forgejo** héberge le code → **Jenkins** exécute les tests → **SonarQube** analyse la qualité → **Pulp** conserve les paquets validés → **Grafana** et **Kibana** aident à observer le service déployé. **Traefik** dirige le navigateur ; **Keycloak** peut fournir l'identité après configuration ; **OpenBao** conserve les secrets après initialisation. La stack ne déploie pas automatiquement votre application.

## 1. Démarrer un environnement de développement

Choisis ici le système **du serveur Docker qui exécute DevForge**. C’est un choix distinct de l’environnement utilisé pour coder : l’éditeur navigateur reste un conteneur Linux, même sur un serveur Windows. Il faut PowerShell 7, Docker avec des conteneurs Linux, l’accès aux registres et suffisamment de mémoire.

<Tabs groupId="devforge-serveur-os" defaultValue="windows">

<TabItem value="windows" label="Serveur Windows">

Dans PowerShell 7, depuis le dossier contenant `devforge.ps1` :

```powershell
.\devforge.ps1 init
.\devforge.ps1 hosts
.\devforge.ps1 up -Modules 'forgejo,ci,docs-integrated'
.\devforge.ps1 ps -Modules 'forgejo,ci,docs-integrated'
```

La commande `hosts` affiche une ligne à ajouter au fichier Windows `C:\Windows\System32\drivers\etc\hosts` avec les droits d’administrateur, après vérification des entrées existantes.

</TabItem>

<TabItem value="linux" label="Serveur Linux">

Dans le terminal du serveur Linux, depuis le dossier contenant `devforge.ps1`, avec PowerShell 7 (`pwsh`) et Docker Engine opérationnels :

```bash
pwsh ./devforge.ps1 init
pwsh ./devforge.ps1 hosts
pwsh ./devforge.ps1 up -Modules 'forgejo,ci,docs-integrated'
pwsh ./devforge.ps1 ps -Modules 'forgejo,ci,docs-integrated'
```

La commande `hosts` affiche une ligne à ajouter manuellement à `/etc/hosts` avec les droits nécessaires, après vérification des entrées existantes. Configure séparément la résolution sur un poste navigateur distant si nécessaire.

</TabItem>

</Tabs>

`init` ajoute les valeurs manquantes à `.env` sans écraser celles déjà présentes. Protège ce fichier, qui contient des secrets. Le domaine local par défaut est `devforge.test`. Les commandes ci-dessus démarrent la documentation, Forgejo et Jenkins sans Bitbucket.

Traefik et le portail sont ajoutés automatiquement. La première construction peut être longue. `all` conserve le comportement historique et comprend Bitbucket : ne pas l'utiliser si l'on souhaite éviter Bitbucket. Pour ajouter la qualité et l'observabilité, choisir par exemple `forgejo,ci,quality,monitoring,docs-integrated` en prévoyant les ressources nécessaires. Un module omis n'est pas forcément arrêté s'il tournait déjà ; utiliser la commande `stop` avec la sélection qui l'a démarré, sans supprimer les volumes.

Ouvrir ensuite :

| Adresse locale | Rôle et première action |
| --- | --- |
| http://portal.devforge.test | Vue des services sélectionnés ; un indicateur ne remplace pas un test métier. |
| http://forgejo.devforge.test | Forgejo : dans l'assistant d'installation privé, vérifier l'URL et PostgreSQL préremplis et créer le compte administrateur avant de valider. Vérifier que les inscriptions publiques restent désactivées. |
| http://jenkins.devforge.test | Jenkins : terminer l'assistant avec le mot de passe initial ci-dessous. |
| http://docs.devforge.test | Cette documentation intégrée. |
| http://sonarqube.devforge.test | SonarQube, si `quality` est sélectionné : finir l'assistant, changer le mot de passe initial et créer un projet et un jeton. |
| http://grafana.devforge.test | Grafana, si `monitoring` est sélectionné : utilisateur `admin`, mot de passe initial `GRAFANA_ADMIN_PASSWORD` du `.env` ; modifier et contrôler les comptes. |
| http://keycloak.devforge.test/admin/ | Keycloak, si `identity` est sélectionné : utilisateur initial `admin`, mot de passe `KEYCLOAK_ADMIN_PASSWORD` du `.env`. |
| http://kibana.devforge.test | Kibana, si `elk` est sélectionné : compte initial `elastic`, mot de passe `ELASTIC_PASSWORD` du `.env` ; créer ensuite des comptes nominatifs. |
| http://arcane.devforge.test | Arcane, si `arcane` est sélectionné : suivre son assistant d'administration. |
| http://pulp.devforge.test/pulp/api/v3/status/ | API Pulp, seulement avec `core` qui démarre aussi Bitbucket. Voir [Pulp](./06-artefacts.md) pour créer son compte et ses dépôts. |

Le premier compte Forgejo est privilégié : ne pas rendre l'instance accessible à des tiers avant sa création et la restriction des inscriptions. Git via HTTPS/HTTP est disponible ; SSH n'est pas exposé par cette configuration. Le port 80 et l'interface Traefik sont liés à `127.0.0.1` : cette configuration est locale.

Récupérer le mot de passe initial Jenkins sans le partager :

```powershell
docker exec devforge-jenkins-1 cat /var/jenkins_home/secrets/initialAdminPassword
```

Les identifiants créés dans les volumes peuvent différer des valeurs initiales après changement de mot de passe. Ne pas publier `.env`, les jetons ou les sorties qui les contiennent.

## 2. Premier projet et pipeline de développement Forgejo : pas à pas

L'objectif est d'obtenir un premier résultat concret : un dépôt privé `demo/projet-demo` dans Forgejo, un fichier `Jenkinsfile`, puis un job Jenkins qui lit ce dépôt et exécute deux étapes. Les noms `demo` et `projet-demo` sont des exemples : remplace-les partout si tu choisis d'autres noms. Ce parcours utilise uniquement Forgejo, Jenkins et leur proxy ; il ne demande pas l'agent Python, SonarQube ou Pulp.

### 2.1 Créer le dépôt dans Forgejo

1. Ouvre [Forgejo](http://forgejo.devforge.test) et connecte-toi avec l'administrateur créé lors de la première installation. Termine d'abord l'assistant si nécessaire ; garde les inscriptions publiques désactivées.
2. Dans le menu **+** en haut de page, choisis **Nouvelle organisation**. Crée l'organisation `demo`, puis ajoute les personnes autorisées depuis ses paramètres. Tu peux aussi utiliser ton compte personnel à la place de l'organisation.
3. Dans le menu **+**, choisis **Nouveau dépôt**. Sélectionne `demo` comme propriétaire, saisis `projet-demo`, coche **Privé** et choisis l'initialisation avec un fichier `README`. Crée le dépôt.
4. Sur sa page d'accueil, note la branche par défaut, généralement `main`, et copie l'URL de clonage **HTTP** affichée par Forgejo. Avec les noms de cet exemple, elle est `http://forgejo.devforge.test/demo/projet-demo.git`. Ce n'est pas l'adresse `localhost:3000`, réservée à la documentation autonome.
5. Dans **Paramètres → Branches**, ajoute une règle de protection de la branche principale quand ton équipe est prête à travailler par demandes de fusion. Vérifie que le compte de service Jenkins conserve au moins le droit de lecture.

### 2.2 Créer un jeton de lecture pour Jenkins

1. Pour un usage réel, crée dans Forgejo un compte de service distinct, par exemple `jenkins-ci`, et accorde-lui **lecture seule** sur le dépôt. Connecte-toi avec ce compte pour créer son jeton. Pour un essai local, ton compte personnel fonctionne, mais évite de conserver un jeton administrateur.
2. Dans le menu de profil du compte, ouvre **Paramètres → Applications → Générer un nouveau jeton**. Donne-lui un nom comme `jenkins-lecture`, limite-le au dépôt et aux droits de lecture des dépôts si l'interface le permet, puis génère-le. Les libellés de droits varient selon la version. Copie immédiatement le jeton dans un gestionnaire de secrets : il ne sera pas forcément réaffiché.
3. Ne colle pas le jeton dans l'URL Git, le `Jenkinsfile`, le dépôt, une capture ou les logs. En HTTP local le trafic n'est pas chiffré : ces identifiants sont destinés à un essai sur une machine isolée. Pour une utilisation partagée, active HTTPS et utilise un compte et un jeton distincts de ceux de production.

### 2.3 Ajouter un premier Jenkinsfile sans installer Python

Dans Forgejo, ouvre `demo/projet-demo`, puis utilise **Ajouter un fichier → Nouveau fichier**. Nomme-le exactement `Jenkinsfile`, à la racine du dépôt, et colle :

```groovy
pipeline {
  agent any
  stages {
    stage('Vérifier le dépôt') {
      steps {
        sh 'git --version'
        sh 'test -f README.md'
      }
    }
    stage('Premier résultat') {
      steps {
        echo 'Le dépôt Forgejo a été récupéré par Jenkins.'
      }
    }
  }
}
```

Enregistre le fichier par un commit sur la branche principale, ou par une demande de fusion si celle-ci est déjà protégée. Ce pipeline confirme la lecture du dépôt et l'exécution d'une commande Linux ; il ne teste pas encore ton application. Le fichier `examples/Jenkinsfile` de DevForge est un exemple plus avancé : il exige l'agent portant le label `python`, des dépendances Python et Trivy ; ne l'utilise pas tel quel pour ce premier essai.

### 2.4 Connecter Jenkins à Forgejo et lancer le premier build

1. Ouvre [Jenkins](http://jenkins.devforge.test), termine l'assistant si nécessaire, puis connecte-toi en tant qu'administrateur. Pour une installation Jenkins neuve, récupère le mot de passe initial avec la commande donnée au point 1. Si l'assistant propose d'installer les plugins, respecte la politique de ton organisation ; les plugins Git et Pipeline sont prévus dans l'image DevForge, mais leur disponibilité effective dépend du build et du volume Jenkins.
2. Ouvre **Administrer Jenkins → Identifiants / Credentials → System → Global credentials → Add Credentials**. Choisis **Username with password** : utilisateur `jenkins-ci` ou ton compte de test, mot de passe = jeton Forgejo. Donne l'identifiant `forgejo-lecture`, puis enregistre. Les intitulés peuvent être en anglais ou en français.
3. Depuis l'accueil Jenkins, choisis **Nouvel item / New Item**, saisis `projet-demo`, sélectionne **Pipeline**, puis valide.
4. Dans la section **Pipeline**, choisis **Pipeline script from SCM**, puis **Git**. Dans **Repository URL**, colle `http://forgejo.devforge.test/demo/projet-demo.git` en adaptant les noms. Sélectionne le credential `forgejo-lecture`. Dans **Branches to build**, indique `*/main`, ou remplace `main` par la branche réellement affichée dans Forgejo. Laisse **Script Path** à `Jenkinsfile`, puis enregistre.
5. Clique sur **Lancer un build / Build Now**, ouvre le numéro du build, puis **Console Output**. Le résultat attendu est **SUCCESS** et le message « Le dépôt Forgejo a été récupéré par Jenkins. » Le premier build peut durer plus longtemps.

Si le job reste en attente, vérifie dans **Administrer Jenkins → Nœuds** qu'un exécuteur est disponible. L'exécution sur le contrôleur peut dépanner pour cet essai local : en production, utilise un agent isolé. Si le clonage échoue, vérifie l'URL, la branche, les droits et le jeton, puis la résolution de `forgejo.devforge.test` depuis le conteneur Jenkins. Une erreur 401/403 indique souvent des droits ou un credential ; une erreur DNS/connexion concerne d'abord le réseau. Ne désactive pas la vérification TLS pour contourner un certificat invalide.

### 2.5 Déclencher le build quand le code change

Pour commencer sans plugin ou webhook supplémentaire : dans **Configurer** du job Jenkins, coche **Poll SCM / Scruter le dépôt**, saisis `H/5 * * * *` dans le calendrier et enregistre. Jenkins vérifie alors périodiquement les changements ; le déclenchement n'est pas instantané. Modifie `README.md` dans Forgejo, crée un commit et vérifie qu'un nouveau build apparaît après quelques minutes. Pour arrêter cette vérification, décoche l'option.

Un webhook peut réduire le délai, mais **il n'est pas activé automatiquement**. Il faut d'abord installer et configurer un récepteur Jenkins compatible avec le type de webhook choisi, vérifier ses droits et son URL, puis ajouter ce webhook dans **Paramètres du dépôt Forgejo → Webhooks** et utiliser le bouton de test. L'URL `localhost` dans Forgejo désigne le conteneur Forgejo, pas Jenkins. Forgejo restreint aussi par défaut les destinations de webhook internes : si une destination privée est nécessaire, configure une liste autorisée précise après revue, sans autoriser tous les hôtes. N'expose pas un endpoint de déclenchement sans authentification ou secret adapté. Le comportement de bout en bout avec un plugin donné reste à qualifier dans cette stack.

### 2.6 Ajouter des vrais tests Python avec uv et un agent

1. Dans Jenkins, ouvre **Administrer Jenkins → Nœuds → Nouveau nœud**, crée `python-agent` comme nœud permanent, donne-lui le label `python`, le répertoire `/home/jenkins/agent` et choisis une connexion entrante via WebSocket. Enregistre et ouvre la page du nœud pour obtenir son secret.
2. Dans le `.env` local, renseigne `JENKINS_AGENT_SECRET` avec le secret réel du nœud, sans le partager. Construis l'agent DevForge mis à jour, qui contient `uv`, puis recrée le conteneur. Les commandes précises et leurs effets figurent dans [Flux dev/prod avec uv](./23-flux-dev-prod-uv.md). Attends que l'agent soit **en ligne**.
3. Dans une branche de ton dépôt Forgejo de développement, ajoute les fichiers adaptés à ton projet : `pyproject.toml`, `uv.lock`, code et tests. L'exemple `examples/` fournit un module, deux tests et un Jenkinsfile uv ; pour le reproduire, copie ses fichiers à la racine du dépôt témoin. `uv.lock` doit être committé ; `.venv` et les secrets ne doivent pas l'être.
4. Le Jenkinsfile uv synchronise les dépendances verrouillées, exécute Ruff et pytest, lance Trivy, puis construit les artefacts avec `uv build`. SonarQube et Pulp exigent des étapes séparées. `requirements-dev.txt` n'est plus utilisé par cet exemple. Le téléchargement des dépendances et la base Trivy doivent être accessibles ; un scan vulnérable ou indisponible peut bloquer le build.
5. En production, utiliser un job et un dépôt Bitbucket Data Center distincts, avec des credentials et une infrastructure séparés. Ne réutilise pas les identifiants Forgejo ni l'URL de développement. Les transferts et déploiements ne sont pas automatiques.

### 2.7 Analyser le code avec SonarQube

Cette étape relie trois choses distinctes : le **projet SonarQube** `projet-demo`, un **jeton d'analyse créé dans SonarQube**, puis un **credential Jenkins** contenant la valeur de ce jeton. Créer le credential Jenkins ne crée pas de jeton SonarQube. Un mot de passe de connexion SonarQube ou un jeton Forgejo ne remplace pas ce jeton.

#### A. Démarrer SonarQube et créer le projet

1. Depuis le répertoire DevForge, démarre `quality` avec les modules que tu utilises, par exemple :

```powershell
.\devforge.ps1 up -Modules 'forgejo,ci,security,quality,docs-integrated' -Agent
```

2. Ouvre [SonarQube](http://sonarqube.devforge.test). Sur une base neuve, connecte-toi avec l'utilisateur `admin` et le mot de passe initial `admin`, puis change-le immédiatement. Si la base existe déjà, utilise les identifiants établis. La première initialisation peut prendre plusieurs minutes.
3. Choisis **Créer un projet → Créer un projet local**, puis saisis `projet-demo` comme nom et comme **clé de projet**. Valide les paramètres proposés. Si le projet existe déjà, ouvre-le et vérifie sa clé dans ses informations : elle doit correspondre à `sonar.projectKey` dans le pipeline. Si tu choisis une autre clé, adapte-la dans le `Jenkinsfile`.

#### B. Créer le jeton dans SonarQube

1. Avec un compte autorisé à exécuter des analyses sur `projet-demo`, ouvre le menu de profil en haut à droite → **Mon compte / My Account → Sécurité / Security**.
2. Dans la section des jetons, saisis un nom comme `jenkins-projet-demo`. Pour limiter ses droits, sélectionne **jeton d'analyse de projet / Project Analysis Token**, puis le projet `projet-demo`, si ces choix sont proposés. Choisis une durée adaptée, puis clique sur **Générer / Generate**.
3. Copie immédiatement la **valeur du jeton généré**, pas simplement son nom. Elle ne sera plus affichée après fermeture de la fenêtre. Ne la colle ni dans le dépôt, ni dans le `Jenkinsfile`, ni dans une discussion. Si tu l'as perdue, génère un autre jeton et révoque celui qui n'est plus utilisé. Pour un usage durable, préfère un compte de service dédié avec le droit **Execute Analysis** limité au projet.

> Si aucun jeton ne figure dans cette page pour ton compte, tu dois en créer un : le credential Jenkins existant n'en génère pas un. L'expiration ou la révocation d'un jeton impose de mettre à jour le credential Jenkins associé.

#### C. Enregistrer et relier le jeton dans Jenkins

1. Ouvre [Jenkins](http://jenkins.devforge.test) → **Administrer Jenkins / Manage Jenkins → Credentials / Identifiants → System → Global credentials**.
2. Si tu crées un credential : clique **Add Credentials**, choisis le type **Secret text / Texte secret**, colle la valeur du jeton SonarQube dans **Secret**, et attribue un identifiant lisible, par exemple `sonarqube-token`. Enregistre. Ne choisis pas le credential Forgejo de type **Username with password**.
3. Si un credential SonarQube existe déjà, ouvre-le puis **Update / Mettre à jour** et remplace son secret par le nouveau jeton. Conserve son identifiant ; ne publie jamais la valeur.
4. Va dans **Administrer Jenkins → System**, puis **SonarQube servers**. Crée ou modifie l'installation nommée exactement `sonarqube` :
   - **Server URL** : `http://sonarqube.devforge.test` pour ce laboratoire local ; en environnement partagé, utilise HTTPS et une CA approuvée.
   - **Server authentication token** : sélectionne dans la liste le credential **Secret text** que tu viens de créer ou mettre à jour, pas le credential Git Forgejo.
5. Enregistre avec **Save / Enregistrer**. Si tu as créé un nouveau credential, vérifie qu'il est bien sélectionné dans cette configuration globale. Le nom `sonarqube` doit correspondre exactement à celui utilisé dans `withSonarQubeEnv('sonarqube')`.

#### D. Installer le scanner et ajouter l'étape au pipeline

Dans **Administrer Jenkins → Tools / Outils**, ajoute une installation **SonarQube Scanner** nommée `sonar-cli` et configure son installation pour l'agent choisi. L'agent doit pouvoir télécharger le scanner et joindre SonarQube. Ajoute cette étape dans le bloc `stages` du `Jenkinsfile` :

```groovy
stage('SonarQube') {
  steps {
    withSonarQubeEnv('sonarqube') {
      script {
        def scanner = tool 'sonar-cli'
        sh "${scanner}/bin/sonar-scanner -Dsonar.projectKey=projet-demo -Dsonar.sources=."
      }
    }
  }
}
```

Le scanner utilise la connexion et le jeton injectés par `withSonarQubeEnv` : n'ajoute pas le jeton en clair dans la commande. Lance le job Jenkins, puis ouvre le projet SonarQube. Une analyse réussie apparaît dans le projet ; la configuration globale seule ne lance aucune analyse. Le scanner générique est un exemple : pour Maven, Gradle ou .NET, utilise le scanner adapté. Pour la couverture, génère d'abord un rapport avec les tests et configure son chemin dans SonarQube ; elle n'est pas importée automatiquement.

#### E. Si le scanner échoue

- **HTTP 401 Unauthorized** : SonarQube est joint mais refuse l'authentification. Dans **Mon compte → Sécurité**, vérifie qu'un jeton valide existe encore ; génère-en un nouveau si nécessaire. Dans Jenkins, colle sa **valeur** dans un credential Secret text, puis vérifie que ce credential est sélectionné dans **SonarQube servers**. Assure-toi qu'il est prévu pour `projet-demo` et que son créateur conserve le droit d'analyse. Ne partage pas le jeton ou le contenu du credential pour demander de l'aide.
- **HTTP 403 / absence de permission** : contrôle le droit **Execute Analysis** du compte qui a créé le jeton et le projet auquel le jeton d'analyse est limité. Vérifie également la clé de projet dans le `Jenkinsfile`.
- **Bad Gateway / 502** : le proxy ne reçoit pas de réponse correcte de SonarQube. Depuis DevForge, consulte `docker ps -a` et `docker logs --tail 100 devforge-sonarqube-1` ; attendre la fin d'un démarrage peut être nécessaire. Ne partage pas de secrets présents dans les journaux.
- **`DB_MIGRATION_NEEDED`** : après une mise à jour d'image, SonarQube peut demander une migration. Sauvegarde la base et vérifie le chemin de mise à jour avant toute migration ; ne supprime pas les volumes pour contourner l'erreur.
- **Scanner introuvable** : vérifie que le nom de l'outil Jenkins est exactement `sonar-cli`, qu'il est disponible sur l'agent et que le téléchargement a réussi.

#### F. Rendre le Quality Gate bloquant

L'analyse réussie ne signifie pas automatiquement que Jenkins bloque sur le Quality Gate. Pour l'ajouter, configure dans SonarQube un webhook vers `http://jenkins.devforge.test/sonarqube-webhook/`, ajoute `waitForQualityGate` après l'analyse avec un délai maximal, et valide la connectivité et l'authentification applicables. Cette intégration reste à tester dans cette stack : vérifie le blocage avec un test volontairement en échec avant de l'utiliser comme contrôle de publication.


### 2.8 Conserver un paquet avec Pulp, pas à pas

Choisis **l’environnement dans lequel tu travailles**, pas seulement le système de ton ordinateur. Dans l’éditeur DevForge, les actions se font par clic ; sur les postes natifs, les commandes restent disponibles. Les choix sont synchronisés dans cette page et mémorisés dans ce navigateur : changer un sélecteur modifie les autres. Le conteneur de l’éditeur DevForge utilise **Linux**, même si le serveur Docker est sous Windows. Si tu changes de navigateur ou effaces ses données, vérifie à nouveau la sélection.

<Tabs groupId="devforge-environnement" defaultValue="conteneur">

<TabItem value="conteneur" label="Éditeur DevForge (Linux)">

Ouvre [l’éditeur DevForge](http://localhost:8090), puis clique sur l’icône **DevForge** dans la barre latérale. Ouvre le dossier de ton projet avec **File → Open Folder**. L’éditeur utilise Linux dans le conteneur même sur un serveur Windows ; aucune commande n’est à saisir pour les actions ci-dessous. Accepte la confiance du dossier seulement si tu connais son contenu.

</TabItem>

<TabItem value="linux" label="Linux natif">

**Linux natif** : ouvre un terminal sur le poste Linux qui possède l’accès au serveur Pulp. Les commandes ci-dessous supposent que `uv`, Git et un Python compatible sont disponibles sur ce poste ; voir [installer uv](https://docs.astral.sh/uv/getting-started/installation/). Le dossier utilisateur `$HOME` désigne celui du poste Linux, pas celui du conteneur DevForge.

</TabItem>

<TabItem value="windows" label="Windows (PowerShell)">

**Windows (PowerShell)** : ouvre PowerShell sur le poste Windows qui accède au serveur Pulp. Les commandes ci-dessous supposent `uv` installé sur ce poste ; voir [installer uv](https://docs.astral.sh/uv/getting-started/installation/). Ce choix ne s’applique pas au terminal intégré de l’éditeur DevForge : celui-ci est Linux.

</TabItem>

</Tabs>
Pulp est un service distinct de l’éditeur et de Jenkins. Le module `core` inclut Pulp **et Bitbucket**, dont l’utilisation requiert une licence. Si Pulp tourne déjà, ne redémarre pas les services et ne supprime pas de volumes. Dans l’éditeur, les outils clients sont déjà fournis ; sur Linux natif ou Windows, ils sont installés séparément du `.venv` du projet. Aucun de ces parcours ne modifie le conteneur Pulp. Jenkins utilise encore un autre environnement.

#### 1. Vérifier Pulp et préparer un dossier d’outils

L’adresse proposée utilise le domaine par défaut. Adapte-la si ton domaine diffère et vérifie que l’API répond avant de continuer.

<Tabs groupId="devforge-environnement" defaultValue="conteneur">

<TabItem value="conteneur" label="Éditeur DevForge (Linux)">

Dans le panneau **DevForge → Pulp**, clique **Vérifier Pulp**. Confirme ou adapte l’adresse proposée, puis valide. Une notification indique le résultat ; **Voir les détails** ouvre le journal. Si l’API ne répond pas, vérifie le service et son adresse avant de continuer.

</TabItem>

<TabItem value="linux" label="Linux natif">

```bash
curl --fail --noproxy '*' http://pulp.devforge.test/pulp/api/v3/status/
mkdir -p "$HOME/.local/share/devforge-outils/pulp"
cd "$HOME/.local/share/devforge-outils/pulp"
pwd
uv --version
```

</TabItem>

<TabItem value="windows" label="Windows (PowerShell)">

```powershell
Invoke-WebRequest -Uri 'http://pulp.devforge.test/pulp/api/v3/status/' -NoProxy
$PulpTools = Join-Path $env:USERPROFILE 'DevForge-Outils\Pulp'
New-Item -ItemType Directory -Force -Path $PulpTools | Out-Null
Set-Location $PulpTools
Get-Location
uv --version
```

</TabItem>

</Tabs>
Sur les postes natifs, le répertoire d’outils est hors du dépôt Git de ton application ; il ne contient pas les données Pulp. Dans l’éditeur, les outils sont déjà inclus dans son image. Si le nom de domaine ne se résout pas, vérifie le DNS de **l’environnement sélectionné** : le fichier `hosts` de Windows ne configure pas automatiquement un conteneur Linux.

#### 2. Installer la CLI Pulp et Twine

Dans l’éditeur DevForge, les outils sont déjà prêts. Sur un poste natif, crée l’environnement uniquement s’il n’existe pas. **Ne remplace pas un environnement existant** sans avoir vérifié son contenu.

<Tabs groupId="devforge-environnement" defaultValue="conteneur">

<TabItem value="conteneur" label="Éditeur DevForge (Linux)">

La CLI Pulp et Twine sont déjà fournies dans l’image de l’éditeur : aucune installation ni création de `.venv-pulp` n’est nécessaire. Un environnement que tu aurais créé auparavant dans ton projet reste intact ; ne le recrée pas et ne le supprime pas automatiquement.

</TabItem>

<TabItem value="linux" label="Linux natif">

```bash
if [ -e .venv-pulp ]; then
  echo "Environnement existant conservé."
else
  uv venv .venv-pulp
fi
if [ -x .venv-pulp/bin/python ]; then
  uv pip install --python .venv-pulp/bin/python pulp-cli twine &&
  .venv-pulp/bin/pulp --version &&
  .venv-pulp/bin/twine --version
else
  echo "Interpréteur Linux absent : vérifie ce dossier avant de poursuivre."
fi
```

</TabItem>

<TabItem value="windows" label="Windows (PowerShell)">

```powershell
if (Test-Path '.venv-pulp') {
    Write-Host 'Environnement existant conservé.'
} else {
    uv venv .venv-pulp
    if ($LASTEXITCODE -ne 0) { throw 'Création de l’environnement échouée.' }
}
if (-not (Test-Path '.venv-pulp\Scripts\python.exe' -PathType Leaf)) {
    throw 'Interpréteur Windows absent : vérifie ce dossier avant de poursuivre.'
}
uv pip install --python .venv-pulp\Scripts\python.exe pulp-cli twine
if ($LASTEXITCODE -ne 0) { throw 'Installation des outils échouée.' }
.\.venv-pulp\Scripts\pulp.exe --version
.\.venv-pulp\Scripts\twine.exe --version
```

</TabItem>

</Tabs>
Sur un poste natif, la première installation télécharge les paquets et leurs versions peuvent évoluer. Si l’interpréteur est absent, arrête-toi : un environnement d’un autre système ne fonctionne pas ici. En Linux, les exécutables sont dans `bin/` ; sous Windows, ils sont dans `Scripts\`. Il n’est pas nécessaire d’activer l’environnement lorsque son chemin est explicite.

#### 3. Connecter la CLI au serveur Pulp

Pulp et Forgejo ont des comptes distincts. Prépare un compte Pulp autorisé. L’interface de l’éditeur demande ces identifiants pour chaque action concernée ; sur un poste natif, configure la CLI ci-dessous. Ne place jamais un mot de passe dans une commande, une capture ou Git.

<Tabs groupId="devforge-environnement" defaultValue="conteneur">

<TabItem value="conteneur" label="Éditeur DevForge (Linux)">

Aucune configuration permanente n’est nécessaire pour ces actions. Au moment de créer ou publier, l’assistant te demande l’adresse Pulp, le compte et son mot de passe ; ces identifiants sont utilisés pour l’action et ne sont pas enregistrés dans le dépôt. La création utilise un fichier temporaire privé supprimé à la fin normale de l’action ; après un arrêt brutal, il peut rester dans le conteneur. Le mot de passe n’apparaît pas dans les arguments affichés.

</TabItem>

<TabItem value="linux" label="Linux natif">

```bash
"$HOME/.local/share/devforge-outils/pulp/.venv-pulp/bin/pulp" config create -i
"$HOME/.local/share/devforge-outils/pulp/.venv-pulp/bin/pulp" status
```

</TabItem>

<TabItem value="windows" label="Windows (PowerShell)">

```powershell
& "$env:USERPROFILE\DevForge-Outils\Pulp\.venv-pulp\Scripts\pulp.exe" config create -i
& "$env:USERPROFILE\DevForge-Outils\Pulp\.venv-pulp\Scripts\pulp.exe" status
```

</TabItem>

</Tabs>
Sur un poste natif, la configuration de la CLI peut contenir des identifiants : protège-la et ne l’écrase pas si elle existe déjà. Par défaut, elle est dans `~/.config/pulp/cli.toml` sous Linux ; sur Windows, elle dépend du dossier de configuration utilisateur utilisé par la CLI. Une erreur 401 ou 403 demande de vérifier le compte et ses droits. Pour HTTPS, utilise une CA approuvée et garde la vérification TLS activée.

#### 4. Créer un dépôt et une distribution de test

Ces actions **créent des objets sur le serveur Pulp**. Lance-les uniquement avec un compte autorisé et pour les objets de laboratoire que tu souhaites créer. Si `projet-demo` existe déjà, vérifie-le avec `show` au lieu de relancer les créations.

<Tabs groupId="devforge-environnement" defaultValue="conteneur">

<TabItem value="conteneur" label="Éditeur DevForge (Linux)">

Dans **DevForge → Pulp**, clique **Créer un dépôt et une distribution**. Choisis la création des deux objets ou seulement d’une distribution pour un dépôt existant. Saisis les noms, l’adresse et les identifiants Pulp, puis lis le récapitulatif et clique **Créer** pour confirmer. Une distribution autorisant les dépôts de paquets est créée. Si la seconde étape échoue après création du dépôt, l’assistant le signale : vérifie les objets existants avant de recommencer.

</TabItem>

<TabItem value="linux" label="Linux natif">

```bash
"$HOME/.local/share/devforge-outils/pulp/.venv-pulp/bin/pulp" python repository create --name projet-demo
"$HOME/.local/share/devforge-outils/pulp/.venv-pulp/bin/pulp" python distribution create --name projet-demo --base-path projet-demo --repository projet-demo --allow-uploads
"$HOME/.local/share/devforge-outils/pulp/.venv-pulp/bin/pulp" python distribution show --name projet-demo
```

</TabItem>

<TabItem value="windows" label="Windows (PowerShell)">

```powershell
& "$env:USERPROFILE\DevForge-Outils\Pulp\.venv-pulp\Scripts\pulp.exe" python repository create --name projet-demo
& "$env:USERPROFILE\DevForge-Outils\Pulp\.venv-pulp\Scripts\pulp.exe" python distribution create --name projet-demo --base-path projet-demo --repository projet-demo --allow-uploads
& "$env:USERPROFILE\DevForge-Outils\Pulp\.venv-pulp\Scripts\pulp.exe" python distribution show --name projet-demo
```

</TabItem>

</Tabs>
Le dépôt Pulp conserve les paquets ; la distribution fournit leur adresse d’accès. L’assistant de l’éditeur active les téléversements. Avec la CLI native, vérifie que `allow_uploads` est vrai et repère `base_url`. Ces objets sont distincts du dépôt Git Forgejo de même nom.

#### 5. Construire et envoyer un paquet de test

Ouvre ton projet Python réel, contenant `pyproject.toml` et `uv.lock`. La construction crée `dist/` sans publier. Sur les postes natifs, les chemins suivants sont des **exemples** à adapter ; ils ne désignent pas tous le même dossier.

<Tabs groupId="devforge-environnement" defaultValue="conteneur">

<TabItem value="conteneur" label="Éditeur DevForge (Linux)">

Ouvre le dossier de ton projet Python, puis clique **DevForge → Construire le paquet**. Si `dist` existe déjà, confirme après avoir vérifié son contenu : une reconstruction peut remplacer des fichiers. Le résultat apparaît dans `dist` et dans le journal DevForge ; cela ne publie rien.

</TabItem>

<TabItem value="linux" label="Linux natif">

```bash
cd "$HOME/projets/projet-demo"
uv build
ls -l dist/
```

</TabItem>

<TabItem value="windows" label="Windows (PowerShell)">

```powershell
Set-Location (Join-Path $env:USERPROFILE 'projets\projet-demo')
uv build
Get-ChildItem .\dist
```

</TabItem>

</Tabs>
Vérifie les fichiers. L’étape suivante **publie réellement** les fichiers sélectionnés sur Pulp ; les commandes natives envoient tous les fichiers de `dist/`. Utilise-la uniquement pour une distribution et un paquet de test que tu souhaites publier. Sur un poste natif, adapte l’URL d’exemple à la `base_url` de l’étape 4 et ajoute `simple/` si nécessaire ; dans l’éditeur, l’assistant construit l’URL à partir du nom de distribution indiqué.

<Tabs groupId="devforge-environnement" defaultValue="conteneur">

<TabItem value="conteneur" label="Éditeur DevForge (Linux)">

Clique **DevForge → Publier un paquet**. Sélectionne les fichiers proposés, renseigne l’adresse Pulp, le chemin simple de distribution et les identifiants demandés. Vérifie la destination et les noms affichés, puis clique **Publier** pour confirmer. **Annuler n’envoie rien.** L’assistant accepte un nom de distribution simple : lettres, chiffres, point, tiret ou souligné.

</TabItem>

<TabItem value="linux" label="Linux natif">

```bash
"$HOME/.local/share/devforge-outils/pulp/.venv-pulp/bin/twine" upload --repository-url http://pulp.devforge.test/pypi/projet-demo/simple/ --username mon-compte-pulp dist/*
```

</TabItem>

<TabItem value="windows" label="Windows (PowerShell)">

```powershell
& "$env:USERPROFILE\DevForge-Outils\Pulp\.venv-pulp\Scripts\twine.exe" upload --repository-url http://pulp.devforge.test/pypi/projet-demo/simple/ --username mon-compte-pulp dist/*
```

</TabItem>

</Tabs>
Sur un poste natif, remplace `mon-compte-pulp` par ton compte Pulp ; dans l’éditeur, renseigne-le dans l’assistant. Saisis le mot de passe uniquement lorsqu’il est demandé. Si `base_url` contient un nom interne non résolu depuis cet environnement, vérifie le nom public et le routage.

#### 6. Et pour Jenkins et la production ?

Les outils installés ici ne sont pas automatiquement disponibles dans l’agent Jenkins. Une publication automatisée demande un agent équipé, l’accès réseau, un credential Jenkins distinct et une étape à configurer après les tests ; ce parcours n’est pas encore qualifié de bout en bout. En production, utilise une instance Pulp, un compte et des secrets distincts et une connexion HTTPS avec CA approuvée. Forgejo en développement et Bitbucket en production ne se synchronisent pas automatiquement.

Références : [configuration Pulp CLI](https://pulpproject.org/pulp-cli/docs/user/guides/configuration/), [dépôt Python Pulp](https://pulpproject.org/pulp_python/docs/user/guides/pypi/) et [environnements uv](https://docs.astral.sh/uv/pip/environments/).

### 2.9 Observer les services et l'application

1. Démarre `monitoring` dans ta sélection. Connecte-toi à [Grafana](http://grafana.devforge.test) avec le compte indiqué au point 1. Ouvre **Connections → Data sources** : vérifie que les sources Prometheus et Loki existent et que **Save & test** réussit. Si elles sont absentes, ajoute une source Prometheus avec `http://prometheus:9090` et une source Loki avec `http://loki:3100` ; ces adresses sont destinées aux conteneurs, pas au navigateur Windows.
2. Dans **Explore**, sélectionne Prometheus et exécute `up` : `1` indique qu'une cible répond au scrape, `0` qu'il échoue. Dans **Dashboards**, ouvre les tableaux déjà fournis ou crée une visualisation avec cette requête. Une cible absente de la liste n'est pas automatiquement saine.
3. Pour les journaux, sélectionne Loki dans **Explore** et choisis les étiquettes disponibles avant de lancer une recherche. Si tu actives `elk`, connecte-toi à [Kibana](http://kibana.devforge.test), ouvre **Stack Management → Data Views**, crée une vue correspondant aux index réellement présents, puis utilise **Discover**. Si aucun index n'existe, vérifie d'abord la collecte et l'initialisation Elasticsearch plutôt que de supposer que les logs arrivent.
4. Pour une application personnelle, configure son export de métriques, son routage et sa collecte de logs, puis ajoute explicitement les cibles et tableaux nécessaires. DevForge ne surveille pas automatiquement tous les projets. Configure ensuite les destinataires d'alerte dans Alertmanager et teste une notification ; aucune notification externe n'est active par défaut.

### 2.10 Identité avec Keycloak et secrets avec OpenBao

**Keycloak : premier accès et utilisateurs**

1. Démarre `identity` avec ta sélection, par exemple `-Modules 'forgejo,ci,identity,docs-integrated'`. Ouvre [Keycloak](http://keycloak.devforge.test/admin/) ; pour la première initialisation, le nom est `admin` et le mot de passe est la valeur `KEYCLOAK_ADMIN_PASSWORD` du `.env`. Un compte déjà créé conserve ses propres identifiants.
2. Dans la console d'administration, utilise le sélecteur de realm et **Create realm** pour créer `devforge`. Dans **Users → Add user**, crée un utilisateur nominatif, puis dans son onglet **Credentials**, définis un mot de passe temporaire. Teste sa connexion via l'interface du realm. Réserve le compte bootstrap à l'administration et conserve un accès de secours.
3. Le realm seul ne connecte pas Jenkins ou Forgejo. Pour une application donnée, crée sous **Clients → Create client** un client OpenID Connect distinct, avec un identifiant adapté, puis active l'authentification client si l'application l'exige. Renseigne seulement les URL de redirection exactes fournies par cette application et son URL publique HTTPS. Dans l'application, configure l'issuer du realm, le client et son secret, puis teste connexion, déconnexion et refus d'accès. Les champs et URL de retour dépendent du plugin et de la version : aucun plugin ni SSO n'est configuré automatiquement. Ne suppose pas qu'une application prend en charge OIDC sans vérifier ses capacités.

**OpenBao : coffre local de laboratoire**

OpenBao est distinct des modules du CLI principal. Il ne faut initialiser qu'un coffre neuf, jamais un volume existant. Les commandes suivantes lancent le service en HTTP sur la boucle locale :

```powershell
docker compose -f compose.secrets.yaml up -d
docker compose -f compose.secrets.yaml exec openbao bao status
```

Un état non initialisé ou scellé est normal à ce stade. Pour un laboratoire neuf seulement, initialise-le avec cinq fragments et un seuil de trois :

```powershell
docker compose -f compose.secrets.yaml exec openbao bao operator init -key-shares=5 -key-threshold=3
```

Cette commande affiche des secrets uniques : ne l'exécute pas dans une session enregistrée. Conserve les cinq fragments séparément dans des coffres approuvés et le jeton initial dans un emplacement distinct. Ne les mets pas dans `.env`, Git, une capture ou Jenkins. Ensuite, lance la commande ci-dessous **trois fois**, en saisissant chaque fois un fragment différent au prompt, puis vérifie l'état :

```powershell
docker compose -f compose.secrets.yaml exec openbao bao operator unseal
docker compose -f compose.secrets.yaml exec openbao bao status
```

Ouvre [OpenBao local](http://localhost:8200/ui/) et utilise le jeton initial seulement pour créer les politiques et accès d'administration nécessaires. Après un redémarrage, le coffre peut devoir être déverrouillé à nouveau ; ne relance pas `operator init`. L'import des secrets DevForge et l'accès de Jenkins demandent des politiques et identités dédiées : aucun secret n'est migré automatiquement. Le script `secrets.ps1 up` existant démarre actuellement `all`, y compris Bitbucket ; ne l'utilise pas pour une sélection Forgejo sans vérifier ce comportement. Ne nettoie pas `.env` avant d'avoir validé la migration, les accès runtime et une restauration.

La production doit utiliser une infrastructure et un DNS adaptés, HTTPS avec certificats approuvés, comptes dédiés et sauvegardes testées. La stack locale et ses exemples HTTP ne constituent pas une recette de production validée : voir le point 3 ci-dessous.

## 3. Préparer la production

**Cette archive est une candidate et n'est pas une installation de production prête à exposer.** Le mode local publie HTTP uniquement sur la boucle locale et repose sur des valeurs et noms d'exemple. Préparer une infrastructure distincte avant mise en service :

1. Choisir les modules, dimensionner CPU, RAM et stockage, et verrouiller les versions et empreintes des images ; vérifier leurs licences et cycles de support. Le démarrage de tous les modules à la fois peut dépasser les ressources d'un poste.
2. Configurer un vrai DNS, des certificats et CA approuvés, et une terminaison HTTPS ; le mode `-Tls` exige des certificats couvrant les noms des services sélectionnés, dont Forgejo. Les ports liés à `127.0.0.1` nécessitent une architecture d'accès adaptée pour les utilisateurs distants. N'ouvrez pas directement les interfaces d'administration.
3. Créer des comptes nominatifs, rôles minimaux et MFA ; configurer explicitement le SSO Keycloak pour chaque service pris en charge. Ces intégrations ne sont pas activées par défaut. Forgejo v15 ne doit pas faire confiance à tous les proxies ; l'authentification par en-têtes de proxy est désactivée ici.
4. Stocker les secrets selon la politique de l'organisation ; initialiser et qualifier OpenBao si utilisé. Sauvegarder et tester la restauration de PostgreSQL, des volumes Forgejo, Jenkins et autres données, ainsi que des clés et configurations associées. Ne pas utiliser `down -v` sur des données à conserver.
5. Qualifier les flux HTTPS, la récupération après panne, les sauvegardes, les alertes et les droits. Exécuter la CI, rendre son résultat obligatoire dans le dépôt et ajouter les tests de bout en bout manquants avant publication. Les intégrations Forgejo/Jenkins, la migration depuis Bitbucket et l'exploitation multiutilisateur restent à qualifier.

Pour diagnostiquer sans exposer de secrets : `./devforge.ps1 doctor -Modules 'forgejo,ci,docs-integrated'` et `./devforge.ps1 logs -Modules 'forgejo,ci,docs-integrated' -Service forgejo`. Éviter de partager `.env`, `docker inspect` complet ou une configuration Compose non expurgée.

## 4. Liens officiels des services

Ces liens complètent les étapes ci-dessus ; les menus et capacités peuvent varier selon les versions ou éditions installées.

| Service | Documentation officielle |
| --- | --- |
| Forgejo — dépôts, jetons, webhooks | [Guide utilisateur Forgejo](https://forgejo.org/docs/v15.0/user/) · [Dépôts](https://forgejo.org/docs/latest/user/getting-started/first-repository/) · [Webhooks](https://forgejo.org/docs/latest/user/repository/webhooks/) |
| Jenkins — jobs, agents et pipelines | [Guide Jenkins](https://www.jenkins.io/doc/book/) · [Pipeline depuis Git](https://www.jenkins.io/doc/book/pipeline/getting-started/) |
| SonarQube — analyse et Quality Gate | [SonarQube Server](https://docs.sonarsource.com/sonarqube-server/) · [Intégration Jenkins](https://docs.sonarsource.com/sonarqube-server/2025.4/analyzing-source-code/ci-integration/jenkins-integration/key-features) |
| Pulp — paquets et dépôts | [Pulp](https://pulpproject.org/) · [Pulp Python : téléverser et associer un paquet](https://pulpproject.org/pulp_python/docs/user/guides/upload/) |
| Grafana — tableaux et exploration | [Documentation Grafana](https://grafana.com/docs/grafana/latest/) · [Sources de données](https://grafana.com/docs/grafana/latest/datasources/) |
| Prometheus et Alertmanager — métriques et alertes | [Prometheus](https://prometheus.io/docs/introduction/overview/) · [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/) |
| Loki et Alloy — collecte et journaux | [Loki](https://grafana.com/docs/loki/latest/) · [Alloy](https://grafana.com/docs/alloy/latest/) |
| Elasticsearch, Kibana et Logstash — recherche et logs | [Elasticsearch](https://www.elastic.co/docs/) · [Kibana](https://www.elastic.co/guide/en/kibana/current/index.html) · [Logstash](https://www.elastic.co/guide/en/logstash/current/index.html) |
| Keycloak — identité | [Guides Keycloak](https://www.keycloak.org/guides) |
| OpenBao — secrets | [Documentation OpenBao](https://openbao.org/docs/) |
| Traefik — proxy et routage | [Documentation Traefik](https://doc.traefik.io/traefik/) |
| Trivy — analyse de sécurité | [Documentation Trivy](https://trivy.dev/latest/docs/) |
| Arcane — administration Docker | [Documentation Arcane](https://getarcane.app/docs/) |
| Docker et Compose — conteneurs | [Docker](https://docs.docker.com/) · [Compose](https://docs.docker.com/compose/) |
| cAdvisor — métriques de conteneurs | [Documentation cAdvisor](https://github.com/google/cadvisor/tree/master/docs) |
| PostgreSQL — bases de données | [Documentation PostgreSQL](https://www.postgresql.org/docs/17/) |
| uv — projets et dépendances Python | [Documentation uv](https://docs.astral.sh/uv/) |
| Docusaurus — site de documentation | [Documentation Docusaurus](https://docusaurus.io/docs) |
| Bitbucket Data Center — alternative sous licence | [Documentation Bitbucket Data Center](https://confluence.atlassian.com/bitbucketserver/) |

Le portail DevForge, les fichiers de configuration et les scripts propres au projet sont décrits dans les autres pages de cette documentation ; ils ne sont pas des services externes distincts.


## Développer en Python dans le navigateur

Pour utiliser un éditeur et Python sans installer Python sur Windows, suis le [guide du module de développement Python](./24-developpement-python-navigateur.md). Il explique le démarrage, Forgejo, `uv` et la variante facultative VS Code Dev Containers.
