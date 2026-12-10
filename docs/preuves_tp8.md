# TP8, étape 4 : preuves (10/12/2026, binôme b06, eu-north-1)

## Bucket verrouillé : refus hors TLS (policy `deploy/s3/bucket-policy.json`)

`aws s3 ls s3://velov-models-b06/models/ --endpoint-url http://...` (HTTP) :

```
aws: [ERROR]: An error occurred (AccessDenied) when calling the ListObjectsV2 operation: User: arn:aws:iam::<compte>:user/esteban-cli is not authorized to perform: s3:ListBucket on resource: "arn:aws:s3:::velov-models-b06" with an explicit deny in a resource-based policy
```

Même commande en HTTPS :

```
                           PRE v1/
```

Blocage de l'accès public activé (`put-public-access-block`, les quatre options à true).

## Rôle de tâche `velov-task-b06` : moindre privilège, prouvé par des refus

`aws iam simulate-principal-policy` (contexte `aws:RequestedRegion=eu-north-1`, sans lui la SCP de région
de l'organisation refuse tout et masque la policy du rôle) :

```
s3:GetObject	allowed
s3:PutObject	implicitDeny
s3:DeleteObject	implicitDeny
secretsmanager:GetSecretValue	implicitDeny
```

Lecture : le rôle lit le modèle (`models/*`), ne peut ni l'écrire ni le supprimer, et ne lit pas le secret
de la clé d'API (seul le rôle d'exécution `velov-exec-b06` le peut, pour l'injecter au démarrage).

## Clé d'API sur Fargate

`/ready` sans clé 200 · `/v1/model` sans clé 401 · avec la clé de la VM 401 · avec la clé de Secrets Manager 200.
La définition de tâche ne contient que l'ARN du secret, jamais sa valeur.
