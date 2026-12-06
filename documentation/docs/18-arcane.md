---
sidebar_position: 18
---
# Arcane — Administration Docker

Arcane v3.2.1 est ajouté derrière Traefik, sur `https://arcane.devforge.test`. Ajouter ce nom au fichier hosts et vérifier le SAN du certificat. Le CLI `init` génère `ARCANE_ENCRYPTION_KEY` sans modifier les secrets précédents. Le mapping OpenBao inclut cette nouvelle clé : importer et vérifier avant de nettoyer le `.env`. Si le fichier est déjà nettoyé, utiliser la procédure de migration ciblée ci-dessous.

```powershell
.\devforge.ps1 init
.\devforge.ps1 up -Modules arcane -Tls -Corporate
```

Première connexion : utilisateur `arcane`, mot de passe généré par Arcane. Le lire sur un terminal privé puis le changer immédiatement :

```powershell
docker compose -f compose.arcane.yaml exec arcane cat /app/data/initial-admin-password
```

Ne pas diffuser le résultat. Sauvegarder la clé de chiffrement et le volume `arcane-data` ensemble. Ne jamais régénérer cette clé sur une instance existante. Pour un coffre déjà migré, créer l'entrée KV `devforge/infrastructure/arcane-encryption-key` via l'interface OpenBao, champ `value`, à partir de la nouvelle valeur locale ; ne pas relancer la migration globale sur un `.env` vide. Vérifier la concordance avant de retirer la valeur locale.

## Périmètre et sécurité

Le volume `arcane-projects` est réservé aux nouveaux projets Arcane ; le dossier DevForge existant n'est pas monté, afin de ne pas exposer ses fichiers et secrets. Arcane peut néanmoins administrer les conteneurs visibles sur Docker. La gestion du projet DevForge lui-même reste au CLI. Le socket Docker confère des privilèges équivalents à une administration de l'hôte Docker. Accès local uniquement via Traefik, comptes administrateurs habilités, aucun accès public. Auto-update et auto-heal désactivés explicitement. Les options OIDC et le proxy de socket doivent être qualifiés avant activation. La CA d'entreprise est injectée dans l'image sans téléchargement de paquets ; vérifier l'accès aux registres avec le Docker Engine, qui possède son propre magasin de confiance.

Documentation officielle : [Installation](https://getarcane.app/docs/get-started/installation), [SSO](https://getarcane.app/docs/access/sso), [Socket proxy](https://getarcane.app/docs/security/socket-proxy).
