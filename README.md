# DeployHub V2

Application Deployment & Orchestration Platform

DeployHub V2 is a full-stack application deployment and orchestration platform that simplifies and automates the process of deploying applications from source repositories to running containerized instances. It provides a web interface and REST API for managing applications, repositories, build configurations, deployments, and cloud infrastructure.

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [Architecture Overview](#architecture-overview)
- [Technology Stack](#technology-stack)
- [Project Directory Structure](#project-directory-structure)
- [Prerequisites](#prerequisites)
- [Installation and Setup](#installation-and-setup)
- [Environment Variables](#environment-variables)
- [Application Usage](#application-usage)
- [API Documentation](#api-documentation)
- [Database Overview](#database-overview)
- [Deployment and Infrastructure](#deployment-and-infrastructure)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Security Considerations](#security-considerations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Contact and Support](#contact-and-support)

## Project Overview

DeployHub V2 connects repository intelligence, cloud infrastructure, containerization, and deployment automation into a unified platform. The platform is designed for developers, DevOps engineers, and technical teams who need to automate application deployment without managing the underlying infrastructure manually.

### What DeployHub V2 Does

- Accepts Git repository URLs and clones them for analysis
- Scans repositories to detect project type, language, and build requirements
- Generates build and runtime configurations based on detected project characteristics
- Manages application lifecycle: create, configure, deploy, monitor, and stop
- Tracks deployment history, status, and events
- Integrates with cloud infrastructure (AWS EC2, Lambda) for deployment execution
- Provides role-based authentication and authorization for multi-user access

### Intended Users

- Developers who want to deploy applications without manual server configuration
- DevOps engineers managing deployment pipelines and cloud infrastructure
- Technical teams needing centralized deployment tracking and status monitoring

### Current Implementation Status

DeployHub V2 is a functional full-stack application with a Flask backend, React frontend, SQLite database, and Docker support. Core features including user authentication, application management, repository connection, build/runtime configuration, readiness evaluation, and deployment orchestration are implemented. Some infrastructure integrations (AWS EC2/Lambda, Jenkins) are present as service-layer code but the primary synchronous deploy endpoint is not currently registered in the running application.

## Key Features

### Implemented Features

| Feature | Description |
|---------|-------------|
| User Authentication | Registration, login, JWT-based access tokens, role-based access control (user/admin) |
| Application Management | Create, view, and manage applications with metadata (name, repository URL, framework, build/run commands) |
| Repository Connection | Connect Git repositories to applications with provider, branch, and sync strategy |
| Project Detection | Scan repository paths to detect project type, language, and build characteristics |
| Build Configuration | Auto-detect and manage build configurations per application |
| Runtime Configuration | Auto-detect and manage runtime configurations per application |
| Environment Variables | Secure storage and retrieval of application environment variables (values masked in API responses) |
| Health Check Configuration | Configure and evaluate application health check endpoints |
| Deployment Preferences | Manage deployment preferences per application |
| Readiness Evaluation | Aggregated readiness report across application modules (build, runtime, environment, health check, deployment preference) |
| Deployment Orchestration | Create deployments with async execution via DeploymentExecutionService |
| Pipeline Management | List and filter deployment pipelines with stage details |
| Dashboard | Overview statistics, recent deployments, and server monitoring |
| Deployment History | Track deployment history with status and timestamps |
| API Health Endpoint | `GET /health` for backend status checking |
| Docker Support | Dockerfiles and docker-compose.yml for containerized deployment of backend and frontend |

### Partially Implemented Features

| Feature | Status |
|---------|--------|
| AWS EC2 Integration | Service-layer code exists (`aws_service.py`, `lambda_client.py`, EC2 launch), but the primary `/deploy` endpoint that triggers EC2 launch is not registered in the running application |
| AWS Lambda Integration | Lambda client and payload builder exist; invocation is wired into deployment execution services but not exposed via an active API endpoint |
| Jenkins Integration | Jenkins client, service, job, and configuration service files exist; integration status is unverified |
| Docker Container Management | Docker socket is mounted in docker-compose; container management service code exists but end-to-end container startup via API is not fully verified |

### Planned Features (Not Implemented)

- Multiple EC2 hosts for horizontal scaling
- Automated rollback on deployment failure
- Enhanced monitoring and alerting
- Managed container orchestration (Kubernetes/ECS)
- Production-grade security enhancements beyond JWT and bcrypt
- Git provider expansion beyond basic Git repository cloning

## Architecture Overview

DeployHub V2 follows a client-server architecture with a Flask backend API, React frontend, SQLite database, and optional Docker containerization.

### Component Responsibilities

- **Frontend (React + Vite)**: Client-side UI for user authentication, application management, deployment monitoring, and infrastructure oversight. Communicates with the backend via REST API using JWT bearer tokens stored in localStorage.
- **Backend (Flask)**: REST API server handling authentication, application/repository management, build/runtime configuration, deployment orchestration, and dashboard data. Uses SQLAlchemy 2.x ORM with SQLite.
- **Database (SQLite)**: Relational storage for users, applications, repositories, configurations, deployments, pipelines, and audit logs (19 tables).
- **Infrastructure (Optional)**: AWS EC2 for deployment hosts, AWS Lambda for asynchronous execution, Docker for containerization.

### Architecture Diagram

```mermaid
graph TD
    User((User)) -->|HTTP/HTTPS| Frontend[React Frontend<br/>Port 5173]
    Frontend -->|REST API + JWT| Backend[Flask Backend API<br/>Port 5000]
    Backend -->|SQLAlchemy ORM| DB[(SQLite Database<br/>deployhub.db)]
    Backend -->|GitPython| Repo[(Git Repositories)]
    Backend -->|SSH/Paramiko| EC2[AWS EC2 Instance<br/>Deployment Host]
    Backend -->|Boto3| Lambda[AWS Lambda<br/>Async Execution]
    Backend -->|Docker Socket| Docker[Docker Engine<br/>Container Runtime]
    Backend -->|Jenkins Client| Jenkins[Jenkins CI/CD<br/>Optional Integration]
    
    subgraph Backend Services
        Auth[Auth Service]
        AppSvc[Application Service]
        DeploySvc[Deployment Service]
        ExecSvc[Deployment Execution Service]
        Detector[Detector Service]
        RepoSvc[Repository Service]
    end
    
    Backend --> Auth
    Backend --> AppSvc
    Backend --> DeploySvc
    Backend --> ExecSvc
    Backend --> Detector
    Backend --> RepoSvc
```

## Technology Stack

| Technology | Purpose | Actual Usage |
|------------|---------|--------------|
| Python 3.12 | Backend runtime | Flask application execution |
| Flask 3.0.0 | Web framework | REST API backend with blueprints |
| SQLAlchemy 2.x | ORM | Database models and queries |
| SQLite | Database | Application data storage (`deployhub.db`) |
| React 19.2.7 | Frontend framework | User interface components |
| Vite | Build tool / dev server | Frontend development and production build |
| React Router DOM | Client-side routing | Page navigation in frontend |
| python-jose[cryptography] | JWT handling | Access token creation and validation |
| passlib[bcrypt] | Password hashing | Secure password storage |
| python-dotenv | Environment loading | `.env` file variable loading |
| GitPython | Git operations | Repository cloning and scanning |
| paramiko | SSH | Remote server connections |
| boto3 | AWS SDK | EC2 launch, Lambda invocation |
| apscheduler | Background scheduling | Metrics sync scheduler |
| flask-cors | CORS middleware | Cross-origin requests from frontend |
| Docker | Containerization | Backend and frontend containerization |
| Docker Compose | Multi-container orchestration | Backend + frontend service composition |

## Project Directory Structure

```
DeployHub/
├── README.md
├── .env.example
├── deployhub.db
├── test_deployhub.db
├── test_deployhub_pipelines.db
├── docker-compose.yml
├── docker/
│   ├── backend.Dockerfile
│   └── frontend.Dockerfile
├── backend/
│   ├── app.py                 # Flask application entry point
│   ├── config.py              # Configuration (env vars, defaults)
│   ├── requirements.txt       # Python dependencies
│   ├── .env                   # Local environment variables (not committed)
│   ├── deployhub.db           # SQLite database
│   ├── routes/                # API route blueprints
│   │   ├── auth.py            # /auth/register, /auth/login
│   │   ├── detect.py          # /detect
│   │   ├── build.py           # /build
│   │   ├── status.py          # /status
│   │   ├── history.py         # /history
│   │   ├── logs.py            # /logs
│   │   ├── stop.py            # /stop
│   │   ├── application.py     # /applications
│   │   ├── repository.py      # /applications/:id/repository
│   │   ├── deployment.py      # /deployments, /api/deployments
│   │   ├── pipeline.py        # /pipelines
│   │   ├── dashboard.py       # /dashboard/*
│   │   ├── build_configuration.py
│   │   ├── runtime_configuration.py
│   │   ├── environment_variable.py
│   │   ├── health_check_configuration.py
│   │   ├── deployment_preference.py
│   │   ├── application_readiness.py
│   │   ├── cloud_accounts.py
│   │   ├── application_cloud_account.py
│   │   └── deployment_server.py
│   ├── app/                   # Flask application package
│   │   ├── models/            # SQLAlchemy models (19 tables)
│   │   ├── services/          # Business logic services
│   │   ├── db/                # Database initialization and session
│   │   ├── schemas/           # Request/response validation schemas
│   │   ├── middleware/        # Auth middleware
│   │   ├── api/, core/, dependencies/, utils/, static/, templates/, uploads/
│   ├── aws/                   # AWS integration (Lambda client, config, payload builders)
│   ├── jobs/                  # Background jobs (sync scheduler)
│   ├── middleware/            # Middleware (auth)
│   ├── scripts/               # Backend utility scripts
│   ├── services/              # Service-layer code (deployment, orchestration, etc.)
│   ├── temp/                  # Temporary files
│   └── utils/                 # Utility functions (security, etc.)
├── frontend/
│   ├── package.json           # Node.js dependencies
│   ├── vite config            # Vite configuration
│   ├── src/
│   │   ├── App.jsx            # Root component with routing
│   │   ├── main.jsx           # Entry point
│   │   ├── index.css          # Global styles
│   │   ├── pages/             # Page components (Login, Register, Dashboard, etc.)
│   │   ├── components/        # Reusable UI components
│   │   ├── context/           # AuthContext
│   │   └── utils/             # api.js, auth.js
├── scripts/                   # Test scripts
│   ├── test_repository_scanner.py
│   ├── test_aws_lambda_integration.py
│   ├── test_ec2.py
│   ├── test_ssh.py
│   ├── test_orchestration_engine.py
│   ├── test_deployment_execution.py
│   ├── test_deployment_domain.py
│   ├── test_pipeline_domain.py
│   ├── test_deployment_server.py
│   ├── test_cloud_accounts.py
│   ├── test_phase5.py
│   └── ...
├── database/                  # Database directory
├── docs/                      # Documentation directory (empty)
└── DEPLOYHUB_V2_MASTER_DOCUMENTATION.md  # Consolidated master documentation
```

**Important folders and files:**
- `backend/app.py` — Entry point for the Flask backend. Initializes database, starts background scheduler, and runs the server on port 5000.
- `backend/config.py` — Configuration class loading environment variables with defaults.
- `backend/requirements.txt` — Python package dependencies.
- `.env.example` — Template for environment variables. Copy to `backend/.env` and fill in actual values.
- `docker-compose.yml` — Defines backend and frontend services for containerized deployment.
- `DEPLOYHUB_V2_MASTER_DOCUMENTATION.md` — Consolidated master documentation containing all project documentation.

## Prerequisites

### Backend
- Python 3.12+
- pip (Python package manager)
- Git (for repository cloning)

### Frontend
- Node.js 18+
- npm or pnpm

### Optional (for Docker deployment)
- Docker Desktop or Docker Engine
- Docker Compose

### Optional (for AWS integration)
- AWS account with access credentials
- EC2 key pair, security group, and subnet configured
- IAM role for EC2 instance profile

## Installation and Setup

### Option 1: Local Development (without Docker)

#### 1. Clone the repository

```bash
git clone <repository-url>
cd DeployHub
```

#### 2. Set up the backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# or: source .venv/bin/activate  # Linux/macOS

# Install dependencies
pip install -r requirements.txt
```

#### 3. Configure environment variables

Copy the example environment file and update with your values:

```bash
copy .env.example .env  # Windows
# or: cp .env.example .env  # Linux/macOS
```

Edit `backend/.env` and set:
- `SECRET_KEY` — Change from the default `CHANGE_ME` to a strong random value
- `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` — Only required if using AWS integration
- `DATABASE_URL` — Defaults to `sqlite:///./deployhub.db`
- `PORT` — Defaults to `5000`

> **Never commit actual credentials.** The `.env` file should be excluded from version control.

#### 4. Initialize the database

The database is initialized automatically on first application startup. SQLite database file (`deployhub.db`) is created in the `backend/` directory.

#### 5. Start the backend

```bash
cd backend
.venv\Scripts\activate  # Windows
python app.py
```

The backend will be available at `http://127.0.0.1:5000`. Verify with:

```bash
curl http://127.0.0.1:5000/health
```

Expected response:
```json
{
  "status": "success",
  "message": "DeployHub Backend is Running"
}
```

#### 6. Set up the frontend

```bash
cd frontend

# Install dependencies
npm install
# or: pnpm install

# Start the development server
npm run dev
# or: pnpm run dev
```

The frontend will be available at `http://localhost:5173` (default Vite port).

### Option 2: Docker Deployment

```bash
# From the project root
docker-compose up --build
```

This starts:
- Backend on port 5000
- Frontend on port 5173

Ensure `backend/.env` exists with required environment variables before running Docker Compose.

## Environment Variables

The following environment variables are used by the backend. Copy `.env.example` to `backend/.env` and adjust values as needed. Never expose actual credentials in version control.

| Variable | Purpose | Required | Example |
|----------|---------|----------|---------|
| `DATABASE_URL` | SQLAlchemy database connection string | No | `sqlite:///./deployhub.db` |
| `SECRET_KEY` | Secret key for JWT token signing | Yes | `CHANGE_ME` (replace in production) |
| `ALGORITHM` | JWT algorithm | No | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT token expiration in minutes | No | `60` |
| `PORT` | Backend server port | No | `5000` |
| `AWS_ACCESS_KEY_ID` | AWS access key ID | No (AWS only) | `your_access_key_id` |
| `AWS_SECRET_ACCESS_KEY` | AWS secret access key | No (AWS only) | `your_secret_access_key` |
| `AWS_REGION` | AWS region | No | `us-east-1` |
| `AWS_LAMBDA_FUNCTION_NAME` | Lambda function name | No (AWS only) | `deployhub-executor` |
| `AWS_LAMBDA_INVOCATION_TYPE` | Lambda invocation type | No | `Event` |
| `AWS_LAMBDA_TIMEOUT` | Lambda timeout in seconds | No | `30` |
| `AMI_ID` | EC2 AMI ID | No (AWS only) | `ami-xxxxxxxxxxxxxxxxx` |
| `KEY_PAIR` | EC2 key pair name | No (AWS only) | `your-key-pair` |
| `SECURITY_GROUP_ID` | EC2 security group ID | No (AWS only) | `sg-xxxxxxxxxxxxxxxxx` |
| `SUBNET_ID` | EC2 subnet ID | No (AWS only) | `subnet-xxxxxxxxxxxxxxxxx` |
| `AWS_EC2_INSTANCE_PROFILE_NAME` | EC2 IAM instance profile name | No (AWS only) | `DeployHub-EC2-Role` |

### `.env.example` File

An `.env.example` file exists at the project root with placeholder values for all variables above. Copy it to `backend/.env` before running the application.

## Application Usage

### User Workflow

1. **Register / Login**: Create an account or log in at `/register` or `/login`. JWT access token is stored in browser localStorage.
2. **Dashboard**: View deployment overview, recent deployments, and server status at `/dashboard`.
3. **Create Application**: Define a new application with name, repository URL, framework, and build/run commands at `/applications`.
4. **Connect Repository**: Link a Git repository to your application with provider, branch, and sync settings.
5. **Configure Build & Runtime**: Review or override auto-detected build and runtime configurations.
6. **Set Environment Variables**: Add application-specific environment variables (values are masked in API responses).
7. **Configure Health Checks**: Define health check endpoints for application readiness validation.
8. **Evaluate Readiness**: Check aggregated readiness across all application modules before deployment.
9. **Create Deployment**: Initiate a deployment with cloud account, environment, and instance settings.
10. **Monitor**: Track deployment status, pipeline stages, and logs from the dashboard or deployments page.

### Frontend Pages

| Page | Path | Purpose |
|------|------|---------|
| Landing | `/` | Public landing page |
| Login | `/login` | User authentication |
| Register | `/register` | New user registration |
| Forgot Password | `/forgot-password` | Password reset |
| Dashboard | `/dashboard` | Overview, deployments, servers |
| Applications | `/applications` | Application list and management |
| Application Details | `/applications/:id` | Single application view |
| New Deployment | `/new-deployment` | Create a new deployment |
| Deployments | `/deployments` | Deployment history and status |
| Live Deployment | `/live-deployment` | Real-time deployment monitoring |
| Infrastructure | `/infrastructure` | Server and cloud infrastructure |
| Settings | `/settings` | User settings |

## API Documentation

### Authentication

Endpoints under `/auth` (register, login) do not require authentication. All other endpoints require a valid JWT Bearer token in the `Authorization` header: `Authorization: Bearer <access_token>`.

### Endpoint Reference

| Method | Endpoint | Purpose | Auth Required |
|--------|----------|---------|---------------|
| GET | `/health` | Backend health check | No |
| POST | `/detect` | Detect project type from local path | No |
| POST | `/stop` | Stop a running process by PID | No |
| POST | `/build` | Build a project from path and type | No |
| GET | `/status` | Get system status | No |
| GET | `/history` | Get deployment history | No |
| POST | `/logs` | Get logs for a project | No |
| POST | `/auth/register` | Register a new user | No |
| POST | `/auth/login` | Authenticate and receive JWT token | No |
| POST | `/applications` | Create a new application | Yes |
| POST | `/applications/:id/repository/connect` | Connect a Git repository | Yes |
| GET | `/applications/:id/repository` | Get connected repository details | Yes |
| GET | `/applications/:id/build-config` | Get build configuration | Yes |
| PUT | `/applications/:id/build-config` | Update build configuration | Yes |
| GET | `/applications/:id/runtime` | Get runtime configuration | Yes |
| PUT | `/applications/:id/runtime` | Update runtime configuration | Yes |
| GET | `/applications/:id/environment` | List environment variables | Yes |
| POST | `/applications/:id/environment` | Create environment variable | Yes |
| GET | `/applications/:id/health-check` | Get health check configuration | Yes |
| PUT | `/applications/:id/health-check` | Update health check configuration | Yes |
| GET | `/applications/:id/readiness` | Get application readiness report | Yes |
| POST | `/applications/:id/readiness/refresh` | Refresh readiness report | Yes |
| POST | `/deployments` | Create a new deployment | Yes |
| POST | `/api/deployments` | Create a new deployment (alias) | Yes |
| GET | `/dashboard/overview` | Dashboard overview statistics | Yes |
| GET | `/dashboard/deployments` | Recent deployments for dashboard | Yes |
| GET | `/dashboard/servers` | Server list for dashboard | Yes |
| GET | `/pipelines` | List deployment pipelines | Yes |

> **Note**: The `/deploy` endpoint (synchronous deploy with EC2 launch) is defined in `backend/routes/deploy.py` but its blueprint is **commented out** in `backend/app.py` and is not active in the running application.

### Example Request: Register

```http
POST /auth/register
Content-Type: application/json

{
  "username": "developer",
  "email": "developer@example.com",
  "password": "securePassword123",
  "full_name": "Developer User"
}
```

### Example Response: Register

```json
{
  "success": true,
  "message": "User registered successfully",
  "data": {
    "id": 1,
    "username": "developer",
    "email": "developer@example.com",
    "full_name": "Developer User",
    "role": "user",
    "is_active": true
  }
}
```

### Example Request: Login

```http
POST /auth/login
Content-Type: application/json

{
  "username_or_email": "developer",
  "password": "securePassword123"
}
```

### Example Response: Login

```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "Bearer",
    "expires_in": 3600,
    "user": { ... }
  }
}
```

### Example Request: Create Application

```http
POST /applications
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "my-node-app",
  "repository_url": "https://github.com/user/my-node-app.git",
  "description": "A Node.js application",
  "default_branch": "main",
  "framework": "nodejs",
  "build_command": "npm install",
  "run_command": "npm start",
  "root_directory": "/",
  "dockerfile_path": "./Dockerfile",
  "visibility": "private"
}
```

## Database Overview

DeployHub V2 uses SQLAlchemy 2.x with SQLite. The database contains 18 model-defined tables:

| Table | Description |
|-------|-------------|
| `users` | User accounts, credentials, roles, and status |
| `applications` | Application metadata and configuration |
| `repositories` | Connected Git repositories |
| `build_configurations` | Build settings per application |
| `runtime_configurations` | Runtime settings per application |
| `environment_variables` | Application environment variables |
| `health_check_configurations` | Health check endpoint configuration |
| `deployment_preferences` | Deployment preference settings |
| `deployments` | Deployment records and status |
| `deployment_events` | Deployment lifecycle events |
| `deployment_history` | Historical deployment data |
| `cloud_accounts` | Cloud provider account credentials |
| `deployment_servers` | Deployment target servers |
| `server_metrics` | Server performance metrics |
| `pipeline_runs` | CI/CD pipeline run records |
| `pipeline_stages` | Pipeline stage details |
| `application_health` | Application health status |
| `notification_events` | System notifications |


### Key Relationships

- `users` → `applications` (one-to-many): A user owns multiple applications
- `applications` → `repositories` (one-to-one): An application connects to one repository
- `applications` → `deployments` (one-to-many): An application has multiple deployments
- `deployments` → `deployment_events` (one-to-many): A deployment generates multiple events
- `deployments` → `pipeline_runs` (one-to-many): A deployment triggers pipeline runs
- `pipeline_runs` → `pipeline_stages` (one-to-many): A pipeline run has multiple stages
- `cloud_accounts` → `deployment_servers` (one-to-many): A cloud account manages multiple servers

The database is initialized automatically on application startup via `init_db()` in `backend/app/db/init_db.py`.

## Deployment and Infrastructure

### Docker

DeployHub V2 includes Docker support for containerized deployment:

- `docker/backend.Dockerfile` — Container image for the Flask backend
- `docker/frontend.Dockerfile` — Container image for the React frontend
- `docker-compose.yml` — Orchestrates backend (port 5000) and frontend (port 5173) services

The `docker-compose.yml` mounts the Docker socket (`/var/run/docker.sock`) into the backend container, enabling Docker operations from within the application.

### AWS Integration

DeployHub V2 includes service-layer code for AWS integration:

- **AWS Lambda**: `backend/aws/lambda_client.py`, `lambda_config.py`, `lambda_payload_builder.py`, `lambda_response.py` — Lambda invocation for asynchronous deployment execution
- **AWS EC2**: `backend/services/aws_service.py` — EC2 instance launch functionality
- **SSH**: `backend/services/ssh_service.py` — SSH connections to deployment hosts using Paramiko

**Important**: The primary `/deploy` endpoint that triggers EC2 launch and deployment is defined in `backend/routes/deploy.py` but is **not registered** in `backend/app.py` (the blueprint registration is commented out). The AWS integration code exists but is not exposed via an active API endpoint.

### Jenkins Integration

Jenkins integration service files exist:
- `backend/services/jenkins_client.py`
- `backend/services/jenkins_service.py`
- `backend/services/jenkins_job_service.py`
- `backend/services/jenkins_configuration_service.py`

Integration status is unverified; no Jenkins-related API endpoints are registered in the running application.

### Deployment Workflow (Documented Design)

The intended deployment workflow is:

1. Repository URL submitted → Git repository cloned
2. Repository scanned → Project type and language detected
3. BuildProfile generated → Build and runtime configurations created
4. Readiness checks → Build, runtime, environment, health check, and deployment preference validated
5. Deployment created → Deployment record saved with status tracking
6. Asynchronous execution → DeploymentExecutionService runs deployment pipeline
7. Docker container → Application containerized and started
8. Running application → Application accessible via configured endpoint

## Testing

### Available Test Scripts

Test scripts are located in the `scripts/` directory:

| Script | Purpose |
|--------|---------|
| `test_repository_scanner.py` | Repository scanning functionality |
| `test_aws_lambda_integration.py` | AWS Lambda integration |
| `test_ec2.py` | EC2 integration |
| `test_ssh.py` | SSH connectivity |
| `test_orchestration_engine.py` | Cloud orchestration engine |
| `test_deployment_execution.py` | Deployment execution |
| `test_deployment_domain.py` | Deployment domain logic |
| `test_pipeline_domain.py` | Pipeline domain logic |
| `test_deployment_server.py` | Deployment server management |
| `test_cloud_accounts.py` | Cloud account management |
| `test_phase5.py` | Phase 5 integration tests |

### Running Tests

Test scripts can be run individually using the project's Python virtual environment:

```bash
cd backend
.venv\Scripts\activate  # Windows
python ../scripts/test_repository_scanner.py
```

> **Note**: Test coverage and pass/fail status have not been independently verified. Some tests may require AWS credentials or external services to run successfully.

There is no configured test runner (e.g., pytest) in `requirements.txt`. Automated testing is performed via standalone scripts in the `scripts/` directory.

## Troubleshooting

| Issue | Possible Cause | Solution |
|-------|---------------|----------|
| Backend fails to start | Missing dependencies or invalid `.env` | Run `pip install -r requirements.txt` and verify `backend/.env` exists |
| `ModuleNotFoundError` | Virtual environment not activated | Activate `.venv` before running `python app.py` |
| Frontend connection errors | Backend not running or wrong port | Verify backend is running on port 5000; check `API_BASE` in `frontend/src/utils/api.js` |
| 401 Unauthorized on API calls | Missing or expired JWT token | Log in again to obtain a fresh access token |
| Database initialization errors | SQLite file permissions or locked database | Delete `deployhub.db` and restart to reinitialize |
| Docker Compose fails | `.env` file missing or Docker not running | Create `backend/.env` from `.env.example`; ensure Docker daemon is running |
| AWS integration not working | Deploy endpoint not registered | The `/deploy` route is commented out in `app.py`; AWS services exist but are not exposed via active API |

## Security Considerations

### Authentication and Authorization

- JWT access tokens are used for API authentication
- Tokens have a configurable expiration (default: 60 minutes)
- Passwords are hashed using bcrypt via `passlib`
- Role-based access control distinguishes between `user` and `admin` roles
- Protected routes require a valid Bearer token in the `Authorization` header

### Secret Handling

- `SECRET_KEY` is used for JWT signing — must be changed from the default in production
- AWS credentials are read from environment variables — never hardcode them
- Environment variable values are masked in API responses
- `.env` file should be excluded from version control

### Known Limitations

- No rate limiting on authentication endpoints
- No password complexity enforcement beyond basic validation
- No multi-factor authentication
- No HTTPS/TLS configuration included (use a reverse proxy in production)
- AWS credentials in `.env` require careful access control

## Roadmap

### Completed

- User authentication and authorization (JWT + bcrypt)
- Application lifecycle management (CRUD)
- Repository connection and scanning
- Build and runtime configuration management
- Environment variable management
- Health check configuration
- Deployment preferences
- Readiness evaluation across modules
- Deployment orchestration with async execution
- Pipeline tracking and dashboard
- Docker containerization support

### In Progress / Partially Implemented

- AWS EC2 and Lambda integration (service layer exists, API endpoint not active)
- Jenkins integration (service files exist, integration unverified)

### Future Improvements

- Multiple EC2 hosts for horizontal scaling
- Automated rollback on deployment failure
- Enhanced monitoring and alerting
- Managed container orchestration (Kubernetes/ECS)
- Production-grade security enhancements
- Git provider expansion (GitHub, GitLab, Bitbucket OAuth)
- Rate limiting and API throttling
- Multi-factor authentication

## Contributing

Contributions are welcome. To contribute:

1. Fork the repository or clone it locally
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Make your changes
4. Run relevant test scripts from the `scripts/` directory
5. Commit your changes: `git commit -m "Add your feature"`
6. Push to your branch: `git push origin feature/your-feature-name`
7. Submit a pull request

Please ensure your changes follow the existing code style and include appropriate error handling.

## License

No license file has been specified for this project. The license has not yet been determined.

## Contact and Support

No contact information or support links have been specified for this project. For questions or issues, please refer to the project documentation or open an issue in the repository.