# DevForge 0.4.0 — démarrage et migration

Candidate de qualification, pas de certification production. Sauvegarder les volumes, `.env`, les certificats et clés, la configuration TLS et le coffre OpenBao avant migration. Conserver les noms de projet et volumes. Ne pas utiliser `down -v`. Copier les fichiers locaux personnalisés avec précaution, puis `./devforge.ps1 init`. La nouvelle clé Arcane doit être créée avant le premier démarrage et conservée. Pour un coffre déjà migré, voir le guide Arcane (migration ciblée). Ne pas utiliser le CLI standard pour démarrer la stack si le `.env` a été nettoyé : utiliser `secrets.ps1 up` avec le coffre disponible.

```powershell
.\devforge.ps1 init
.\devforge.ps1 hosts
.\scripts\Configure-Monitoring.ps1 -Tls -Domain devforge.test
.\devforge.ps1 up -Modules all -Tls -Corporate
```

Pour un coffre déjà configuré : ajouter `-Vault` au script de monitoring, vérifier le coffre connecté à edge et déverrouillé, puis `./secrets.ps1 up -Tls -Corporate`. Ajouter les noms au hosts Windows et utiliser un certificat couvrant Arcane. L'agent Jenkins et les métriques hôte restent optionnels. Les nouveaux exporters PostgreSQL nécessitent leurs comptes dédiés et l'overlay optionnel. Voir Docusaurus 18 et 19.
