== Teardown du binôme b06 dans eu-north-1 (compte <compte>)
-- ECS : service, définitions de tâche, cluster
+ aws ecs update-service --cluster velov-b06 --service api --desired-count 0
+ aws ecs delete-service --cluster velov-b06 --service api --force
+ aws ecs deregister-task-definition --task-definition arn:aws:ecs:eu-north-1:<compte>:task-definition/velov-api-b06:1
+ aws ecs delete-task-definitions --task-definitions arn:aws:ecs:eu-north-1:<compte>:task-definition/velov-api-b06:1
+ aws ecs deregister-task-definition --task-definition arn:aws:ecs:eu-north-1:<compte>:task-definition/velov-api-b06:2
+ aws ecs delete-task-definitions --task-definitions arn:aws:ecs:eu-north-1:<compte>:task-definition/velov-api-b06:2
+ aws ecs delete-cluster --cluster velov-b06
-- ECR : dépôt et images
+ aws ecr delete-repository --repository-name velov-api-b06 --force
-- S3 : toutes les versions, marqueurs de suppression, puis le bucket
{
    "BucketArn": "arn:aws:s3:::velov-models-b06",
    "BucketRegion": "eu-north-1",
    "AccessPointAlias": false
}
+ aws s3api delete-object --bucket velov-models-b06 --key models/v1/metadata.json --version-id null
+ aws s3api delete-object --bucket velov-models-b06 --key models/v1/model.joblib --version-id null
+ aws s3api delete-bucket --bucket velov-models-b06
-- Secrets Manager : velov/b06/*
+ aws secretsmanager delete-secret --secret-id arn:aws:secretsmanager:eu-north-1:<compte>:secret:velov/b06/api-key-K90doU --force-delete-without-recovery
-- IAM : rôles d'exécution et de tâche
+ aws iam detach-role-policy --role-name velov-exec-b06 --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
+ aws iam delete-role-policy --role-name velov-exec-b06 --policy-name lire-secrets-b06
+ aws iam delete-role --role-name velov-exec-b06
+ aws iam delete-role-policy --role-name velov-task-b06 --policy-name lire-modele
+ aws iam delete-role --role-name velov-task-b06
-- CloudWatch Logs
+ aws logs delete-log-group --log-group-name /velov/b06
-- Groupe de sécurité (après l'arrêt des tâches : leur interface réseau le retient)
+ aws ec2 delete-security-group --group-id sg-0f68e90a8e54267ce
== Ce qui porte encore le tag Owner=b06 (l'index de tags peut garder une ressource supprimée quelques minutes)
arn:aws:ecs:eu-north-1:<compte>:task-definition/velov-api-b06:2
arn:aws:ecs:eu-north-1:<compte>:task-definition/velov-api-b06:1
arn:aws:ecs:eu-north-1:<compte>:service/velov-b06/api
arn:aws:ecs:eu-north-1:<compte>:cluster/velov-b06
arn:aws:ecs:eu-north-1:<compte>:task/velov-b06/acd99fddbeb942e9bc0a795d57b6d909
arn:aws:ecs:eu-north-1:<compte>:task/velov-b06/c60c494bbf8e438598c8119a2a218c94
arn:aws:secretsmanager:eu-north-1:<compte>:secret:velov/b06/api-key-K90doU
Vérifier aussi : console Billing (coûts du jour) et IPv4 publiques (EC2 > Network interfaces).
arn:aws:ecs:eu-north-1:<compte>:task-definition/velov-api-b06:2	arn:aws:ecs:eu-north-1:<compte>:task-definition/velov-api-b06:1	arn:aws:ecs:eu-north-1:<compte>:service/velov-b06/api	arn:aws:ecs:eu-north-1:<compte>:cluster/velov-b06	arn:aws:ecs:eu-north-1:<compte>:task/velov-b06/acd99fddbeb942e9bc0a795d57b6d909	arn:aws:ecs:eu-north-1:<compte>:task/velov-b06/c60c494bbf8e438598c8119a2a218c94	arn:aws:secretsmanager:eu-north-1:<compte>:secret:velov/b06/api-key-K90doU

== Vérification directe (10/12/2026, après le teardown) : l'index des tags garde quelques minutes
== des ressources déjà supprimées ; l'état réel de chaque service fait foi.
ecs describe-clusters velov-b06            -> INACTIVE
ecs list-task-definitions velov-api-b06    -> (aucune)
secretsmanager list-secrets velov/b06/     -> (aucun)
s3api head-bucket velov-models-b06         -> 404 Not Found
ecr describe-repositories velov-api-b06    -> RepositoryNotFoundException
