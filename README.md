# SecureShip

SecureShip is an end-to-end DevSecOps platform designed to demonstrate secure software development, automated security testing, containerization, continuous integration and deployment, Kubernetes orchestration and runtime monitoring.

## Project Objectives

- Implement automated CI/CD pipelines.
- Integrate security throughout the software development lifecycle.
- Automate source code and dependency vulnerability scanning.
- Secure container images and application deployments.
- Deploy applications using Kubernetes.
- Implement application monitoring and observability.

## Technology Stack

| Category | Technologies |
|---|---|
| Application | Python, Flask |
| Database | PostgreSQL |
| Version Control | Git, GitHub |
| Testing | Pytest |
| Containerization | Docker, Docker Compose |
| CI/CD | Jenkins |
| Code Quality | SonarQube |
| Security Scanning | Semgrep, Gitleaks, Trivy |
| Container Registry | Harbor |
| Orchestration | K3s Kubernetes |
| Kubernetes Security | Kubescape |
| Application Security Testing | OWASP ZAP |
| Monitoring | Prometheus, Grafana, Loki |

## Architecture

Architecture documentation is maintained in `docs/architecture.md`.

The planned deployment architecture includes:

1. Source code hosted on GitHub.
2. Jenkins pipeline for continuous integration and delivery.
3. Automated testing and security scanning.
4. Docker image building and vulnerability assessment.
5. Harbor container image registry.
6. Kubernetes deployment using K3s.
7. Runtime security testing and monitoring.

## Application Features

- User registration and authentication.
- Secure password handling.
- Project creation and management.
- Task creation and management.
- JWT-secured REST API.
- Project and task ownership enforcement.
- Database-backed application persistence.
- Automated application tests.

## Docker Deployment

SecureShip runs locally using Docker Compose with two services:

- **Web:** Flask application served by Gunicorn.
- **Database:** PostgreSQL 18 with persistent Docker volume storage.

### Prerequisites

- Docker Engine.
- Docker Compose plugin.
- A configured application `.env` file.

The `.env` file must contain the required Flask and PostgreSQL environment variables. Refer to `.env.example` for the variable names and structure. Never commit actual secrets.

### Run SecureShip

From the `application` directory:

```bash
docker compose build
docker compose up -d
docker compose exec web flask --app run.py db upgrade
```

Access the application at:

`http://127.0.0.1:5000`

### Useful Docker Commands

```bash
# View container status
docker compose ps

# View application logs
docker compose logs web

# View database logs
docker compose logs db

# Restart services
docker compose restart

# Stop services without deleting database data
docker compose down

# Start services again
docker compose up -d
```

**Important:** Avoid `docker compose down -v` unless you intentionally want to delete the PostgreSQL volume and its data.

## Container Security

The application container implements the following security controls:

- Runs as a non-root user (`appuser`).
- Drops all Linux capabilities.
- Enables `no-new-privileges`.
- Restricts the number of processes using a PID limit of 100.
- Binds the application port to localhost.
- Does not publish the PostgreSQL port to the host.
- Uses a named Docker volume for persistent database storage.
- Excludes unnecessary files and secrets from the Docker build context using `.dockerignore`.

## Vulnerability Scanning

Trivy is used to scan the SecureShip Docker image.

The initial scans identified:

- HIGH-severity Debian OS package vulnerabilities.
- An outdated setuptools component reported through pip's embedded SBOM, despite the installed setuptools version being newer.

A diagnostic scan excluding the embedded pip SBOM removed the setuptools findings but identified outstanding Debian OS package vulnerabilities.

These findings are documented for further investigation and remediation. The image is not considered vulnerability-free.

## Project Status

### Completed

- Ubuntu Server development environment setup.
- GitHub repository initialization.
- Flask application development.
- PostgreSQL database integration.
- User authentication and authorization.
- Project CRUD functionality.
- Task CRUD functionality.
- JWT-secured REST API.
- Automated application testing.
- Docker installation and configuration.
- Dockerfile and Docker Compose deployment.
- PostgreSQL container persistence.
- Initial container security hardening.
- Trivy container image vulnerability scanning.

### In Progress

- Jenkins CI/CD pipeline integration.

### Planned

- SonarQube code quality integration.
- Semgrep static application security testing.
- Gitleaks secret scanning.
- Automated dependency vulnerability scanning.
- Harbor container registry.
- K3s Kubernetes deployment.
- Kubescape Kubernetes security assessment.
- OWASP ZAP dynamic application security testing.
- Prometheus, Grafana, and Loki monitoring.
- End-to-end DevSecOps pipeline.
- Final documentation and portfolio website.

## License

MIT
