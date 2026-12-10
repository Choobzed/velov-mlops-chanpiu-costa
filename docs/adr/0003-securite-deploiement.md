# ADR-0003 : sécuriser le déploiement (secrets, clé d'API, moindre privilège)

- Statut : accepté
- Date : 10/12/2026
- Auteurs : binôme b06 (Estéban Costa, Fabien Chan Piu) ; rédigé avec l'aide d'une IA (Claude, Anthropic)

## Contexte

À la fin du TP7, l'API tourne sur la VM et sur Fargate, mais n'importe qui sur le réseau autorisé
peut appeler `/v1/predict`. Trois risques à traiter :

1. un secret (mot de passe, clé AWS, clé TLS) qui finit dans git ou dans l'image Docker ;
2. une API ouverte à tous : abus, coût, données de prédiction polluées (cf. TP6, lignes Locust) ;
3. des droits trop larges : un conteneur compromis qui lit ou modifie tout le compte.

## Options envisagées

| Sujet | Option | Avantages | Inconvénients |
|---|---|---|---|
| Authentification | A. Clé d'API (en-tête `X-API-Key`) | simple, une ligne côté client, testable | clé partagée, pas d'identité par utilisateur, rotation manuelle |
| | B. OAuth2 / JWT | identité, expiration, scopes | fournisseur d'identité à gérer, hors périmètre |
| | C. Restriction réseau seule (security group, proxy) | déjà en place | protège le réseau, pas l'application ; insuffisant seul |
| Stockage de la clé (cloud) | A. Variable en clair dans la définition de tâche | immédiat | lisible par quiconque lit la définition de tâche, versionnée en clair |
| | B. Secrets Manager, injecté par ECS | chiffré (KMS), accès tracé, rotation possible | ~0,40 $/secret/mois, un droit IAM de plus |
| | C. Clé dans l'image | aucun | toute personne qui tire l'image a la clé : exclu |

## Décision

- **Clé d'API (A)**, exigée sur toutes les routes `/v1` ; `/health` et `/ready` restent ouvertes
  (sondes de Docker, de Fargate et de la CI, elles ne révèlent rien). Comparaison en temps
  constant (`hmac.compare_digest`). **Fermé par défaut** : sans clé configurée, `/v1` répond 503.
- **Une clé par environnement** : secret Docker sur la VM (`secrets/api_key`, ignoré par git,
  `API_KEY_FILE`) ; Secrets Manager dans le cloud (`velov/b06/api-key`, injecté dans `API_KEY`
  par ECS au démarrage). La clé de la VM est refusée par Fargate, et inversement.
- **Aucun secret dans le dépôt ni dans l'image**, vérifié par la CI : gitleaks sur tout
  l'historique, et gitleaks sur le système de fichiers de l'image construite. `.dockerignore`
  exclut `.env*`, `secrets/`, `certs/`, `deploy/env.sh`, `*.key`, `*.pem`.
- **Moindre privilège** : le rôle d'exécution lit seulement `velov/b06/*` dans Secrets Manager ;
  le rôle de tâche lit seulement `models/*` dans le bucket. Le bucket refuse toute requête hors TLS.

## Conséquences

- Plus facile : savoir qui peut appeler l'API (détenteurs de la clé) ; changer la clé sans
  reconstruire l'image (nouvelle valeur du secret, puis nouveau déploiement).
- Plus difficile : chaque client (Locust, `velov.replay`, curl) doit présenter la clé
  (`VELOV_API_KEY`) ; un oubli de configuration ferme l'API au lieu de l'ouvrir.
- À surveiller : les 401 dans les métriques (tentatives sans clé) ; la clé est partagée, donc
  une fuite oblige à la changer pour tous les clients (procédure dans le runbook, section 9).
- Ce qui ferait changer d'avis : des utilisateurs nommés ou des droits différents par client
  (lecture du modèle vs prédiction) justifieraient OAuth2 / JWT.

## Preuves (10/12/2026)

| Environnement | `/ready` sans clé | `/v1/model` sans clé | mauvaise clé | bonne clé |
|---|---|---|---|---|
| VM (192.168.1.232:8000) | 200 | 401 | 401 | 200 |
| Fargate (eu-north-1) | 200 | 401 | 401 (clé de la VM) | 200 |
