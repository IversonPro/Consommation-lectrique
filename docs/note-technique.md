Note technique — Déploiement, observabilité et résilience de conso-api sur Minikube

Date : 23 décembre 2026 @drizzydanofficiel-source

Environnement : Windows (PowerShell), Docker Desktop / WSL2, Minikube (driver Docker), kubectl, kube-prometheus-stack (namespace monitoring).

1. Contexte et objectif

L'objectif était de déployer l'API FastAPI conso-api sur un cluster Kubernetes local (Minikube), d'exposer les métriques Prometheus sur /metrics, de vérifier le scraping par Prometheus via le ServiceMonitor, puis de visualiser le trafic, la latence et l'état de l'application dans Grafana avant de mesurer le temps de reprise (MTTR) lors d'un rollback.

2. Incidents rencontrés et corrections apportées
A. Déploiement bloqué (ProgressDeadlineExceeded et ImagePullBackOff)
Constat : kubectl rollout status échouait et l'endpoint /metrics retournait 404 Not Found. Les anciens pods restaient actifs (conso-api-bbbcdb87) tandis que le nouveau ReplicaSet (conso-api-67cd7f965f) restait bloqué en ImagePullBackOff.
Cause : le déploiement pointait sur le tag ghcr.io/iversonpro/consommation-lectrique:local, absent du cache Minikube et introuvable sur ghcr.io.
Correction :
Vérification des images présentes dans Minikube avec minikube image ls.
Rollback propre (kubectl rollout undo) puis mise à jour vers le tag SHA déjà présent dans le cluster : ghcr.io/iversonpro/consommation-lectrique:sha-04347d02ca5c6bb7a3c8ab99338f935836b2fcde.
Validation du rollout (2/2 pods Running, 0 redémarrage) et test direct de [http://127.0.0.1:8000/metrics](http://127.0.0.1:8000/metrics) dans un pod (200 OK, métriques Prometheus exposées).
B. Conflits de ports locaux et échec de minikube service --url
Constat : minikube service conso-api --url (port 58085) retournait ERR_CONNECTION_REFUSED, et kubectl port-forward échouait sur les ports 8000 et 3000.
Cause : sous Windows/WSL2, les ports 8000 et 3000 étaient déjà utilisés par wslrelay et com.docker.backend. De plus, la commande de port-forward ciblait le port 8000 alors que le Service conso-api expose un autre port de service.
Correction :
Redirection des port-forward vers des ports locaux libres : 18000 pour l'API et 3001 pour Grafana (kubectl port-forward -n monitoring svc/kube-prometheus-grafana 3001:80).
Vérification du port déclaré sur le Service conso-api pour cibler correctement le port-forward et lancer .\scripts\load.ps1 -Url [http://127.0.0.1:18000](http://127.0.0.1:18000).
C. Accès Grafana et requêtes PromQL
Constat : erreur Login failed sur Grafana et erreur de syntaxe PromQL (unexpected identifier "histogram_quantile").
Cause :
Le mot de passe admin stocké dans le secret Kubernetes kube-prometheus-grafana devait être décodé depuis Base64 ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($p))), et le binaire grafana-cli n'était pas dans le $PATH par défaut du conteneur.
Les trois requêtes de monitoring/grafana-queries.promql avaient été collées dans un seul champ de requête Grafana (A).
Correction :
Connexion établie sur [http://127.0.0.1:3001](http://127.0.0.1:3001) (après gestion du mot de passe via le secret Kubernetes / le binaire complet Grafana).
Séparation des requêtes PromQL en requêtes distinctes (A, B, C) ou panneaux séparés :
Débit HTTP : sum(rate(http_requests_total{job="conso-api"}[1m]))
Latence p95 : histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket{job="conso-api"}[5m])) by (le))
Dernière prédiction : conso_prediction_kwh_last
Export du tableau de bord au format JSON dans monitoring/grafana-dashboard.json.
3. Résultat final et MTTR
État du cluster : deployment/conso-api opérationnel avec 2/2 réplicas disponibles sur l'image sha-04347d02ca5c6bb7a3c8ab99338f935836b2fcde.
Observabilité : métriques exposées sur /metrics, dashboard Grafana fonctionnel et exporté dans monitoring/grafana-dashboard.json.
MTTR mesuré (rollback) : [XX,X secondes] après déploiement volontaire d'une image invalide, attente de 20 s, puis kubectl rollout undo deployment/conso-api et resynchronisation via kubectl apply -f k8s/.
4. Limite connue et amélioration possible

Un kubectl port-forward sous Windows cible un seul pod à la fois : lors d'un rolling update, si ce pod est remplacé, le tunnel se coupe et le script de charge affiche des erreurs temporaires sans que l'API soit réellement indisponible. Pour une démonstration « zéro erreur », le test de charge devrait s'exécuter directement à l'intérieur du cluster en ciblant le Service Kubernetes.


