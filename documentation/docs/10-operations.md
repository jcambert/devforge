---
title: Exploitation et sauvegardes
sidebar_position: 10
---

# Exploitation

```bash
docker compose ps
docker compose logs --tail=100 jenkins
docker compose stats # utiliser docker stats si cette commande Compose n’existe pas
docker compose stop
```

Utiliser `docker stats` pour la consommation. Garder les mêmes fichiers `-f` qu'au démarrage. Sauvegardes : planifier des dumps PostgreSQL pour chacune des trois bases, exports/configurations applicatives et snapshots des volumes selon procédure éditeur. Pulp nécessite une sauvegarde cohérente de sa base interne, du stockage et de ses clés. Jenkins nécessite JENKINS_HOME, y compris secrets, avec protection forte. ELK : snapshots natifs. Tester la restauration dans un projet isolé.

Exemple de dump logique Linux (mot de passe déjà configuré dans le conteneur) :

```bash
mkdir -p backups
docker compose exec -T bitbucket-db pg_dump -U bitbucket -Fc bitbucket > backups/bitbucket.dump
```

Sous Windows utiliser WSL/bash pour éviter les transformations de flux binaires PowerShell anciennes versions. Ne pas sauvegarder les volumes actifs par simple copie sans cohérence. Chiffrer les sauvegardes, fixer RPO/RTO et tester régulièrement.

Mises à jour : inventorier les digests, lire les matrices de compatibilité, sauvegarder, tester en staging, migrer et valider avant production. Les tags mobiles et les versions exemples sont des points de départ, pas une nomenclature certifiée.
