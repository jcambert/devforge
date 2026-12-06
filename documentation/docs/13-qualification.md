---
title: Qualification et recette
sidebar_position: 13
---
# Qualification v0.2.2

Cette version est une candidate : les validations statiques ne prouvent pas le démarrage des images. Docker est absent et le registre npm est inaccessible dans l’environnement de génération. Les tests Node du portail et Java de l’inventaire Jenkins ont été exécutés localement.

## Verrouillage

```powershell
./devforge.ps1 lock-npm -Modules docs
./devforge.ps1 up -Modules docs
```

Conserver `documentation/package-lock.json`. Le Dockerfile utilise `npm ci` lorsqu'il existe ; à défaut, le premier build utilise `npm install`. Les versions directes sont fixées mais les transitives ne le sont pas avant génération du lock. Ne pas supprimer un lock validé sans procédure de mise à jour.

```powershell
./devforge.ps1 lock-images -Modules all -Tls -Corporate
```

Produit `images.lock.json`, `versions.lock.env` (variables de versions par digest) et `compose.lock.json` (images non construites verrouillées). Pour utiliser ces fichiers dans une qualification complète, après les avoir revus :

```powershell
docker compose --env-file .env --env-file versions.lock.env -f compose.yaml -f compose.tls.yaml -f compose.lock.json up -d --build
```

Le lock est spécifique aux services actifs au moment de sa création. Refaire la résolution avec `-Agent -HostMetrics` après initialisation de l'agent et autorisation des montages pour inclure ces profils. Ne pas réutiliser un override d'un autre ensemble de modules. Les digests des images dérivées doivent aussi être enregistrés dans le registre d'entreprise après build. Les tags fournis sont des candidats, dont certains mobiles ; vérifier les CVE et la compatibilité avant déploiement.

## Recette par incréments

| Lot | Critère d'acceptation |
|---|---|
| Documentation | npm ci, build réussi, page et diagrammes visibles |
| Edge | ping, dashboard via File Provider, DNS, chaîne TLS et redirection ; portail |
| Core | DB healthy, Bitbucket initialisé/licence, clone/push, Pulp status + publication et téléchargement PyPI |
| CI | plugins préinstallés et actifs, lock réel, agent en ligne, exécution Python, rapports JUnit, artefacts |
| Qualité | SonarQube UP, analyse et Quality Gate |
| Sécurité | base Trivy mise à jour, scan et rapport SBOM |
| Identité | découverte OIDC, connexion et contrôle de rôles par application |
| Monitoring | cibles up, logs Docker visibles, dashboard ; cAdvisor si autorisé |
| ELK | init exit 0, connexion Kibana, ingestion et recherche, 401 sans identifiants |
| Exploitation | sauvegarde, restauration en projet isolé, renouvellement CA/TLS |

`smoke` réalise les sondes HTTP des applications exposées, vérifie TLS via la confiance du poste et affiche les conteneurs. Il ne remplace pas les scénarios fonctionnels ci-dessus. Vérifier les logs et l'état des conteneurs non exposés. Le pipeline fourni prévoit les tests statiques, le portail, la configuration Compose, la construction/smoke de Docusaurus et la recette initiale Jenkins/Traefik. Il reste à exécuter. Les autres scénarios sont manuels sur un runner d’entreprise autorisé.
