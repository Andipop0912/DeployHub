import os
import sqlite3
import json
import logging
from config import Config

logger = logging.getLogger(__name__)

def run_migrations():
    """
    Safely runs SQLite migrations for DeployHub.
    Adds new columns dynamically and migrates legacy AWS Access Keys to the provider-agnostic format.
    """
    db_url = Config.DATABASE_URL
    if not db_url.startswith("sqlite:///"):
        logger.info("Non-SQLite database configured. Skipping SQLite-specific migrations.")
        return

    db_path = db_url.replace("sqlite:///", "")
    # If using relative path, resolve against base backend directory
    if not os.path.isabs(db_path):
        from config import BASE_DIR
        db_path = os.path.abspath(os.path.join(BASE_DIR, db_path))

    logger.info("Running SQLite migrations on: %s", db_path)
    
    if not os.path.exists(db_path):
        logger.info("Database file does not exist yet. Skip altering columns.")
        return

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Check tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]

        if "cloud_accounts" in tables:
            # Check existing columns
            cursor.execute("PRAGMA table_info(cloud_accounts);")
            columns = [row[1] for row in cursor.fetchall()]

            # Add is_default column if missing
            if "is_default" not in columns:
                logger.info("Altering table 'cloud_accounts' to add 'is_default'")
                cursor.execute("ALTER TABLE cloud_accounts ADD COLUMN is_default BOOLEAN DEFAULT 0;")

            # Add provider_credentials if missing (just in case of legacy setups)
            if "provider_credentials" not in columns:
                logger.info("Altering table 'cloud_accounts' to add 'provider_credentials'")
                cursor.execute("ALTER TABLE cloud_accounts ADD COLUMN provider_credentials TEXT;")

            if "provider_metadata" not in columns:
                logger.info("Altering table 'cloud_accounts' to add 'provider_metadata'")
                cursor.execute("ALTER TABLE cloud_accounts ADD COLUMN provider_metadata TEXT;")

            if "authentication_method" not in columns:
                logger.info("Altering table 'cloud_accounts' to add 'authentication_method'")
                cursor.execute("ALTER TABLE cloud_accounts ADD COLUMN authentication_method VARCHAR(50) DEFAULT 'ACCESS_KEY';")

            if "credential_version" not in columns:
                logger.info("Altering table 'cloud_accounts' to add 'credential_version'")
                cursor.execute("ALTER TABLE cloud_accounts ADD COLUMN credential_version INTEGER DEFAULT 1;")

            if "encryption_key_version" not in columns:
                logger.info("Altering table 'cloud_accounts' to add 'encryption_key_version'")
                cursor.execute("ALTER TABLE cloud_accounts ADD COLUMN encryption_key_version VARCHAR(50) DEFAULT 'v1';")

            # Data Migration: Migrate legacy access key columns to provider_credentials JSON
            cursor.execute(
                "SELECT id, aws_access_key_id, aws_secret_access_key, aws_session_token, provider_credentials, authentication_method "
                "FROM cloud_accounts;"
            )
            rows = cursor.fetchall()
            for row in rows:
                row_id, access_key, secret_key, session_token, provider_creds, auth_method = row
                
                # If provider_credentials is empty/null but legacy keys are present, perform migration
                if not provider_creds and (access_key or secret_key):
                    from services.credential_encryption_service import CredentialEncryptionService
                    
                    dec_secret = CredentialEncryptionService.decrypt(secret_key) if secret_key else ""
                    dec_token = CredentialEncryptionService.decrypt(session_token) if session_token else None
                    
                    creds_dict = {
                        "access_key": access_key,
                        "secret_key": dec_secret,
                        "session_token": dec_token
                    }
                    
                    enc_creds = CredentialEncryptionService.encrypt(json.dumps(creds_dict))
                    cursor.execute(
                        "UPDATE cloud_accounts SET provider_credentials = ?, authentication_method = ? WHERE id = ?;",
                        (enc_creds, auth_method or "ACCESS_KEY", row_id)
                    )
                    logger.info("Migrated legacy credentials for cloud account ID: %s", row_id)

            conn.commit()

        if "build_configurations" in tables:
            # Check existing columns
            cursor.execute("PRAGMA table_info(build_configurations);")
            build_cols = [row[1] for row in cursor.fetchall()]

            if "confidence_score" not in build_cols:
                logger.info("Altering table 'build_configurations' to add 'confidence_score'")
                cursor.execute("ALTER TABLE build_configurations ADD COLUMN confidence_score REAL DEFAULT 1.0;")

            if "scan_report" not in build_cols:
                logger.info("Altering table 'build_configurations' to add 'scan_report'")
                cursor.execute("ALTER TABLE build_configurations ADD COLUMN scan_report TEXT;")

            conn.commit()

        if "applications" in tables:
    # Check existing columns
            cursor.execute("PRAGMA table_info(applications);")
            app_cols = [row[1] for row in cursor.fetchall()]

    # Add deployment_server_id if missing
            if "deployment_server_id" not in app_cols:
                logger.info("Altering table 'applications' to add 'deployment_server_id'")
                cursor.execute("""
                    ALTER TABLE applications
                    ADD COLUMN deployment_server_id INTEGER
                    REFERENCES deployment_servers(id);
                    """)

            # Add cloud_account_id if missing
            if "cloud_account_id" not in app_cols:
                logger.info("Altering table 'applications' to add 'cloud_account_id'")
                cursor.execute("""
                    ALTER TABLE applications
                    ADD COLUMN cloud_account_id INTEGER
                    REFERENCES cloud_accounts(id);
                """)

            conn.commit()

        if "deployment_servers" in tables:
            cursor.execute("PRAGMA table_info(deployment_servers);")
            ds_cols = [row[1] for row in cursor.fetchall()]

            if "ami_id" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'ami_id'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN ami_id VARCHAR(100);")

            if "security_group_id" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'security_group_id'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN security_group_id VARCHAR(50);")

            if "key_pair_name" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'key_pair_name'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN key_pair_name VARCHAR(100);")

            if "storage_size" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'storage_size'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN storage_size INTEGER DEFAULT 20;")

            if "error_message" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'error_message'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN error_message TEXT;")

            if "agent_status" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'agent_status'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN agent_status VARCHAR(50);")

            if "agent_version" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'agent_version'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN agent_version VARCHAR(50);")

            if "docker_version" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'docker_version'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN docker_version VARCHAR(50);")

            if "bootstrap_version" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'bootstrap_version'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN bootstrap_version VARCHAR(50);")

            if "jenkins_url" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'jenkins_url'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN jenkins_url VARCHAR(255);")

            if "jenkins_version" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'jenkins_version'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN jenkins_version VARCHAR(50);")

            if "jenkins_status" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'jenkins_status'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN jenkins_status VARCHAR(50);")

            if "jenkins_username" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'jenkins_username'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN jenkins_username VARCHAR(100);")

            if "jenkins_api_token" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'jenkins_api_token'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN jenkins_api_token TEXT;")

            if "last_jenkins_check" not in ds_cols:
                logger.info("Altering table 'deployment_servers' to add 'last_jenkins_check'")
                cursor.execute("ALTER TABLE deployment_servers ADD COLUMN last_jenkins_check DATETIME;")

            conn.commit()

        # Check deployments table for new Phase 4 columns
        cursor.execute("PRAGMA table_info(deployments);")
        deployments_columns = [row[1] for row in cursor.fetchall()]
        
        if deployments_columns:
            if "jenkins_job_name" not in deployments_columns:
                logger.info("Altering table 'deployments' to add 'jenkins_job_name'")
                cursor.execute("ALTER TABLE deployments ADD COLUMN jenkins_job_name VARCHAR(100);")

            if "jenkins_build_number" not in deployments_columns:
                logger.info("Altering table 'deployments' to add 'jenkins_build_number'")
                cursor.execute("ALTER TABLE deployments ADD COLUMN jenkins_build_number INTEGER;")

            if "container_port" not in deployments_columns:
                logger.info("Altering table 'deployments' to add 'container_port'")
                cursor.execute("ALTER TABLE deployments ADD COLUMN container_port INTEGER;")

            if "deployment_mode" not in deployments_columns:
                logger.info("Altering table 'deployments' to add 'deployment_mode'")
                cursor.execute("ALTER TABLE deployments ADD COLUMN deployment_mode VARCHAR(30) DEFAULT 'auto';")

            if "cloud_account_id" not in deployments_columns:
                logger.info("Altering table 'deployments' to add 'cloud_account_id'")
                cursor.execute("ALTER TABLE deployments ADD COLUMN cloud_account_id INTEGER REFERENCES cloud_accounts(id);")

            if "existing_server_id" not in deployments_columns:
                logger.info("Altering table 'deployments' to add 'existing_server_id'")
                cursor.execute("ALTER TABLE deployments ADD COLUMN existing_server_id INTEGER REFERENCES deployment_servers(id);")

            if "region" not in deployments_columns:
                logger.info("Altering table 'deployments' to add 'region'")
                cursor.execute("ALTER TABLE deployments ADD COLUMN region VARCHAR(50) DEFAULT 'us-east-1';")

            if "instance_type" not in deployments_columns:
                logger.info("Altering table 'deployments' to add 'instance_type'")
                cursor.execute("ALTER TABLE deployments ADD COLUMN instance_type VARCHAR(50) DEFAULT 't3.micro';")

            if "storage_size" not in deployments_columns:
                logger.info("Altering table 'deployments' to add 'storage_size'")
                cursor.execute("ALTER TABLE deployments ADD COLUMN storage_size INTEGER DEFAULT 20;")
                
            if "logs" not in deployments_columns:
                logger.info("Altering table 'deployments' to add 'logs'")
                cursor.execute("ALTER TABLE deployments ADD COLUMN logs TEXT;")
                
            conn.commit()

        # Phase 5: Creating entirely new tables safely
        # Instead of manual CREATE TABLE scripts, we can tell SQLAlchemy 
        # to generate missing tables without overwriting existing ones.
        logger.info("Ensuring Phase 5 tables exist...")
        from app.db.init_db import engine
        from app.db.base import Base
        Base.metadata.create_all(bind=engine)

        conn.close()
        logger.info("Migrations completed successfully.")
    except Exception as e:
        logger.error("Error running migrations: %s", str(e))
        raise
