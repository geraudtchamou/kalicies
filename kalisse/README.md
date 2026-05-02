# Kalisse - Solution Hybride d'Adressage et Navigation pour l'Afrique Subsaharienne

Kalisse est une solution hybride (PWA & SaaS) conçue pour résoudre les défis d'adressage, de navigation et de logistique en Afrique subsaharienne.

## 🎯 Fonctionnalités Principales

### 1. Module Utilisateur : Génération d'Adresse Numérique
- 📍 Capture de localisation GPS haute précision
- 🧭 Enrichissement du dernier mètre (photos, instructions vocales)
- 🔗 Partage intelligent (QR Code, lien universel, WhatsApp)
- 🆕 Navigation guidée personnalisée

### 2. Module Terrain : Parcours & Collecte de Données
- 🗺️ Tracking de parcours et historique structuré
- 🧾 Collecte de données quantitative et qualitative
- 🔐 Sécurité & preuve (géofencing, selfie, signature)
- 📡 Mode offline avec synchronisation automatique

### 3. Module Studio : Cartographie & Personnalisation
- 🧩 Gestion complète des cartes par projet
- 🔗 Fusion de parcours multi-agents
- 🎨 Stylisation avancée (lignes, icônes, typographie)
- ✂️ Outils d'édition (lasso, édition groupée)
- 🆕 Partage avancé avec gestion des droits

### 4. Module Entreprise : Dashboard de Supervision
- 📡 Suivi en temps réel des agents
- 🤖 Analytique & IA (transcription vocale, analyse de performance)
- 🚗 Optimisation d'itinéraire
- 📤 Exports (PDF, Excel, KML)

## 🏗️ Architecture Technique

### Backend
- **Django 4.2+** : Framework principal avec Django REST Framework
- **FastAPI** : Microservices pour la navigation, l'IA et le temps réel
- **PostgreSQL + PostGIS** : Base de données géospatiale
- **Redis** : Cache et broker pour Celery/Channels
- **Channels** : Support WebSocket pour la collaboration en temps réel

### Frontend (à développer)
- **PWA** : React/Vue.js pour l'application utilisateur
- **Admin Dashboard** : React/Next.js pour le tableau de bord entreprise

### Infrastructure
- **Docker & Docker Compose** : Conteneurisation
- **Nginx** : Reverse proxy et serveur web
- **Celery** : Tâches asynchrones et planifiées

## 🚀 Démarrage Rapide

### Prérequis
- Docker & Docker Compose
- Python 3.10+
- GDAL 3.6+ (pour PostGIS)

### Installation

1. **Cloner le repository**
```bash
git clone <repository-url>
cd kalisse
```

2. **Configurer les variables d'environnement**
```bash
cp .env.example .env
# Éditer .env avec vos configurations
```

3. **Lancer avec Docker Compose**
```bash
docker-compose up -d
```

4. **Accéder à l'application**
- API Django : http://localhost:8000
- Documentation API : http://localhost:8000/api/docs/
- Service Navigation : http://localhost:8001
- Service IA : http://localhost:8002
- Service Temps Réel : http://localhost:8003

### Développement Local (sans Docker)

```bash
# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # ou venv\Scripts\activate sur Windows

# Installer les dépendances
pip install -r requirements.txt

# Appliquer les migrations
python manage.py migrate

# Créer un superutilisateur
python manage.py createsuperuser

# Lancer le serveur de développement
python manage.py runserver
```

## 📁 Structure du Projet

```
kalisse/
├── backend/
│   ├── django_app/           # Application Django principale
│   │   └── kalisse/
│   │       ├── apps/         # Applications métier
│   │       │   ├── users/    # Gestion utilisateurs
│   │       │   ├── addresses/# Adresses numériques
│   │       │   ├── navigation/# Navigation guidée
│   │       │   ├── field_ops/# Opérations terrain
│   │       │   ├── studio/   # Studio cartographique
│   │       │   ├── enterprise/# Dashboard entreprise
│   │       │   └── sharing/  # Partage & collaboration
│   │       ├── core/         # Configuration centrale
│   │       ├── api/          # API REST
│   │       └── services/     # Services métier
│   └── fastapi_services/     # Microservices FastAPI
│       ├── navigation_service/
│       ├── ai_service/
│       └── realtime_service/
├── frontend/                  # Applications frontend (à venir)
│   ├── pwa/
│   └── admin_dashboard/
├── docker/                    # Configurations Docker
├── config/                    # Configurations diverses
├── docs/                      # Documentation
└── scripts/                   # Scripts utilitaires
```

## 🔧 Modules et Modèles

### Users
- `User` : Modèle utilisateur personnalisé avec rôles multiples
- `UserProfile` : Profil étendu avec avatar et préférences

### Addresses
- `DigitalAddress` : Adresse numérique avec Plus Code et ID court
- `AddressShare` : Historique de partage d'adresses

### Navigation
- `GuidedPath` : Parcours guidé enregistré
- `PathRecording` : Points GPS individuels d'un parcours
- `NavigationSession` : Session de navigation utilisateur

### Field Ops
- `FieldMission` : Mission terrain assignée
- `FieldTrack` : Tracé GPS d'un agent
- `FieldDataCollection` : Données collectées sur le terrain
- `FieldProof` : Preuve de présence (géofencing, selfie, signature)

### Studio
- `MapProject` : Projet cartographique
- `MapLayer` : Couches de carte
- `MergedPath` : Parcours fusionnés
- `MapAnnotation` : Commentaires collaboratifs

### Enterprise
- `Organization` : Organisation cliente
- `Team` : Équipes internes
- `DashboardWidget` : Widgets configurables
- `PerformanceMetric` : Métriques de performance

### Sharing
- `ShareableResource` : Ressource partageable
- `AccessGrant` : Permissions d'accès (temporaires/permanentes)
- `AccessLog` : Journal d'audit des accès
- `CollaborationSession` : Sessions de collaboration en temps réel

## 📊 API Documentation

La documentation interactive de l'API est disponible via Swagger UI :
- Endpoint : `/api/docs/`
- Schema OpenAPI : `/api/schema/`

## 🧪 Tests

```bash
# Exécuter tous les tests
pytest

# Avec couverture de code
pytest --cov=kalisse

# Tests spécifiques à une application
pytest kalisse/apps/users/tests/
```

## 📝 License

[À définir]

## 👥 Contributeurs

[À ajouter]

---

**Kalisse** - Transformer la navigation et l'adressage en Afrique subsaharienne 🌍
