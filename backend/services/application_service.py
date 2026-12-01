
import os
import re
from urllib.parse import urlparse

from sqlalchemy.orm import Session
from sqlalchemy import or_, desc

from app.models import Application, Repository
from services.detector_service import detect_project
from schemas.auth import ValidationError


class ApplicationService:
    """
    Service class managing Application CRUD operations, slug generation,
    and framework auto-detection.
    """

    @staticmethod
    def generate_slug(db: Session, name: str) -> str:
        base_slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        base_slug = re.sub(r"-+", "-", base_slug)
        if not base_slug:
            base_slug = "app"

        slug = base_slug
        counter = 1
        while db.query(Application).filter(Application.slug == slug).first():
            slug = f"{base_slug}-{counter}"
            counter += 1
        return slug

    @staticmethod
    def create_application(
        db: Session,
        owner_id: int,
        name: str,
        repository_url: str,
        description: str | None = None,
        default_branch: str = "main",
        root_directory: str | None = None,
        dockerfile_path: str | None = None,
        build_command: str | None = None,
        run_command: str | None = None,
        visibility: str = "private",
        framework: str = "custom"
    ) -> Application:

        existing = db.query(Application).filter(
            Application.owner_id == owner_id,
            Application.name == name
        ).first()

        if existing:
            raise ValidationError({
                "name": "An application with this name already exists in your account"
            })

        slug = ApplicationService.generate_slug(db, name)
        language = None

        if os.path.isdir(repository_url):
            detect_res = detect_project(repository_url)

            if detect_res.get("success"):
                detected_type = detect_res.get("project_type")

                if detected_type == "Flask":
                    framework = "flask"
                    language = "python"
                elif detected_type == "React/Node":
                    framework = "react"
                    language = "javascript"
                elif detected_type == "Spring Boot":
                    framework = "springboot"
                    language = "java"
                elif detected_type == "Docker":
                    framework = "docker"
                    language = "dockerfile"

                status = "configured"
            else:
                status = "draft"
        else:
            status = "draft"

        if framework != "custom":
            status = "configured"

        app = Application(
            name=name,
            slug=slug,
            description=description,
            repository_url=repository_url,
            default_branch=default_branch,
            root_directory=root_directory,
            dockerfile_path=dockerfile_path,
            build_command=build_command,
            run_command=run_command,
            status=status,
            visibility=visibility,
            framework=framework,
            language=language,
            owner_id=owner_id
        )

        db.add(app)
        db.flush()

        if repository_url and repository_url.startswith("http"):
            parsed = urlparse(repository_url)
            parts = parsed.path.strip("/").replace(".git", "").split("/")

            if len(parts) >= 2:
                repo_args = {
                    "application_id": app.id,
                    "provider": "github",
                    "repository_owner": parts[0],
                    "repository_name": parts[1],
                    "repository_url": repository_url,
                    "clone_url": repository_url,
                    "default_branch": default_branch,
                    "current_branch": default_branch,
                    "visibility": "private",
                    "status": "connected",
                    "sync_strategy": "manual",
                    "health": "healthy"
                }
                if hasattr(Repository, "provider_type"):
                    repo_args["provider_type"] = "unknown"
                repo = Repository(**repo_args)
                db.add(repo)

        db.commit()
        db.refresh(app)
        return app

    @staticmethod
    def get_application(db: Session, app_id: int, owner_id: int):
        return db.query(Application).filter(
            Application.id == app_id,
            Application.owner_id == owner_id
        ).first()

    @staticmethod
    def update_application(db: Session, app_id: int, owner_id: int, update_data: dict):
        app = ApplicationService.get_application(db, app_id, owner_id)
        if not app:
            return None

        new_name = update_data.get("name")
        if new_name and new_name != app.name:
            existing = db.query(Application).filter(
                Application.owner_id == owner_id,
                Application.name == new_name,
                Application.id != app_id
            ).first()
            if existing:
                raise ValidationError({"name": "An application with this name already exists in your account"})
            app.name = new_name
            app.slug = ApplicationService.generate_slug(db, new_name)

        for field in [
            "description", "repository_url", "default_branch", "root_directory",
            "dockerfile_path", "build_command", "run_command", "status",
            "visibility", "framework"
        ]:
            if field in update_data:
                setattr(app, field, update_data[field])
                if field == "framework" and update_data[field] != "custom":
                    app.status = "configured"

        db.commit()
        db.refresh(app)
        return app

    @staticmethod
    def delete_application(db: Session, app_id: int, owner_id: int):
        app = ApplicationService.get_application(db, app_id, owner_id)
        if not app:
            return False
        db.delete(app)
        db.commit()
        return True

    @staticmethod
    def archive_application(db: Session, app_id: int, owner_id: int):
        app = ApplicationService.get_application(db, app_id, owner_id)
        if not app:
            return None
        app.status = "archived"
        db.commit()
        db.refresh(app)
        return app

    @staticmethod
    def list_applications(db: Session, owner_id: int, status=None, framework=None,
                          visibility=None, search=None, sort_by="created_at",
                          sort_dir="desc", limit=10, offset=0):

        query = db.query(Application).filter(Application.owner_id == owner_id)

        if status:
            query = query.filter(Application.status == status)
        if framework:
            query = query.filter(Application.framework == framework)
        if visibility:
            query = query.filter(Application.visibility == visibility)

        if search:
            s = f"%{search}%"
            query = query.filter(or_(
                Application.name.like(s),
                Application.description.like(s),
                Application.repository_url.like(s)
            ))

        total = query.count()

        sort_col = getattr(Application, sort_by, Application.created_at)
        query = query.order_by(desc(sort_col) if sort_dir.lower() == "desc" else sort_col)

        return query.limit(limit).offset(offset).all(), total

    @staticmethod
    def get_application_by_id(db: Session, app_id: int):
        return db.query(Application).filter(Application.id == app_id).first()
