# Portail Compliance Guardian

Un portail React + .NET 8 pour soumettre et examiner les contrats analysés par le moteur Compliance-Guardian-Copilot.

## Architecture

```
portal/
  backend/src/
    Portal.Api/          # API Web .NET 8 (authentification JWT/Entra ID, EF Core)
    Portal.Domain/       # Modèles de domaine et interfaces
    Portal.Infrastructure/ # EF Core DbContext + PortalContractService
    Portal.sln           # Solution Visual Studio
  frontend/
    src/
      pages/             # ContractUploadPage, ContractsListPage
      App.tsx            # Composant racine + navigation
      api.ts             # Client API authentifié par JWT
      types.ts           # Interfaces TypeScript
      main.tsx           # Point d'entrée Vite
    index.html
    package.json
    vite.config.ts
    tsconfig.json
  deployment/docker/
    Dockerfile.backend
    Dockerfile.frontend
    docker-compose.yml
  README.md
  start.sh              # Lanceur dev local Linux/Mac
  start.ps1             # Lanceur dev local Windows
```

## Prérequis

- [.NET 8 SDK](https://dotnet.microsoft.com/download)
- [Node.js 20+](https://nodejs.org/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) *(pour le mode Docker)*
- Locataire Azure AD *(pour l'authentification Entra ID — optionnel pour le dev local)*

## Démarrage rapide (Dev local)

### Linux / Mac
```bash
bash portal/start.sh
```

### Windows (PowerShell)
```powershell
.\portal\start.ps1
```

Ceci effectue automatiquement :
1. Installation des dépendances npm frontend si absent
2. Restauration des packages .NET NuGet via `Portal.sln`
3. Démarrage de l'API backend sur **http://localhost:5000**
4. Démarrage du serveur de développement Vite sur **http://localhost:3000**

## Docker Compose (Tous les services)

```bash
cd portal/deployment/docker
docker-compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| API Backend | http://localhost:5000 |
| Interface Swagger | http://localhost:5000/swagger |
| SQL Server | localhost:1433 |

## Configuration

Mettez à jour `portal/backend/src/Portal.Api/appsettings.json` :

```json
{
  "Auth": {
    "Authority": "https://login.microsoftonline.com/{VOTRE_ID_LOCATAIRE}/v2.0",
    "Audience": "{VOTRE_ID_CLIENT}"
  },
  "CoreApi": {
    "BaseUrl": "https://votre-api-moteur-conformite"
  },
  "ConnectionStrings": {
    "PortalDatabase": "Server=localhost,1433;Database=PortalDb;User=sa;Password=VotreMotDePasseRobuste123!;"
  }
}
```

## Migrations EF Core

Configuration initiale — exécutez depuis la racine du dépôt :

```bash
cd portal/backend/src
dotnet ef migrations add InitialCreate --project Portal.Infrastructure --startup-project Portal.Api
dotnet ef database update --project Portal.Infrastructure --startup-project Portal.Api
```

## CI/CD

Flux de travail GitHub Actions à `.github/workflows/ci.yml` s'exécute sur chaque push/PR vers `main` :

1. **build-backend** — restauration + compilation + tests via `Portal.sln`
2. **build-frontend** — `npm ci` + `npm run build`
3. **docker-build** — vérification de la compilation des images Docker pour les deux services

## Points de terminaison API

Tous les points de terminaison nécessitent `Authorization: Bearer <token>` avec la politique `ComplianceUser`.

| Méthode | Chemin | Description |
|---------|--------|-------------|
| `POST` | `/portal/contracts/submit` | Télécharger un fichier de contrat (base64) pour analyse |
| `GET` | `/portal/contracts` | Lister tous les contrats soumis |
| `GET` | `/portal/contracts/{id}` | Obtenir les détails du contrat + résultats des risques |

## Niveaux de risque

| Niveau | Couleur | Signification |
|--------|--------|---------------|
| Faible | Vert | Préoccupations mineures concernant les clauses |
| Moyen | Orange | Examen recommandé |
| Élevé | Rouge-Orange | Examen juridique requis |
| Critique | Rouge foncé | Action immédiate requise |

## Prochaines étapes

- [ ] Connecter une véritable base de données SQL Azure et appliquer les migrations EF Core
- [ ] Intégrer la bibliothèque de documents SharePoint comme source de téléchargement
- [ ] Ajouter les notifications Teams lors de la détection d'un contrat à risque élevé
- [ ] Étendre le plug-in Copilot Studio pour afficher les données du portail
- [ ] Ajouter le support d'étiquette de sensibilité Microsoft Purview
- [ ] Ajouter une page de détails du contrat avec ventilation complète des risques
- [ ] Implémenter MSAL.js pour une acquisition de jetons Entra ID appropriée
