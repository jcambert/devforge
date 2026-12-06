# Qualification v0.3.0

Date : 2026-12-02. Base : archive v0.2.2 fournie dans la conversation.

## Exécuté ici
- 25 tests unittest (dont inventaire Java Jenkins, 8 nouveaux tests de migration et politique de transport sur doubles de test).
- 3 tests HTTP Node du portail, dont entrée OpenBao optionnelle.
- Lecture YAML avec traitement statique de !reset, JSON, SVG, vérification ZIP.

## Non exécuté ici
Docker, Compose et PowerShell ne sont pas installés. Aucun démarrage OpenBao, aucune migration contre un vrai coffre, aucun build Jenkins/Docusaurus et aucune vérification du flux réseau/certificat réel. Le job CI OpenBao ajouté n'a pas été exécuté. Les tags d'images existants ne sont pas requalifiés. L'overlay Docker Secrets et l'ACL NTFS sont expérimentaux. La qualification 0.2.2 reste applicable aux composants historiques.

## Risques et décisions
- Coffre mono-nœud, démarrage indépendant, Shamir 5/3 et déverrouillage manuel, stockage Raft, pas d'auto-unseal.
- HTTP sur loopback pour amorçage de laboratoire ; HTTPS optionnel via Traefik, liaison interne HTTP. Pas de TLS de bout en bout.
- Les secrets sont centralisés mais les applications historiques reçoivent toujours des variables d'environnement lisibles via Docker inspect par un administrateur. Les scripts ne gèrent que les valeurs simples issues de l'initialiseur.
- Le mode `up` du CLI sécurisé est limité au socle complet ; commandes opérationnelles supplémentaires à adapter. Aucun changement de mot de passe des applications ni rotation automatique. Le nettoyage du .env doit être précédé d'une sauvegarde chiffrée et d'une validation réelle. Le nettoyage n'est pas un effacement physique sécurisé.
- Les clés de déverrouillage, jetons initiaux et identités Jenkins ne sont pas provisionnés automatiquement. Pas de secrets réels livrés.
- L'intégration OIDC Keycloak, rotation, PKI, DB dynamique, sauvegardes automatiques, audit ELK et fournisseurs externes sont des travaux futurs.
