# Coûts du déploiement cloud (TP7, EX-22)

Binôme : `b06` · Région : `eu-north-1` (Stockholm, région imposée au compte) · Date de la mesure : `08/12/2026`

> Rédigé avec l'aide d'une IA (Claude, Anthropic) à partir de nos mesures ; estimations à vérifier
> dans l'AWS Pricing Calculator (lien en section 3).

## 1. Mesure

Commande lancée depuis le poste, en salle (Lyon), vers la tâche Fargate (IP publique, port 8000) :

```bash
locust -f loadtest/locustfile.py --headless -u 10 -r 2 -t 2m --host http://$IP:8000 --csv reports/cloud --only-summary
```

Route mesurée : `POST /v1/predict` seule (la ligne Aggregated mélange `/health`).

| | Poste local (TP5) | Fargate (TP7) |
|---|---|---|
| Configuration | Apple M3, API limitée à 1 cœur | 0,5 vCPU / 1 Go, x86, 1 tâche |
| Requêtes | 530 (1 min) | 1 019 (2 min) |
| p50 (ms) | 25 | 58 |
| p95 (ms) | 40 | 82 |
| p99 (ms) | 110 | 180 |
| Débit (req/s) | 9,07 | 8,53 |
| Erreurs (%) | 0 | 0 |

La VM de l'école étant injoignable au TP5, la référence est la mesure locale du TP5, même charge
(10 usagers).

**La latence cloud inclut le trajet réseau salle → Stockholm.** `GET /health`, qui ne fait presque
rien côté serveur, a un p50 de 49 ms : c'est l'ordre de grandeur de l'aller-retour réseau. Sur
`/v1/predict` (p50 58 ms), il reste donc environ 9 à 10 ms de traitement, le même ordre que le
temps mesuré dans l'API au TP5 (`X-Process-Time-Ms` ≈ 10 ms). L'écart avec le local vient du
réseau, pas de l'API. Le débit, lui, est limité par la réflexion des 10 usagers (loi de Little :
au plus 10 / (1 s + 0,06 s) ≈ 9,4 req/s toutes routes), pas par la tâche : cette mesure ne dit pas
la capacité maximale d'une tâche à 0,5 vCPU (à mesurer par paliers, comme au TP5).

## 2. Hypothèses

| Hypothèse | Valeur | Source |
|---|---|---|
| Tâche Fargate | 0,5 vCPU / 1 Go, Linux x86, 1 tâche | deploy/ecs/taskdef.json |
| Facturation Fargate | à la seconde, vCPU-heure + Go-heure, **tant que la tâche tourne, avec ou sans trafic** | page tarifs Fargate |
| Prix vCPU-heure et Go-heure (eu-north-1) | À COMPLÉTER depuis le Pricing Calculator | AWS Pricing Calculator |
| IPv4 publique | 0,005 $/h, tant que la tâche tourne (une IP par tâche) | page tarifs VPC (repère du cours) |
| Stockage ECR | une image (quelques centaines de Mo) | quelques centimes par mois |
| Stockage S3 | le modèle (moins de 1 Mo) | négligeable |
| Journaux CloudWatch | rétention 7 jours, quelques Mo par jour | quelques centimes par mois |
| Heures par mois | 730 h (24 h/24) ; 176 h (8 h × 22 jours ouvrés) | |
| Requêtes | 8,5 req/s mesurées avec 10 usagers, soit ≈ 30 600 par heure | section 1 |

## 3. Estimation (AWS Pricing Calculator)

Lien public de l'estimation : `À COMPLÉTER` (le total est recopié ci-dessous : le lien peut expirer)

Fargate se paie au temps allumé, pas à la requête : tant qu'une tâche suffit, le coût ne dépend
que du nombre d'heures et de tâches. Les trois niveaux de trafic se traduisent donc en heures-tâches.

| Niveau de trafic | Requêtes / mois | Configuration | Coût mensuel |
|---|---|---|---|
| Faible (heures ouvrées) | ≈ 5,4 M (8,5 req/s × 176 h) | 1 tâche, 176 h | À COMPLÉTER |
| Nominal (24 h/24) | ≈ 22 M (8,5 req/s × 730 h) | 1 tâche, 730 h | À COMPLÉTER |
| Pic (doublement) | ≈ 45 M | 2 tâches, 730 h | À COMPLÉTER |

Postes fixes, payés même sans trafic : la tâche allumée elle-même (Fargate facture le temps, pas
les requêtes), son IPv4 publique (0,005 $/h, soit ≈ 3,65 $ par mois et par tâche allumée en
continu), le stockage de l'image sur ECR, le modèle sur S3 et les journaux. Service à 0 tâche :
il ne reste que le stockage (ECR, S3, journaux), quelques centimes.

## 4. Ce qu'on en conclut

Coût pour 1 000 prédictions au niveau nominal : `À COMPLÉTER` (coût mensuel nominal / 22 000).
Décision et alternatives : voir [docs/adr/0002-deploiement-cloud.md](adr/0002-deploiement-cloud.md).
