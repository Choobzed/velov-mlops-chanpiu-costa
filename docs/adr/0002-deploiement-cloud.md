# ADR-0002 : servir l'API sur AWS avec ECS Fargate

- Statut : accepté
- Date : 08/12/2026
- Auteurs : binôme b06 (Estéban Costa, Fabien Chan Piu) ; rédigé avec l'aide d'une IA (Claude, Anthropic)

## Contexte

L'API Vélo'v tourne sur la VM de l'école (S2 à S6). On veut la même API dans le cloud, sans
dépendre de la VM : même image Docker, modèle champion lu depuis S3, joignable depuis la salle.

Contraintes :
- **usage** : des prédictions à la demande, à l'heure (une observation par station et par heure),
  avec une attente courte pour l'usager (SLO : p95 < 200 ms) ;
- **existant** : une image Docker déjà construite et testée (S2), un modèle qui se charge en moins
  d'une seconde, une API FastAPI qui garde le modèle en mémoire ;
- **compétences et délai** : un TP de quelques heures, sans gestion de serveurs ;
- **coût** : compte d'essai, budget surveillé ; le service doit pouvoir être mis à 0 ;
- **compte** : région imposée `eu-north-1` (les autres sont refusées par une SCP de l'organisation).

## Options envisagées

| Option | Avantages | Inconvénients |
|---|---|---|
| **A. ECS Fargate** (une tâche, image Docker) | Même image qu'en S2, rien à réécrire ; aucun serveur à gérer ; modèle chargé une fois et gardé en mémoire ; mise à 0 en une commande | Facturé au temps allumé, même sans trafic ; IP publique qui change à chaque redémarrage (pas de répartiteur) ; une IPv4 payante par tâche |
| **B. AWS Lambda** (une fonction par appel) | Facturé à l'appel, gratuit sans trafic ; mise à l'échelle automatique | Démarrage à froid : le modèle et les librairies (scikit-learn, pandas) sont rechargés après chaque période d'inactivité, ce qui menace le p95 ; taille de paquet et image à adapter ; code à restructurer en gestionnaire de fonction |
| **C. Batch horaire** (tâche planifiée qui écrit les prédictions de l'heure sur S3) | Le moins cher : quelques minutes de calcul par heure ; pas de port ouvert | Pas d'API : on ne peut pas interroger une station à la demande ; prédictions figées entre deux passages ; ne répond pas au besoin du TP |
| D. EC2 (une machine virtuelle) | Contrôle total, prix à l'heure bas | Système à installer, patcher et surveiller : c'est la VM de l'école, en plus cher à gérer |

## Décision

Nous retenons **A, ECS Fargate**, parce que c'est la seule option qui sert **la même image** que
sur la VM, avec une **API à la demande** et **sans serveur à gérer**. Le modèle est chargé une fois
au démarrage de la tâche, puis gardé en mémoire : chaque requête ne paie que le calcul
(≈ 10 ms dans l'API, 58 ms de p50 vu de la salle, réseau compris ; voir `docs/couts.md`).

Lambda est écartée à cause du démarrage à froid et de la réécriture qu'elle demande. Le batch est
écarté parce qu'il ne répond pas au besoin d'une prédiction à la demande. Il resterait pertinent
en complément, pour précalculer les prédictions de toutes les stations chaque heure (Should du TP7).

## Conséquences

- **Plus facile** : déployer une nouvelle version = pousser une image taguée par le commit, puis
  mettre à jour la définition de tâche ; le modèle change sans reconstruire l'image (nouveau
  dossier `models/v<N>` sur S3, nouvelle valeur de `MODEL_URI`).
- **Sécurité** : aucune clé dans l'image ni dans la définition de tâche ; la tâche lit seulement
  `models/` dans son bucket (rôle de tâche) ; le port 8000 n'est ouvert qu'à l'IP de la salle.
- **À surveiller** : la tâche coûte tant qu'elle tourne, même sans trafic : service remis à
  `desired-count 0` en fin de séance ; alerte de budget active. L'IP change à chaque redémarrage
  (`scripts/task_ip.sh`). Les prédictions ne sont pas enregistrées (pas de PostgreSQL dans le cloud),
  donc pas de surveillance de la dérive comme au TP6.
- **Limites connues** : une seule tâche, dans une seule zone ; pas de HTTPS ni de répartiteur
  (TP8). La capacité maximale d'une tâche à 0,5 vCPU n'est pas encore mesurée (paliers à faire).

## Ce qui ferait changer la décision

- **Trafic très faible et irrégulier** (quelques appels par jour) : le coût fixe de Fargate
  (tâche + IPv4 allumées en continu) dépasserait celui de Lambda ; Lambda redeviendrait intéressante
  si le démarrage à froid restait sous le SLO.
- **Seules des prédictions horaires pour toutes les stations sont utiles** (affichage, pas de
  requête à la demande) : le batch horaire suffirait, pour une fraction du coût.
- **Trafic élevé et stable, plusieurs tâches en continu** : un répartiteur de charge devient
  nécessaire, et EC2 (ou des Savings Plans) pourrait coûter moins cher que Fargate.
- **Besoin d'une adresse fixe et du HTTPS** : ajout d'un ALB devant les tâches (coût horaire en plus).
