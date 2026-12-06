# DevForge — guide d'utilisation

Le guide illustré de démarrage, de connexion aux services et de préparation de production est disponible dans la documentation : `documentation/docs/22-utiliser-stack.md`. Pour l'ouvrir dans le navigateur, lancez `./devforge.ps1 up -Modules docs`, puis ouvrez http://localhost:3000.

Forgejo est un module optionnel : `./devforge.ps1 init`, puis `./devforge.ps1 up -Modules 'forgejo,ci,docs-integrated'`. Le module `core` et la sélection `all` démarrent encore Bitbucket ; choisissez les modules explicitement pour l'éviter.