Note technique – Phase 4 : déploiement Kubernetes et supervision
23 déc. 2026 · @Iverson GUIPI
L’API de prévision de consommation électrique est conteneurisée, publiée sur GHCR par la CI, puis déployée sur un cluster Minikube local en 2 réplicas avec rolling update sans indisponibilité et retour arrière en 1,30 s. Cette note décrit ce qui a été fait, ce qui a été mesuré, les incidents rencontrés et leurs résolutions, ainsi que les limites de la démonstration.
Environnement de réalisation
Élément	Valeur
Poste de déploiement	PC Windows 11 Pro 22H2, PowerShell dans VS Code
Conteneurs	Docker Desktop (moteur Linux sous WSL2)
Cluster	Minikube v1.39.0, driver Docker, 2 CPU, 4 Go de mémoire, Kubernetes v1.37.0
Python local	3.14 (poste de développement)
Python CI et image	3.12 (workflow GitHub Actions)
Registre	GHCR, paquet consommation-lectrique, visibilité publique
Dépôt	GitHub public, branche main protégée, PR relues par un autre membre
Le déploiement réel a été exécuté sur ce PC. Aucune machine distante ni cluster cloud n’a été utilisé.
Ce qui a été réalisé
Brique	Réalisation	Preuve
Dépôt et méthode	GitHub Flow, main protégée, check quality-and-build obligatoire	PR #1 et #2 fusionnées, historique de commits
API	FastAPI : /health, /predict (champs hour, temperature, humidity), /metrics	Réponse 200 en local et dans le cluster
Modèle	Entraînement par scripts/train_model.py, porte de qualité sur la MAE	MAE locale de 4,050 kWh pour une limite de 12 kWh
Tests	4 tests pytest, dont l’exposition de /metrics et le cas modèle absent (503)	4 passed en local et en CI
Image	Python slim, utilisateur non root, tag sha-<commit>, jamais latest	whoami renvoie app ; image sha-04347d0 publiée
CI	Ruff, entraînement avec porte de qualité, pytest, build, push GHCR sur main uniquement	Runs CI #1 à #5 dans l’onglet Actions
Kubernetes	Deployment à 2 réplicas, Service NodePort, sondes, ressources	k8s/deployment.yaml, k8s/service.yaml
Charge	Script scripts/load.ps1 qui compte les réponses OK et les erreurs	Sortie console du script
Supervision	Prometheus et Grafana via le chart kube-prometheus-stack ; collecte de /metrics par un ServiceMonitor	À confirmer par les captures (voir la dernière section)
Configuration du déploiement
Le Deployment conso-api utilise l’image ghcr.io/iversonpro/consommation-lectrique:sha-04347d02ca5c6bb7a3c8ab99338f935836b2fcde, la seule version qui expose /metrics.
• Stratégie RollingUpdate avec maxUnavailable: 0 et maxSurge: 1 : un ancien Pod n’est retiré qu’après qu’un nouveau est prêt.
• Sondes readinessProbe et livenessProbe sur /health, port 8000.
• Ressources : requêtes de 100m de CPU et 128 Mi de mémoire, limites de 500m et 512 Mi.
• Service de type NodePort, port 80 vers le port 8000 du conteneur, port nommé http pour le ServiceMonitor.
Résultats mesurés
Mesure	Résultat	Précision
Rolling update sha-04347d0 vers sha-42d2bcd	successfully rolled out	Mesuré sur le cluster
Mauvaise version (sha-inexistant) acceptée par le cluster	Le nouvel Pod ne démarre pas, les anciens restent en service	Observé
kubectl rollout undo suivi de rollout status	1,30 s	Ne couvre que le retour arrière, sans la détection du problème
Charge via kubectl port-forward sur le port 8080	18 requêtes OK, 0 erreur	Hors rolling update, sur un seul Pod
Temps de restauration complet (bout en bout)	À mesurer	Voir la dernière section
Zéro erreur pendant un rolling update avec charge active	À démontrer	Voir la dernière section
Le retour arrière de 1,30 s s’explique par la configuration : le nouvel Pod n’est jamais devenu prêt, donc undo n’a eu qu’à le retirer. Le service est resté disponible sur les anciens Pods pendant l’incident simulé.
Incidents rencontrés et résolutions
Symptôme	Cause identifiée	Résolution
Erreur _distutils_hack à la création du venv	Fichier .pth de setuptools orphelin dans le Python 3.14 global	Avertissement ignoré, puis venv recréé
pip introuvable dans le venv, paquets installés hors du venv	Venv créé à moitié après l’erreur précédente ; la commande pip visait le Python global	Utilisation systématique de python -m pip, venv recréé
Suppression du dossier .venv refusée	Fichiers verrouillés par un terminal et VS Code ouverts	Fermeture des terminaux et de VS Code, puis suppression
pip install -r requirements.txt en échec sur numpy	Pas de paquet précompilé de numpy==2.2.6 pour Python 3.14, compilation impossible, délai dépassé vers pypi.org	Installation de versions récentes sur le poste local, sans modifier requirements.txt
TLS handshake timeout vers ghcr.io	Réseau instable, le port 443 restait joignable	Nouvelle tentative : pull réussi
port is already allocated sur 8000	Autre processus sur le port	Publication de l’image sur le port 8001
Erreur 422 sur /predict	Champ humidity manquant, dow inexistant dans l’API réelle	Requête corrigée avec hour, temperature, humidity
/metrics introuvable (404)	Route absente de la première version de l’API	Ajout de /metrics et des trois métriques Prometheus (PR #2)
Ruff F811	Test test_metrics_exposees ajouté deux fois	Doublon supprimé
Ruff I001	Imports non triés dans scripts/train_model.py	Correction avec ruff check . --fix
Bouton de fusion actif sans relecture	La règle de main n’exigeait pas d’approbation	Activation de l’approbation obligatoire et bypass list vide
Minikube : dockerDesktopLinuxEngine introuvable	Docker Desktop non démarré	Démarrage de Docker Desktop avant Minikube
Nœud NotReady après le démarrage	Initialisation du réseau du cluster	Attente de quelques minutes
Unable to connect to the server: EOF	Serveur d’API du cluster arrêté	Redémarrage du cluster
Minikube : GUEST_PROVISION, read-only file system	Système de fichiers de Docker passé en lecture seule	Redémarrage de Docker Desktop et de WSL, recréation du cluster (à ajuster si la procédure a été différente)
Connexion refusée sur 127.0.0.1:<port>	Tunnel minikube service fermé dès le retour du prompt	Tunnel lancé dans un terminal dédié, puis kubectl port-forward
port 3000 déjà utilisé	Ancien port-forward ou autre programme	Port 3001 pour Grafana
Script de charge sans réponse	URL saisie avec les chevrons < et > autour du port	Commande corrigée avec le numéro de port seul
Image inattendue après un rollout undo	undo revient à la révision précédente, ici l’ancienne image sans /metrics	kubectl apply -f k8s/ pour resynchroniser le cluster avec le dépôt
Choix techniques justifiés
• Tag par SHA de commit : chaque version est unique et traçable, latest ne permettrait ni de savoir ce qui tourne ni de revenir à une version précise.
• maxUnavailable: 0 : le service n’est jamais réduit sous deux Pods prêts pendant une mise à jour.
• Sondes sur /health : un Pod n’entre dans le Service qu’une fois prêt, un Pod bloqué est redémarré.
• Service NodePort : le trafic est réparti entre les Pods, contrairement à un port-forward qui vise un seul Pod.
• /metrics au format Prometheus : predictions_total, prediction_errors_total et prediction_latency_seconds donnent le débit, les erreurs et la latence, trois des quatre signaux d’or.
• Python 3.12 dans la CI et l’image : les versions épinglées de requirements.txt y disposent de paquets précompilés, ce qui évite la compilation et rend le build reproductible.
Limites
• Le cluster est local : il ne reproduit ni la répartition sur plusieurs nœuds, ni la haute disponibilité d’une production.
• Avec le driver Docker sous Windows, l’accès au Service passe par un tunnel ou un port-forward qui doit rester ouvert ; un port-forward se coupe quand le Pod ciblé est remplacé.
• Le compteur d’erreurs ne compte que les pannes du modèle ; les refus de validation (422) n’y figurent pas.
• La détection de dérive du modèle n’est pas couverte par cette phase. L’API peut répondre 200 alors que ses prévisions se dégradent.
• Le déploiement reste manuel (kubectl set image) ; la CI publie l’image mais ne déploie pas.
• Il manque pour une vraie production : déploiement progressif (canary), alertes (Alertmanager), GitOps, gestion des secrets, registre de modèles et ré-entraînement automatique.
À compléter avant la remise
[ ] Capturer la page Status → Targets de Prometheus avec la cible conso-api en état UP
[ ] Capturer le dashboard Grafana (débit, latence p95, erreurs, Pods disponibles) sans mot de passe visible
[ ] Exporter le dashboard en JSON dans monitoring/grafana-dashboard.json
[ ] Mesurer le temps de restauration complet : du set image fautif à la fin du rollout status après undo
[ ] Capturer le terminal de charge avec ERREURS=0 pendant un rolling update
[ ] Supprimer un Pod pendant la charge et noter le comportement
[ ] Renseigner dans data/deployments.csv les heures réelles de commit et de mise en service
[ ] Vérifier que la PR de cette phase est relue par un autre membre avant fusion