---
title: Gestion des secrets OpenBao
sidebar_position: 17
---

# DevForge 0.3.0 — Secrets

![Architecture des secrets](/img/secrets.svg)

Le coffre-fort est un module indépendant, avec stockage Raft persistant et chiffrement au repos. Il n'est pas en mode dev. La stack historique reste compatible. Les applications historiques reçoivent encore certains secrets dans leur environnement Docker : un administrateur Docker peut les consulter. Le coffre-fort ne supprime pas cette limite. Aucun jeton racine ni clé de déverrouillage n'est inclus.

## Installation locale (laboratoire)

Depuis PowerShell 7, dans le nouveau répertoire contenant votre `.env` historique et vos certificats :

```powershell
.\devforge.ps1 init
docker compose -f compose.secrets.yaml up -d
```

Ne pas utiliser `--wait` avant le déverrouillage. UI : http://localhost:8200/ui/ (HTTP loopback uniquement). Le port ne doit jamais être publié sur toutes les interfaces. En entreprise, préférer HTTPS et valider l'architecture avec la DSI. Les communications internes Traefik/OpenBao restent HTTP dans ce laboratoire.

```powershell
docker compose -f compose.secrets.yaml exec openbao bao operator init -key-shares=5 -key-threshold=3
```

**Attention : cette commande affiche des secrets uniques.** Ne pas l'exécuter dans une session enregistrée. Répartir les cinq fragments Shamir entre dépositaires distincts dans des coffres approuvés ; conserver le jeton initial dans un coffre séparé. Pour une PKI d'entreprise, préférer les options PGP d'initialisation documentées par OpenBao. Ne jamais copier les fragments dans `.env`, Git, Jenkins ou les logs.

Exécuter trois fois la commande suivante avec trois fragments différents, saisis au prompt :

```powershell
docker compose -f compose.secrets.yaml exec openbao bao operator unseal
docker compose -f compose.secrets.yaml exec openbao bao status
```

Après tout redémarrage du coffre, refaire le déverrouillage. Ne jamais relancer `operator init` sur un coffre existant.

## Amorçage des politiques

Entrer dans le conteneur (`docker compose -f compose.secrets.yaml exec openbao sh`) puis saisir le jeton initial sans l'inscrire dans l'historique :

```sh
read -rs BAO_TOKEN; export BAO_TOKEN; echo
bao secrets enable -path=devforge kv-v2
bao audit enable file file_path=/openbao/logs/audit.json
bao policy write devforge-runtime /openbao/policies/runtime.hcl
bao policy write devforge-migration /openbao/policies/migration.hcl
bao policy write devforge-jenkins-example /openbao/policies/jenkins-example.hcl
bao token create -policy=devforge-migration -ttl=30m
bao token create -policy=devforge-runtime -ttl=1h
unset BAO_TOKEN
exit
```

Ces opérations d'amorçage sont à effectuer une seule fois (les créations de jetons peuvent être répétées). Les jetons affichés sont sensibles. Utiliser un jeton de migration temporaire pour les étapes suivantes et un jeton runtime à lecture seule pour le démarrage. Configurer un administrateur non-root avant de révoquer le jeton initial ; ne pas le révoquer prématurément. Les deux politiques d'infrastructure ne donnent aucun droit sur les projets. La politique de migration autorise des mises à jour via l'API, mais le CLI utilise CAS=0 et refuse tout écrasement. Les jetons expirent ; organiser leur renouvellement par un opérateur habilité.

## HTTPS via Traefik

Démarrer Traefik dans la stack principale, installer le certificat serveur couvrant `secrets.devforge.test` et l'autorité approuvée sur Windows. Ajouter le domaine au fichier hosts. Ensuite :

```powershell
docker compose -f compose.secrets.yaml -f compose.secrets-tls.yaml up -d
```

Le coffre peut se resceller lors de cette recréation. Le déverrouiller à nouveau. URL : https://secrets.devforge.test/ui/. Le réseau `devforge-edge` doit exister. Le port loopback HTTP reste présent ; ne pas l'utiliser hors laboratoire. Le portail peut afficher OpenBao en ajoutant `-f compose.secrets-portal.yaml` au Compose principal (uniquement après activation HTTPS et avec la même configuration TLS). Le certificat doit être approuvé par le client ; aucune désactivation TLS.

## Migration non destructive

Sauvegarder le `.env` dans un emplacement chiffré hors projet, ainsi que les volumes et certificats. Les secrets existants ne sont pas modifiés dans les applications. Les scripts acceptent les valeurs simples générées par DevForge ; les valeurs complexes/quotées sont refusées pour éviter une interprétation divergente de Compose. Aucun Python local n'est requis.

```powershell
.\secrets.ps1 migrate
.\secrets.ps1 verify
.\secrets.ps1 up -Tls -Corporate
```

