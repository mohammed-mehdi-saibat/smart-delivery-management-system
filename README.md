# SDMS · Smart Delivery Management System

**SmartLogi** est une entreprise marocaine de livraison de colis. SDMS est son API REST pédagogique. Elle relie la demande d’un expéditeur, la tournée du livreur et le suivi proposé au destinataire. Chaque changement réel de statut laisse une trace consultable.

[Installation](#installation-sous-windows) · [Docker](#exécution-dans-docker) · [Postman](#démonstration-postman) · [Captures](#captures-de-lapplication) · [Tests](#tests-et-validation)

## Démarrage rapide

Sous Windows, ouvrir PowerShell à la racine du dépôt. Docker Desktop doit être actif en mode Linux avec Compose v2. Préparer une fois le fichier `.env`, Python 3.12 et l’environnement `.venv` avec `requirements-dev.txt` en suivant l’[installation sous Windows](#installation-sous-windows).

```powershell
.\launch.ps1
```

Le lanceur vérifie les dépendances, attend PostgreSQL, applique les migrations puis ouvre [Swagger UI](http://127.0.0.1:8001/docs). SDMS s’exécute directement avec Python, sans construire l’image Docker de l’API. Si SDMS répond déjà sur le port 8001, le lanceur réutilise cette instance.

- **Arrêt** — Appuyer sur **Ctrl+C** dans le terminal qui a démarré l’API. Une instance déjà active reste sous le contrôle de son terminal d’origine. Les conteneurs restent disponibles.
- **Chatbot facultatif** — Le lanceur peut démarrer le conteneur existant `relay-desk-inference-1`. Il attend jusqu’à deux minutes que le modèle configuré (`support-qlora` par défaut) soit disponible. En cas d’indisponibilité, un avertissement apparaît et la gestion des livraisons reste accessible.

Pour exécuter uniquement la suite complète sur des bases PostgreSQL temporaires, utiliser un compte local autorisé à créer des bases.

```powershell
.\launch.ps1 -Test
```

Ce mode ne lance ni l’API ni Relay Desk. Il ne migre pas la base de développement et renvoie le code de sortie de pytest.

## Parcours métier

| Besoin | Opérations disponibles |
|---|---|
| Préparer les livraisons | Créer, lister et consulter les zones et les livreurs. Chaque livreur dépend d’une zone existante. |
| Gérer les contacts | Créer, consulter, corriger et supprimer les expéditeurs et destinataires. Une référence utilisée par un colis empêche la suppression. |
| Enregistrer une demande | Créer un colis avec un expéditeur, un destinataire et une zone. La priorité par défaut est `normale`. Le livreur reste à affecter. |
| Organiser la tournée | Affecter ou remplacer un livreur de la même zone. Consulter ses colis par zone et priorité, de `haute` à `basse` par défaut. |
| Suivre la livraison | Consulter les colis d’un expéditeur, le suivi limité du destinataire et l’historique chronologique. |
| Corriger une saisie | Remplacer ou corriger les champs modifiables d’un colis. Sa suppression définitive entraîne celle de son historique. |
| Obtenir de l’aide | Envoyer une question générale au chatbot commun aux expéditeurs et destinataires. |

Le cycle retenu est **cree → collecte → en_stock → en_transit → livre**. Seul l’identifiant du livreur affecté permet de passer à l’étape suivante. La création et chaque transition enregistrent leur historique dans la même transaction. Une répétition, une affectation ou une correction ordinaire ne crée aucune entrée supplémentaire.

> **Usage pédagogique local.** L’API ne comporte ni authentification ni contrôle d’accès par rôle. Un identifiant ne prouve pas l’identité de l’appelant. Utiliser des données fictives et garder les ports privés.

## Architecture et technologies

Le monolithe modulaire utilise Python 3.12, FastAPI, Pydantic 2, pydantic-settings, SQLAlchemy 2, Psycopg 3, PostgreSQL 16, Alembic et HTTPX. Docker Compose orchestre les services locaux. Pytest et Black assurent la vérification.

```text
app/
  main.py            Assemblage FastAPI et démarrage local
  core/              Configuration, exceptions, gestion HTTP et journaux
  db/                Métadonnées, sessions et transactions
  features/          Zones, contacts, livreurs, colis, historique et chatbot
  shared/            Validation, pagination et réponses communes
alembic/versions/    Migrations versionnées
docs/                UML, contrats, collection Postman et captures
tests/               Tests de régression et d’intégration
```

Dans chaque module métier, le routeur valide la requête, le service applique les règles et pilote la transaction, puis le dépôt exécute les requêtes SQLAlchemy. Les convertisseurs construisent explicitement les réponses Pydantic. FastAPI injecte les dépendances avec `Depends`. Le chatbot utilise un client HTTPX sans dépôt ni table de conversations.

### Modèle de données

![Diagramme de classes de SmartLogi](docs/class-diagram.png)

[Source PlantUML](docs/class-diagram.puml) · 6 entités, 37 attributs. Les noms des membres des énumérations figurent en majuscules dans le diagramme. Les valeurs JSON et PostgreSQL sont en minuscules. Le livreur du colis et le commentaire d’historique sont facultatifs. Les dates sont générées par PostgreSQL en UTC. Le poids en kilogrammes est un `NUMERIC(10,3)` positif et fini, renvoyé sous forme de chaîne décimale.

## Installation sous Windows

Prévoir Git, PowerShell, Docker Desktop en mode conteneurs Linux avec Compose v2 et, pour une exécution locale, Python 3.12. Les téléchargements initiaux nécessitent un accès réseau. Exécuter les commandes à la racine du dépôt.

```powershell
git clone -b feat/application-foundation https://github.com/mohammed-mehdi-saibat/smart-delivery-management-system.git
cd smart-delivery-management-system
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Renseigner **POSTGRES_PASSWORD** dans `.env` avant le premier lancement. Choisir un mot de passe local unique. Pour un volume déjà initialisé, conserver ses identifiants. Ne jamais versionner ce fichier.

| Variable | Valeur locale ou rôle |
|---|---|
| `POSTGRES_DB`, `POSTGRES_USER` | `sdms_dev`, `sdms` dans l’exemple |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `127.0.0.1`, `55432` sur Windows. Compose utilise `db:5432` pour l’API. |
| `RELAY_DESK_BASE_URL` | `http://127.0.0.1:18000/v1` sur Windows |
| `RELAY_DESK_MODEL` | `support-qlora` |
| `RELAY_DESK_TIMEOUT`, `RELAY_DESK_MAX_TOKENS` | 90 secondes et 256 jetons. Garder 256 pour le serveur de secours Transformers. |

### Préparation de Python et lancement manuel

```powershell
py -3.12 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements-dev.txt
```

Une fois ces étapes terminées, utiliser [le lanceur](#démarrage-rapide) ou exécuter manuellement les commandes suivantes dans le même terminal.

```powershell
docker compose up -d --wait db
& $py -m alembic upgrade head
& $py -m alembic current
& $py -m app.main
```

L’API écoute sur [127.0.0.1:8001](http://127.0.0.1:8001). Vérifier sa disponibilité depuis un second terminal avec `Invoke-RestMethod http://127.0.0.1:8001/health`. Cette sonde vérifie le processus HTTP. La lecture de `/zones` vérifie également l’accès aux tables.

## Exécution dans Docker

Choisir ce mode à la place du lancement Python sur le même port. Le service `api` utilise une image Python 3.12, des dépendances épinglées et un utilisateur non privilégié. Le service `db` conserve PostgreSQL dans le volume nommé `postgres_data`. Les ports publiés écoutent uniquement sur la boucle locale.

```powershell
$dc = @('compose', '-f', 'compose.yaml')
docker @dc config --quiet
docker @dc build api
docker @dc up -d --wait db
docker @dc run --rm --no-deps api python -m alembic upgrade head
docker @dc up -d --wait api
docker @dc ps
Invoke-RestMethod http://127.0.0.1:8001/zones
```

Pour activer Relay Desk dans Docker, vérifier d’abord que le réseau externe `relay-desk_default` existe et que son service `inference` est sain. **Remplacer la première ligne** du bloc précédent par la suivante avant d’exécuter les autres commandes.

```powershell
$dc = @('compose', '-f', 'compose.yaml', '-f', 'compose.relay.yaml')
```

Seule l’API rejoint aussi le réseau de Relay Desk. Elle appelle `http://inference:8000/v1` via le DNS Docker. Le port Windows 18000 est lié à la boucle locale de l’hôte. Dans un conteneur, `127.0.0.1` désigne le conteneur lui-même. La configuration de base seule ne relie donc pas le chatbot au serveur local Windows. Aucune publication supplémentaire de Relay Desk n’est nécessaire.

Exécuter `alembic upgrade head` avant la première utilisation et après toute nouvelle migration. La révision initiale est `06b722e40a0b`. Pour arrêter les services sans effacer les données, utiliser `docker @dc stop`. Ne pas supprimer le volume.

## API et assistance

[Swagger UI](http://127.0.0.1:8001/docs) · [OpenAPI JSON](http://127.0.0.1:8001/openapi.json) · [Contrat des colis](docs/colis.md) · [Listes et recherche](docs/collections.md)

Swagger présente les 31 opérations, dont 29 métier. L’interface charge ses ressources depuis un CDN. Le schéma JSON reste accessible si ces ressources sont indisponibles.

| Ressource | Méthodes et chemins |
|---|---|
| Références | `GET` et `POST` sur `/zones`, `/livreurs`, `/clients-expediteurs`, `/destinataires`. Détail par `GET` avec identifiant. |
| Contacts | `PATCH` et `DELETE` par identifiant pour les expéditeurs et destinataires |
| Colis | `GET` et `POST /colis`, puis `GET`, `PUT`, `PATCH` et `DELETE /colis/{id}` |
| Livraison | `PATCH /colis/{id}/livreur` et `PATCH /colis/{id}/statut` |
| Consultation | `GET /colis/{id}/historique`, `GET /colis/{id}/suivi`, `GET /livreurs/{id}/colis`, `GET /clients-expediteurs/{id}/colis` |
| Assistance | `POST /chatbot` |

```http
GET /colis?q=livres&priorite=haute&statut=collecte&ville_destination=Safi&id_zone=3&sort_by=date_creation&order=desc&page=1&page_size=10
```

La réponse contient `items`, `page`, `page_size` et `total` après filtrage. La taille est limitée à 100. La recherche textuelle ignore la casse et traite les caractères génériques littéralement. Les erreurs 404, 409 et 422 signalent respectivement une référence absente, un conflit métier et une requête invalide.

### Relay Desk

Le [projet Relay Desk](https://github.com/mohammed-mehdi-saibat/client-service-chatbot) fournit le modèle Qwen2.5-1.5B-Instruct adapté par QLoRA. SDMS envoie un seul message au point d’entrée compatible OpenAI `/v1/chat/completions`. Il ne joint aucune fiche client. Limiter la question à 640 octets UTF-8 sans données personnelles.

```powershell
(Invoke-RestMethod http://127.0.0.1:18000/v1/models).data.id
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/chatbot -ContentType application/json -Body '{"message":"How can I pack a book?"}' -TimeoutSec 100
```

La réponse contient `answer`. Le modèle peut produire des champs génériques à compléter ou évoquer des fonctions de site inexistantes. **Seul le suivi `GET /colis/{id}/suivi` fait foi pour le statut.** Une réponse invalide, une indisponibilité ou un dépassement de délai donnent respectivement 502, 503 ou 504. Le reste de l’API fonctionne sans inférence.

## Démonstration Postman

Importer [la collection Postman v2.1](docs/SDMS.postman_collection.json) et régler `baseUrl` sans barre finale. Utiliser une **base de démonstration isolée**. Lancer les dossiers dans l’ordre avec le Collection Runner.

1. Créer les références. Les scripts renseignent `zoneId`, `expediteurId`, `destinataireId` et `livreurId`.
2. Vérifier le rejet d’un poids nul, créer le colis, mémoriser `colisId`, corriger et affecter.
3. Vérifier le rejet d’un saut de statut, terminer le cycle, consulter les cinq entrées d’historique et interroger le support réel.
4. La dernière étape supprime définitivement le colis, son historique et les deux contacts de démonstration. La zone et le livreur restent en base. Ne pas lancer ce dossier avec des identifiants de données à conserver.

## Captures de l’application

Les captures Swagger proviennent d’une instance isolée sur le port 18001 avec des données fictives. Cliquer sur une image pour examiner la réponse.

[![Vue des routes Swagger](docs/screenshots/swagger.png)](docs/screenshots/swagger.png)

| Création du colis | Affectation dans la zone |
|---|---|
| ![Création HTTP 201](docs/screenshots/creation.png) | ![Affectation](docs/screenshots/affectation.png) |
| **Passage au statut collecte** | **Historique de livraison** |
| ![Statut](docs/screenshots/statut.png) | ![Historique](docs/screenshots/historique.png) |
| **Recherche avec filtres combinés** | **Réponse réelle de Relay Desk** |
| ![Recherche](docs/screenshots/recherche.png) | ![Chatbot](docs/screenshots/chatbot.png) |

## Tests et validation

Avec le serveur PostgreSQL local actif et les dépendances de développement installées, utiliser un compte de test autorisé à créer des bases. Les tests d’intégration créent puis retirent leurs propres bases temporaires. Ne jamais tester une rétrogradation sur la base de développement.

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:SDMS_TEST_POSTGRES = '1'
& $py -m pytest -q --tb=short
& $py -m black --check --no-cache --workers 1 app tests alembic
& $py -m pip check
& $py -m alembic current
& $py -m alembic check
```

Validation du 21 décembre 2026 sur Windows avec PostgreSQL dans Docker — **171 tests réussis**. Les tests du chatbot simulent le réseau. Une exécution distincte de Newman a validé **36 requêtes et 43 assertions**, avec inférence réelle. PostgreSQL et le réseau privé de Relay Desk ont été vérifiés dans Docker. La construction de l’image SDMS reste à confirmer après résolution de la panne DNS du registre Docker.

**Auteur** — Mohammed Mehdi Saibat
