---
title: Pulp et artefacts Python
sidebar_position: 6
---

# Dépôts d'artefacts

Pulp All-in-One regroupe API, workers, stockage, PostgreSQL et Redis. Vérifier la disponibilité de pulp_python et pulp_container dans `/pulp/api/v3/status/`. Le tag stable peut évoluer ; conserver le digest validé.

```bash
docker compose exec pulp pulpcore-manager reset-admin-password
curl http://pulp.devforge.test/pulp/api/v3/status/
```

Adapter le schéma à HTTPS. Installer le client CLI et son plugin Python depuis un registre approuvé. Configurer le profil CLI et l'authentification avec un compte dédié à la publication. Créer un repository Python, une publication si nécessaire selon plugin, puis une distribution avec un base path dédié (par exemple `python-internal`). Les URL de publication et d'index sont celles retournées par l'API/CLI. Ne pas supposer que l'URL d'upload est celle de téléchargement.

Construire avec `uv build` et contrôler les fichiers avec Twine disponible dans un environnement maîtrisé (par exemple `uv run --locked python -m twine check dist/*` après ajout de `twine` aux dépendances de développement et mise à jour de `uv.lock`). Utiliser l'URL d'upload fournie par Pulp et des credentials Jenkins. Pour la consommation, utiliser l'index privé approuvé et des versions/hash verrouillés. Éviter la confusion de dépendances en contrôlant les sources autorisées. Vérifier upload puis installation dans un venv vide.

OCI : configurer les clés de signature/authentification et la distribution du plugin container selon documentation. Aucun builder OCI n'est livré. Sauvegarder les données, la base et les clés de Pulp ensemble.

[Documentation Pulp](https://pulpproject.org/pulp-oci-images/docs/admin/tutorials/quickstart/).
