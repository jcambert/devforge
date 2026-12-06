---
title: Identité et Keycloak
sidebar_position: 8
---

# Keycloak et SSO

Le service est livré en mode `start` avec HTTP interne derrière Traefik, et base PostgreSQL. Pour les flux OIDC réels, activer HTTPS public et vérifier l'issuer canonique depuis les clients.

Créer le realm `devforge`, groupes développeurs, mainteneurs, opérateurs, administrateurs. Créer un client distinct par application, avec redirect URI exacte et web origins minimales. Activer MFA selon la politique DSI. Conserver un compte de secours local, audité.

| Application | Intégration à mettre en place |
|---|---|
| Jenkins | Plugin OIDC compatible, stratégie de rôles |
| Grafana | Generic OAuth, mapping des rôles |
| Bitbucket | SAML/OIDC selon édition et extensions |
| SonarQube | SAML/OIDC selon édition ou plugin validé |
| Pulp | Mécanisme d'authentification compatible avec plugins/API |
| Kibana | Sécurité Elastic puis SAML/OIDC selon licence |

Ne pas exposer une interface sans contrôle d'accès. Aucune fédération LDAP/AD, aucun client OIDC et aucun SSO global n'est activé automatiquement. Tester déconnexion, rotation des secrets, expiration, refus d'accès et comptes de service.