Pour le laboratoire HTTP local seulement, ajouter `-Url http://localhost:8200 -LocalHttp` aux commandes. Les scripts demandent le token sans affichage. `migrate` et `verify` attendent les valeurs existantes dans `.env`. `up` lit le coffre et passe les valeurs en mémoire à la commande DevForge. Utiliser le jeton runtime. Vérifier les applications et leurs données avant nettoyage :

```powershell
.\secrets.ps1 clean
```

La commande exige la confirmation `EFFACER`, relit les secrets et vide seulement les valeurs correspondantes (les clés restent présentes pour empêcher leur régénération par `init`). Le nettoyage ne garantit pas l'effacement physique des anciennes données sur disque ni dans les sauvegardes. Une fois nettoyé, utiliser `secrets.ps1 up` plutôt qu'un Compose direct. Ajouter `-Agent` uniquement si le secret agent a été importé. Le coffre doit rester disponible pour recréer les services ; des conteneurs déjà démarrés conservent leurs valeurs. Les autres commandes Compose peuvent aussi nécessiter les variables : utiliser `docker ps`, `docker logs` ou les commandes ciblées ne nécessitant pas d'interpolation ; la prise en charge complète du CLI sécurisé est à étendre.

Alternative Python (optionnelle) : `python scripts/devforge_secrets.py migrate`, `verify`, `up --tls --corporate`, `clean`. Ajouter `--url http://localhost:8200 --local-http` pour le laboratoire. Les CA du répertoire `certs/ca` sont intégrées à la validation Python ; PowerShell utilise le magasin système.

## Jenkins / AppRole

Créer un AppRole par projet et environnement. Exemple dans le shell OpenBao avec un jeton administrateur :

```sh
bao auth enable approle
bao write auth/approle/role/jenkins-example token_policies=devforge-jenkins-example token_ttl=10m token_max_ttl=30m secret_id_ttl=24h
bao read auth/approle/role/jenkins-example/role-id
bao write -f auth/approle/role/jenkins-example/secret-id
```

Créer `devforge/projects/example/development/demo` avec une clé `value` depuis l'UI. Créer deux credentials Jenkins de type Secret Text, limités au dossier du projet : `bao-example-role-id` et `bao-example-secret-id`. Le pipeline `examples/Jenkinsfile.openbao` utilise l'API HTTPS et révoque son jeton de session. L'agent doit faire confiance à la CA du certificat serveur. Le label `python` est à adapter au nœud. Ne pas exposer les credentials à des builds non fiables. Le SecretID doit être renouvelé avant expiration. Le plugin Jenkins Vault n'est pas nécessaire pour cet exemple.

## Docker Secrets (option expérimentale)

`compose.secrets-files.yaml` illustre les interfaces natives de PostgreSQL et Grafana. Il nécessite Compose récent avec `!reset`, les quatre fichiers `.runtime-secrets/` provisionnés par un administrateur, et les autres valeurs d'interpolation toujours présentes. Ce mode n'est pas activé par le CLI et n'est pas testé avec Docker. Les fichiers restent en clair sur l'hôte ; permissions adaptées aux utilisateurs des conteneurs indispensables. Il ne faut pas changer le mot de passe PostgreSQL par simple modification de fichier sur une base existante. Ne pas utiliser cette option avant qualification.

## Sauvegarde et exploitation

Avec un jeton disposant des droits de snapshot, `bao operator raft snapshot save /tmp/devforge.snap` dans le conteneur, puis `docker compose -f compose.secrets.yaml cp openbao:/tmp/devforge.snap CHEMIN_DESTINATION` vers un stockage chiffré approuvé (remplacer la destination). Supprimer la copie temporaire après vérification. Restaurer sur une instance isolée avant de considérer la sauvegarde valide. Conserver les clés de déverrouillage séparément. Le journal d'audit persiste dans le volume `bao-audit`; prévoir rotation et collecte sécurisées. Ne pas supprimer les volumes avec `down -v`.

## Limites et suite

Candidat de qualification mono-nœud : OIDC Keycloak, rotation coordonnée des mots de passe, secrets DB dynamiques, PKI, auto-unseal, sauvegarde automatique, collecte ELK et intégration de coffres externes restent à réaliser. Le mode runtime ne supprime pas la visibilité via Docker inspect. Les permissions NTFS et l'homologation restent sous responsabilité de l'opérateur. Voir [documentation OpenBao](https://openbao.org/docs/).

Le script facultatif `scripts/Protect-Secrets.ps1` applique une ACL NTFS limitée au compte courant (ou chmod 600 sous Linux). Exécuter d'abord `-WhatIf`, puis appliquer si la politique DSI l'autorise. Il ne chiffre pas le fichier et ne remplace pas BitLocker ou le coffre ; il peut empêcher les comptes de service de lire ce fichier. À qualifier sous Windows avant utilisation.
