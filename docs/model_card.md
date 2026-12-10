# Model card : velov-availability

> Template à compléter par le binôme. Mettez-la à jour à chaque nouvelle version du modèle.
> Inspirée de Mitchell et al., "Model Cards for Model Reporting" (2019).

## 1. Identité
- Nom / version :
- Date d'entraînement :
- Responsables (binôme) :
- Emplacement de l'artefact (fichier, registre, image) :

## 2. Usage prévu
- Ce que le modèle prédit :
- Utilisateurs et décisions alimentées :
- Usages hors périmètre (ce qu'il ne faut PAS faire avec ce modèle) :

## 3. Données
- Source, période couverte, volume :
- Découpage entraînement / test (et pourquoi temporel) :
- Limites connues (stations absentes, événements exceptionnels, météo...) :

## 4. Performance
| Métrique | Modèle | Baseline (persistance) | Seuil d'acceptation |
|---|---|---|---|
| MAE (vélos) | | | |

- Performance par segment (heure de pointe, week-end, station) :

## 5. Contrat d'entrée / sortie
- Champs d'entrée, types, bornes :
- Sortie et unité :
- Comportement sur entrée inconnue (nouvelle station...) :

## 6. Risques et limites
- Dérive attendue (saisonnalité, travaux, nouvelles stations) :
- Données personnelles : oui / non, justification :

## 7. Exploitation
- Accès (TP8) : `/v1/predict`, `/v1/predict/batch` et `/v1/model` exigent une clé d'API (`X-API-Key`), une clé par environnement (VM : secret Docker ; cloud : Secrets Manager). Voir ADR-0003 et runbook, section 9.
- Le modèle servi dans le cloud est lu depuis S3 par un rôle qui ne peut lire que `models/*` ; le bucket refuse les accès hors TLS.
- Latence cible :
- Fréquence de réentraînement prévue :
- Lien vers le runbook :
