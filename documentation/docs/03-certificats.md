---
title: Réseau et certificats
sidebar_position: 3
---
# Confiance TLS d'entreprise

![Confiance TLS](/img/trust.svg)

Deux sujets indépendants : CA du proxy sortant, certificat serveur entrant. Demander à la DSI les CA publiques, le proxy approuvé, les DNS, le certificat serveur et les règles de sortie. Ne jamais demander la clé privée d'une CA.

## Hôte et Docker

Importer les CA approuvées dans le magasin de confiance Windows (selon politique DSI), configurer Docker Desktop et le proxy, puis redémarrer Docker. Pour Linux, magasin système et proxy du daemon. Pour un registre privé : `/etc/docker/certs.d/REGISTRY/ca.crt`. Les variables `.env` n'agissent pas sur le daemon ni sur les pulls de BuildKit. Tester un `docker pull` avant toute construction.

## Conteneurs

Placer un certificat CA PEM par fichier `.crt` dans `certs/ca/`. Le script commun `scripts/install-ca.sh` détecte Debian/RHEL et prépare le répertoire avant import ; aucune installation réseau avant confiance. Si l'image ne fournit pas d'utilitaire CA, le build échoue explicitement : préparer une image approuvée plutôt que désactiver TLS.

| Service | Mécanisme |
|---|---|
| Jenkins, agent, Bitbucket, SonarQube | CA système + keytool Java |
| Pulp | CA système RHEL et bundle Requests |
| Docusaurus | CA système Debian, npm et Node |
| Keycloak | KC_TRUSTSTORE_PATHS |
| Trivy | Bundle public + CA supplémentaires, SSL_CERT_FILE |
| Grafana, Elastic, Alloy | Flux internes HTTP ; CA pour destinations externes à qualifier séparément |

Configurer `DEVFORGE_HTTP_PROXY`, `DEVFORGE_HTTPS_PROXY`, `DEVFORGE_NO_PROXY` dans `.env`. Le CLI transmet les arguments proxy prédéfinis de Docker aux builds et complète les exclusions internes. En Compose direct, Docker Desktop gère normalement les arguments proxy ; ajouter `-f compose.proxy.yaml` à la commande complète uniquement si les variables proxy DevForge doivent être transmises explicitement. Cet override remplace les paramètres automatiques, y compris par des valeurs vides. Pour Java, configurer le proxy dans chaque application et `http.nonProxyHosts` selon les règles de l'entreprise. Ne pas mettre les identifiants dans un Dockerfile ou un dépôt Git.

## HTTPS entrant

Déposer `certs/tls/server.crt` (certificat serveur + intermédiaires) et `certs/tls/server.key`. SAN : tous les noms publics ou wildcard du domaine (inclure portal et, si activés, prometheus, alloy et cadvisor). Les CA qui signent ce certificat doivent être reconnues par le navigateur et les clients internes. Ne jamais copier la clé dans une image Docker.

```powershell
Copy-Item traefik/dynamic/tls.yaml.example traefik/dynamic/tls.yaml
./devforge.ps1 preflight -Modules edge -Tls -Corporate
./devforge.ps1 up -Modules edge -Tls -Corporate
./devforge.ps1 smoke -Modules edge -Tls -Corporate
```

Traefik écoute sur 80, 443, 8080 (loopback hôte), redirige HTTP vers HTTPS en mode TLS et utilise `websecure`. Le wrapper force `PUBLIC_SCHEME`, `PUBLIC_PORT`, `PUBLIC_SECURE`, `PUBLIC_ENTRYPOINT`. En mode Compose direct, l'override TLS complet impose aussi les paramètres des routeurs/applications. Vérifier le SAN, la correspondance clé/certificat et l'expiration avec les outils PKI de la DSI. `smoke` vérifie la chaîne lors des connexions aux services (sans désactiver TLS). Le test edge contrôle le ping HTTP et la route HTTPS du portail.

Ne jamais utiliser `curl -k`, `strict-ssl=false` ni `NODE_TLS_REJECT_UNAUTHORIZED=0`. Pour renouveler la paire serveur, redémarrer/recharger Traefik et vérifier toutes les routes. Les flux internes ne sont pas chiffrés par la seule terminaison TLS du proxy.

Sources : [Docker CA](https://docs.docker.com/engine/network/ca-certs/), [Traefik TLS](https://doc.traefik.io/traefik/reference/routing-configuration/http/tls/tls-certificates/).
