# ⚡ CitizenAlert — Backend API (FastAPI)

Le backend de **CitizenAlert** est une API REST asynchrone construite avec **FastAPI**, **SQLAlchemy (Async)** et **PostgreSQL**. Les tâches de fond (classification automatique, détection de doublons, notifications) s'exécutent **dans le même processus** via les **`BackgroundTasks` natifs de FastAPI** — aucun worker externe ni broker n'est requis.

---

## 🛠️ Stack Technique

- **Framework Web** : FastAPI (performances élevées, validation native par Pydantic, auto-génération de la documentation).
- **Base de Données** : PostgreSQL avec pilote asynchrone `asyncpg` et ORM SQLAlchemy.
- **Migrations DB** : Alembic.
- **Tâches de fond** : `BackgroundTasks` de FastAPI (in-process, sans broker).
- **Authentification** : JWT (JSON Web Tokens) avec hachage de mots de passe bcrypt.
- **Conteneurisation** : Docker et Docker Compose.

---

## 🚀 Fonctionnalités Implémentées

### 🔐 1. Authentification & Rôles (RBAC)
- Inscription et connexion avec génération de jetons d'accès JWT.
- Gestion de 3 rôles utilisateurs distincts :
  - **Citoyen (`citizen`)** : Peut créer des signalements, voter et commenter.
  - **Modérateur (`moderator`)** : Peut modérer le contenu et changer le statut des signalements.
  - **Administrateur (`admin`)** : Contrôle total sur la base de données, les rôles et les statistiques.

### 📋 2. Gestion des Signalements (CRUD)
- Création de signalement avec coordonnées géographiques (Latitude / Longitude), description et stockage des photos.
- Système de vote unique par utilisateur (Soutiens) pour prioriser les anomalies récurrentes.
- Fils de commentaires associés à chaque incident.

### ⚙️ 3. Tâches en Arrière-plan (FastAPI BackgroundTasks)
- **Classification automatique** : Suggestion de catégorie à partir des mots-clés de la description du signalement.
- **Détection des Doublons** : Comparaison géographique des nouveaux incidents pour alerter les administrateurs si un incident similaire existe déjà à proximité.
- **Notifications Système** : Enregistrement des alertes et des notifications de changement de statut, exécuté après la réponse HTTP pour ne jamais bloquer la requête.

---

## 📂 Structure du Projet

```
app/
├── core/                 # Configuration globale, sécurité (JWT), logging
├── db/                   # Connexions asynchrones et modèles SQLAlchemy de base
├── models/               # Modèles de base de données (User, Report, Comment, Vote)
├── schemas/              # Schémas de validation Pydantic (Entrée / Sortie de l'API)
├── repositories/         # Accès aux données (couche repository)
├── services/             # Logique métier
├── tasks/                # Tâches de fond exécutées via BackgroundTasks
├── api/
│   └── endpoints/        # Contrôleurs et routes de l'API (auth, reports, comments, stats)
└── main.py               # Point d'entrée de l'application FastAPI
```

---

## ⚙️ Installation & Lancement local (Docker)

Le projet est entièrement configuré pour fonctionner dans des conteneurs isolés via Docker Compose.

### Prérequis
- Docker et Docker Compose installés sur votre machine.

### 1. Cloner et configurer l'environnement
Copiez le fichier d'exemple des variables d'environnement dans le dossier `CitizenAlert-Back` :
```bash
cp .env.example .env
```
*(Vous pouvez modifier les variables de connexion et les clés de chiffrement si nécessaire).*

### 2. Démarrer les Conteneurs
Lancez l'ensemble des services (API, PostgreSQL) :
```bash
docker compose up --build -d
```

### 3. Appliquer les Migrations de la Base de Données
Une fois les conteneurs actifs, exécutez les migrations d'Alembic pour structurer la base de données PostgreSQL :
```bash
docker compose exec api alembic upgrade head
```

### 4. Accéder à la Documentation
- L'API est disponible sur : [http://localhost:8000](http://localhost:8000)
- La documentation interactive (Swagger UI) est disponible sur : [http://localhost:8000/docs](http://localhost:8000/docs)
- La spécification OpenAPI brute (utilisée pour générer le client frontend) est disponible sur : [http://localhost:8000/api/v1/openapi.json](http://localhost:8000/api/v1/openapi.json)

---

## 🧪 Exécution des Tests

Le projet intègre une suite de tests unitaires et d'intégration avec **Pytest**. Les tests s'exécutent dans une base de données SQLite éphémère isolée pour éviter de polluer la base de données PostgreSQL locale.

Pour lancer les tests :
```bash
docker compose exec api pytest -v
```
