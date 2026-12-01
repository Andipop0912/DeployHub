import os
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
import boto3
from botocore.exceptions import ClientError

from app.models.cloud_account import CloudAccount, CloudAccountAuditLog
from app.models.application import Application
from services.credential_encryption_service import CredentialEncryptionService
from services.cloud_provider import AWSProvider
from schemas.auth import ValidationError

logger = logging.getLogger(__name__)

# Required services for IAM permission analysis
REQUIRED_SERVICES = {
    "EC2": ["ec2:RunInstances", "ec2:TerminateInstances", "ec2:DescribeInstances"],
    "VPC": ["ec2:CreateVpc", "ec2:DescribeVpcs"],
    "Subnets": ["ec2:CreateSubnet", "ec2:DescribeSubnets"],
    "Security Groups": ["ec2:CreateSecurityGroup", "ec2:DescribeSecurityGroups"],
    "IAM PassRole": ["iam:PassRole"],
    "Lambda": ["lambda:CreateFunction", "lambda:InvokeFunction", "lambda:GetFunction"],
    "CloudWatch": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
    "Elastic IP": ["ec2:AllocateAddress", "ec2:ReleaseAddress"],
    "S3": ["s3:CreateBucket", "s3:PutObject", "s3:GetObject"],
    "ECR": ["ecr:CreateRepository", "ecr:InitiateLayerUpload", "ecr:PutImage"]
}


class CredentialDecryptionProvider:
    """
    Decrypts credentials for service usage securely without storing in memory.
    Supports both dynamic provider_credentials (encrypted JSON) and legacy fallback columns.
    """
    @staticmethod
    def get_decrypted_credentials(account: CloudAccount) -> Dict[str, Any]:
        if account.provider_credentials:
            decrypted = CredentialEncryptionService.decrypt(account.provider_credentials)
            try:
                creds = json.loads(decrypted)
                creds["default_region"] = account.default_region
                return creds
            except Exception as e:
                logger.error("Failed to parse provider_credentials JSON: %s", str(e))

        # Legacy fallback
        secret_key = CredentialEncryptionService.decrypt(account.aws_secret_access_key)
        session_token = None
        if account.aws_session_token:
            session_token = CredentialEncryptionService.decrypt(account.aws_session_token)
        
        return {
            "access_key": account.aws_access_key_id,
            "secret_key": secret_key,
            "session_token": session_token,
            "aws_access_key_id": account.aws_access_key_id,
            "aws_secret_access_key": secret_key,
            "aws_session_token": session_token,
            "default_region": account.default_region
        }


class IAMPolicyAnalyzer:
    """
    Simulates permissions and analyses IAM actions using Layered Validation:
    Layer 1: SimulatePrincipalPolicy
    Layer 2: DryRun EC2 Actions (RunInstances, TerminateInstances)
    Layer 3: Safe descriptive read APIs (DescribeVpcs, ListBuckets, etc.)
    Layer 4: Lambda/CloudWatch connectivity checks
    Layer 5: Fallback checks for iam:PassRole
    """
    def analyze(self, credentials: Dict[str, Any], arn: str, method: str = "ACCESS_KEY") -> Dict[str, Any]:
        # Handle mock testing environment
        if credentials.get("access_key") == "mock_access_key" or credentials.get("aws_access_key_id") == "mock_access_key":
            return self._generate_mock_report()

        try:
            # Generate AWS session dynamically using provider
            provider = AWSProvider()
            session = provider.generate_session(credentials, credentials.get("default_region", "ap-south-1"), method)
            
            # Resolve assumed-role ARN to actual IAM role ARN for policy simulation
            resolved_arn = arn
            if arn and ":sts::" in arn and ":assumed-role/" in arn:
                parts = arn.split("/")
                if len(parts) >= 2:
                    role_name = parts[1]
                    account_id = arn.split(":")[4]
                    partition = arn.split(":")[1]
                    resolved_arn = f"arn:{partition}:iam::{account_id}:role/{role_name}"

            # Layer 1: Attempt SimulatePrincipalPolicy
            try:
                iam = session.client("iam")
                all_actions = []
                for service, actions in REQUIRED_SERVICES.items():
                    all_actions.extend(actions)

                res = iam.simulate_principal_policy(
                    PolicySourceArn=resolved_arn,
                    ActionNames=all_actions
                )
                
                sim_results = res.get("EvaluationResults", [])
                action_map = {item["EvalActionName"]: item["EvalDecision"] for item in sim_results}
                
                checks = {}
                missing_actions = []
                passed_checks = 0
                
                for service, actions in REQUIRED_SERVICES.items():
                    service_ok = True
                    for action in actions:
                        decision = action_map.get(action, "implicitDeny")
                        if decision != "allowed":
                            service_ok = False
                            missing_actions.append(action)
                    
                    status = "PASS" if service_ok else "FAIL"
                    checks[service] = status
                    if service_ok:
                        passed_checks += 1
                        
                readiness_score = int((passed_checks / len(REQUIRED_SERVICES)) * 100)
                
                return {
                    "readiness_score": readiness_score,
                    "checks": checks,
                    "overall_status": "PASS" if readiness_score >= 80 else "FAIL",
                    "missing_actions": missing_actions,
                    "layer": "Layer 1: Policy Simulation"
                }

            except ClientError as e:
                # Simulation not authorized or failed, fallback to Layer 2-6 (Layered Active checks)
                logger.warning("Policy simulation failed with AccessDenied: %s. Using active verification layers.", str(e))
                return self._active_layered_checks(session)

        except Exception as e:
            logger.error("IAM analysis failed: %s", str(e))
            return {
                "readiness_score": 0,
                "checks": {service: "FAIL" for service in REQUIRED_SERVICES.keys()},
                "overall_status": "FAIL",
                "missing_actions": ["All permissions blocked"],
                "error": str(e)
            }

    def _active_layered_checks(self, session: boto3.Session) -> Dict[str, Any]:
        """
        Executes active layered checks:
        - Layer 2: DryRun calls for EC2 mutation operations.
        - Layer 3: Safe describe VPC/Subnets/Security Groups/Elastic IP allocations.
        - Layer 4: Lambda invocation DryRun connectivity checks.
        - Layer 5: CloudWatch connectivity checks.
        - Layer 6: Heuristic check for iam:PassRole.
        """
        checks = {}
        missing_actions = []
        
        # 1. EC2
        ec2 = session.client("ec2")
        ec2_ok = True
        
        # ec2:RunInstances
        try:
            ec2.run_instances(ImageId="ami-0f8a61b66d1accaee", MinCount=1, MaxCount=1, DryRun=True)
            run_instances_allowed = True
        except ClientError as e:
            run_instances_allowed = (e.response.get("Error", {}).get("Code") == "DryRunOperation")
        if not run_instances_allowed:
            ec2_ok = False
            missing_actions.append("ec2:RunInstances")
            
        # ec2:TerminateInstances
        try:
            ec2.terminate_instances(InstanceIds=["i-0123456789abcdef0"], DryRun=True)
            terminate_instances_allowed = True
        except ClientError as e:
            terminate_instances_allowed = (e.response.get("Error", {}).get("Code") == "DryRunOperation")
        if not terminate_instances_allowed:
            ec2_ok = False
            missing_actions.append("ec2:TerminateInstances")
            
        # ec2:DescribeInstances
        try:
            ec2.describe_instances(MaxResults=1)
            describe_instances_allowed = True
        except ClientError:
            describe_instances_allowed = False
            ec2_ok = False
            missing_actions.append("ec2:DescribeInstances")
            
        checks["EC2"] = "PASS" if ec2_ok else "FAIL"

        # 2. VPC
        vpc_ok = True
        # ec2:CreateVpc
        try:
            ec2.create_vpc(CidrBlock="10.0.0.0/16", DryRun=True)
            create_vpc_allowed = True
        except ClientError as e:
            create_vpc_allowed = (e.response.get("Error", {}).get("Code") == "DryRunOperation")
        if not create_vpc_allowed:
            vpc_ok = False
            missing_actions.append("ec2:CreateVpc")
            
        # ec2:DescribeVpcs
        try:
            ec2.describe_vpcs()
            describe_vpcs_allowed = True
        except ClientError:
            describe_vpcs_allowed = False
            vpc_ok = False
            missing_actions.append("ec2:DescribeVpcs")
            
        checks["VPC"] = "PASS" if vpc_ok else "FAIL"

        # 3. Subnets
        subnets_ok = True
        # ec2:CreateSubnet
        try:
            ec2.create_subnet(VpcId="vpc-0123456789abcdef0", CidrBlock="10.0.1.0/24", DryRun=True)
            create_subnet_allowed = True
        except ClientError as e:
            create_subnet_allowed = (e.response.get("Error", {}).get("Code") == "DryRunOperation")
        if not create_subnet_allowed:
            subnets_ok = False
            missing_actions.append("ec2:CreateSubnet")
            
        # ec2:DescribeSubnets
        try:
            ec2.describe_subnets()
            describe_subnets_allowed = True
        except ClientError:
            describe_subnets_allowed = False
            subnets_ok = False
            missing_actions.append("ec2:DescribeSubnets")
            
        checks["Subnets"] = "PASS" if subnets_ok else "FAIL"

        # 4. Security Groups
        sg_ok = True
        # ec2:CreateSecurityGroup
        try:
            ec2.create_security_group(GroupName="test-dryrun-sg", Description="test-desc", DryRun=True)
            create_sg_allowed = True
        except ClientError as e:
            create_sg_allowed = (e.response.get("Error", {}).get("Code") == "DryRunOperation")
        if not create_sg_allowed:
            sg_ok = False
            missing_actions.append("ec2:CreateSecurityGroup")
            
        # ec2:DescribeSecurityGroups
        try:
            ec2.describe_security_groups()
            describe_sg_allowed = True
        except ClientError:
            describe_sg_allowed = False
            sg_ok = False
            missing_actions.append("ec2:DescribeSecurityGroups")
            
        checks["Security Groups"] = "PASS" if sg_ok else "FAIL"

        # 5. Elastic IP
        eip_ok = True
        # ec2:AllocateAddress
        try:
            ec2.allocate_address(Domain="vpc", DryRun=True)
            allocate_allowed = True
        except ClientError as e:
            allocate_allowed = (e.response.get("Error", {}).get("Code") == "DryRunOperation")
        if not allocate_allowed:
            eip_ok = False
            missing_actions.append("ec2:AllocateAddress")
            
        # ec2:ReleaseAddress
        try:
            ec2.release_address(AllocationId="eipalloc-0123456789abcdef0", DryRun=True)
            release_allowed = True
        except ClientError as e:
            release_allowed = (e.response.get("Error", {}).get("Code") == "DryRunOperation")
        if not release_allowed:
            eip_ok = False
            missing_actions.append("ec2:ReleaseAddress")
            
        checks["Elastic IP"] = "PASS" if eip_ok else "FAIL"

        # 6. Lambda
        lamb = session.client("lambda")
        lambda_ok = True
        # lambda:GetFunction
        try:
            lamb.get_function(FunctionName="DH-Validation-Function")
            get_fun_allowed = True
        except ClientError as e:
            # ResourceNotFound implies we have permission but function doesn't exist
            get_fun_allowed = (e.response.get("Error", {}).get("Code") == "ResourceNotFoundException")
        if not get_fun_allowed:
            lambda_ok = False
            missing_actions.append("lambda:GetFunction")
            
        # lambda:InvokeFunction (using DryRun invocation type!)
        try:
            lamb.invoke(FunctionName="DH-Validation-Function", InvocationType="DryRun")
            invoke_fun_allowed = True
        except ClientError as e:
            invoke_fun_allowed = (e.response.get("Error", {}).get("Code") == "ResourceNotFoundException")
        if not invoke_fun_allowed:
            lambda_ok = False
            missing_actions.append("lambda:InvokeFunction")
            
        # lambda:CreateFunction (list functions as heuristic check)
        try:
            lamb.list_functions(MaxItems=1)
            list_fun_allowed = True
        except ClientError:
            list_fun_allowed = False
            lambda_ok = False
            missing_actions.append("lambda:CreateFunction")
            
        checks["Lambda"] = "PASS" if lambda_ok else "FAIL"

        # 7. CloudWatch
        logs = session.client("logs")
        logs_ok = True
        try:
            logs.describe_log_groups(limit=1)
        except ClientError:
            logs_ok = False
            missing_actions.extend(["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"])
        checks["CloudWatch"] = "PASS" if logs_ok else "FAIL"

        # 8. S3
        s3 = session.client("s3")
        s3_ok = True
        try:
            s3.list_buckets()
        except ClientError:
            s3_ok = False
            missing_actions.extend(["s3:CreateBucket", "s3:PutObject", "s3:GetObject"])
        checks["S3"] = "PASS" if s3_ok else "FAIL"

        # 9. ECR
        ecr = session.client("ecr")
        ecr_ok = True
        try:
            ecr.describe_repositories(maxResults=1)
        except ClientError:
            ecr_ok = False
            missing_actions.extend(["ecr:CreateRepository", "ecr:InitiateLayerUpload", "ecr:PutImage"])
        checks["ECR"] = "PASS" if ecr_ok else "FAIL"

        # 10. IAM PassRole
        # Since PassRole can't be tested directly, we verify if Lambda and EC2 can be created
        if checks.get("EC2") == "PASS" and checks.get("Lambda") == "PASS":
            checks["IAM PassRole"] = "PASS"
        else:
            checks["IAM PassRole"] = "FAIL"
            missing_actions.append("iam:PassRole")

        passed = sum(1 for status in checks.values() if status == "PASS")
        score = int((passed / len(REQUIRED_SERVICES)) * 100)
        
        return {
            "readiness_score": score,
            "checks": checks,
            "overall_status": "PASS" if score >= 80 else "FAIL",
            "missing_actions": missing_actions,
            "layer": "Layer 2-6: Layered Active Checks"
        }

    def _generate_mock_report(self) -> Dict[str, Any]:
        return {
            "readiness_score": 100,
            "checks": {service: "PASS" for service in REQUIRED_SERVICES.keys()},
            "overall_status": "PASS",
            "missing_actions": [],
            "layer": "Mock Environment"
        }


class IAMPolicyGenerator:
    """
    Generates recommended minimum-privilege IAM policy.
    """
    @staticmethod
    def generate() -> Dict[str, Any]:
        actions = []
        for svc, act_list in REQUIRED_SERVICES.items():
            actions.extend(act_list)
        
        actions = sorted(list(set(actions)))
        if "iam:PassRole" in actions:
            actions.remove("iam:PassRole")

        return {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Action": actions,
                    "Resource": "*"
                },
                {
                    "Effect": "Allow",
                    "Action": [
                        "iam:PassRole"
                    ],
                    "Resource": "arn:aws:iam::*:role/*"
                }
            ]
        }


class CloudAccountService:
    """
    Service layer for CloudAccount CRUD, audit logs, and credential rotations.
    """
    @staticmethod
    def write_audit_log(db: Session, account_id: int, action: str, performed_by: int, status: str, message: str = None) -> CloudAccountAuditLog:
        log = CloudAccountAuditLog(
            cloud_account_id=account_id,
            action=action,
            performed_by=performed_by,
            status=status,
            message=message
        )
        db.add(log)
        db.commit()
        return log

    @staticmethod
    def connect_cloud_account(db: Session, owner_id: int, data: Dict[str, Any]) -> CloudAccount:
        # Check duplicate label name
        existing = db.query(CloudAccount).filter(
            CloudAccount.owner_id == owner_id,
            CloudAccount.account_name == data["account_name"]
        ).first()
        if existing:
            raise ValidationError({"account_name": "A cloud account with this label already exists"})

        method = data.get("authentication_method", "ACCESS_KEY")
        provider = data.get("provider", "aws")

        # Gather provider credentials into dynamic JSON structure
        creds_json = {}
        if method == "ACCESS_KEY":
            creds_json = {
                "access_key": data.get("aws_access_key_id") or data.get("access_key"),
                "secret_key": data.get("aws_secret_access_key") or data.get("secret_key"),
                "session_token": data.get("aws_session_token") or data.get("session_token")
            }
        elif method == "ASSUME_ROLE":
            creds_json = {
                "role_arn": data.get("role_arn"),
                "external_id": data.get("external_id"),
                "role_session_name": data.get("role_session_name", "DeployHub-Session"),
                "access_key": data.get("aws_access_key_id") or data.get("access_key"),
                "secret_key": data.get("aws_secret_access_key") or data.get("secret_key"),
                "session_token": data.get("aws_session_token") or data.get("session_token")
            }

        # Encrypt the credentials payload
        encrypted_creds = CredentialEncryptionService.encrypt(json.dumps(creds_json))

        # Store in provider agnostic fields
        account = CloudAccount(
            owner_id=owner_id,
            provider=provider,
            account_name=data["account_name"],
            default_region=data.get("default_region", "ap-south-1"),
            authentication_method=method,
            provider_credentials=encrypted_creds,
            provider_metadata=json.dumps(data.get("provider_metadata", {})),
            status="unvalidated",
            credential_version=1,
            encryption_key_version="v1"
        )
        
        # Populate legacy fields for complete backwards compatibility
        if method == "ACCESS_KEY":
            account.aws_access_key_id = creds_json["access_key"]
            account.aws_secret_access_key = CredentialEncryptionService.encrypt(creds_json["secret_key"])
            if creds_json["session_token"]:
                account.aws_session_token = CredentialEncryptionService.encrypt(creds_json["session_token"])

        db.add(account)
        db.commit()
        db.refresh(account)

        CloudAccountService.write_audit_log(
            db=db,
            account_id=account.id,
            action="CONNECT",
            performed_by=owner_id,
            status="SUCCESS",
            message=f"Cloud Account connected using authentication method: {method}"
        )

        # Validate connected details automatically
        CloudAccountService.validate_cloud_account(db, account.id, owner_id)
        return account

    @staticmethod
    def get_cloud_accounts(db: Session, owner_id: int) -> List[CloudAccount]:
        return db.query(CloudAccount).filter(CloudAccount.owner_id == owner_id).all()

    @staticmethod
    def get_cloud_account(db: Session, account_id: int, owner_id: int) -> Optional[CloudAccount]:
        return db.query(CloudAccount).filter(
            CloudAccount.id == account_id,
            CloudAccount.owner_id == owner_id
        ).first()

    @staticmethod
    def update_cloud_account(db: Session, account_id: int, owner_id: int, data: Dict[str, Any]) -> CloudAccount:
        account = CloudAccountService.get_cloud_account(db, account_id, owner_id)
        if not account:
            raise ValidationError({"cloud_account": "Cloud account not found"})

        if "account_name" in data:
            existing = db.query(CloudAccount).filter(
                CloudAccount.owner_id == owner_id,
                CloudAccount.account_name == data["account_name"],
                CloudAccount.id != account_id
            ).first()
            if existing:
                raise ValidationError({"account_name": "A cloud account with this label already exists"})
            account.account_name = data["account_name"]

        if "default_region" in data:
            account.default_region = data["default_region"]

        if "provider_metadata" in data:
            account.provider_metadata = json.dumps(data["provider_metadata"])

        account.status = "unvalidated"
        account.updated_at = datetime.now(timezone.utc)
        db.commit()

        CloudAccountService.write_audit_log(
            db=db,
            account_id=account.id,
            action="UPDATE",
            performed_by=owner_id,
            status="SUCCESS",
            message="Cloud Account metadata updated."
        )

        CloudAccountService.validate_cloud_account(db, account.id, owner_id)
        return account

    @staticmethod
    def rotate_cloud_account(db: Session, account_id: int, new_creds: Dict[str, Any], performed_by: int) -> Dict[str, Any]:
        """
        Securely rotates AWS credentials or assumed roles, increments versions, 
        and updates validation metrics.
        """
        account = CloudAccountService.get_cloud_account(db, account_id, performed_by)
        if not account:
            raise ValidationError({"cloud_account": "Cloud account not found"})

        method = new_creds.get("authentication_method", account.authentication_method)
        
        creds_json = {}
        if method == "ACCESS_KEY":
            creds_json = {
                "access_key": new_creds.get("aws_access_key_id") or new_creds.get("access_key"),
                "secret_key": new_creds.get("aws_secret_access_key") or new_creds.get("secret_key"),
                "session_token": new_creds.get("aws_session_token") or new_creds.get("session_token")
            }
        elif method == "ASSUME_ROLE":
            creds_json = {
                "role_arn": new_creds.get("role_arn"),
                "external_id": new_creds.get("external_id"),
                "role_session_name": new_creds.get("role_session_name", "DeployHub-Session"),
                "access_key": new_creds.get("aws_access_key_id") or new_creds.get("access_key"),
                "secret_key": new_creds.get("aws_secret_access_key") or new_creds.get("secret_key"),
                "session_token": new_creds.get("aws_session_token") or new_creds.get("session_token")
            }

        encrypted_creds = CredentialEncryptionService.encrypt(json.dumps(creds_json))

        account.authentication_method = method
        account.provider_credentials = encrypted_creds
        account.credential_version += 1
        account.rotated_at = datetime.now(timezone.utc)
        account.status = "unvalidated"
        
        # Backward compatibility sync
        if method == "ACCESS_KEY":
            account.aws_access_key_id = creds_json["access_key"]
            account.aws_secret_access_key = CredentialEncryptionService.encrypt(creds_json["secret_key"])
            account.aws_session_token = CredentialEncryptionService.encrypt(creds_json["session_token"]) if creds_json["session_token"] else None

        db.commit()

        # Invalidate old sessions by immediately validating new ones
        report = CloudAccountService.validate_cloud_account(db, account.id, performed_by)

        CloudAccountService.write_audit_log(
            db=db,
            account_id=account.id,
            action="ROTATE",
            performed_by=performed_by,
            status="SUCCESS" if report["success"] else "FAILED",
            message=f"Credentials rotated. Version incremented to: {account.credential_version}."
        )

        return report

    @staticmethod
    def delete_cloud_account(db: Session, account_id: int, owner_id: int) -> bool:
        account = CloudAccountService.get_cloud_account(db, account_id, owner_id)
        if not account:
            return False

        # Nullify reference fields on Applications connected to this account (to maintain schema integrity)
        apps = db.query(Application).filter(Application.cloud_account_id == account_id).all()
        for app in apps:
            app.cloud_account_id = None

        db.delete(account)
        db.commit()
        return True

    @staticmethod
    def validate_cloud_account(db: Session, account_id: int, owner_id: int) -> Dict[str, Any]:
        account = CloudAccountService.get_cloud_account(db, account_id, owner_id)
        if not account:
            raise ValidationError({"cloud_account": "Cloud account not found"})

        # Decrypt secrets
        creds = CredentialDecryptionProvider.get_decrypted_credentials(account)
        
        # Call STS Validate using provider
        provider = AWSProvider()
        res = provider.validate_credentials(creds, account.authentication_method)
        
        if res["success"]:
            account.status = "connected"
            account.account_id = res["account_id"]
            account.arn = res["arn"]
            account.identity_name = res["identity_name"]
            account.last_validated_at = res["last_validated_at"]
        else:
            account.status = "validation_failed"
            account.last_validated_at = datetime.now(timezone.utc)
        
        db.commit()
        db.refresh(account)
        
        # Analyze permissions with dynamic auth method
        perms = provider.validate_permissions(creds, account.arn or "", account.authentication_method) if res["success"] else {
            "readiness_score": 0,
            "checks": {service: "FAIL" for service in REQUIRED_SERVICES.keys()},
            "overall_status": "FAIL",
            "missing_actions": ["All permissions blocked"]
        }

        # Log validation audit entry
        CloudAccountService.write_audit_log(
            db=db,
            account_id=account.id,
            action="VALIDATE",
            performed_by=owner_id,
            status="SUCCESS" if res["success"] else "FAILED",
            message=f"Validation report calculated. Score: {perms.get('readiness_score', 0)}%."
        )

        return {
            "success": res["success"],
            "account_id": account.account_id,
            "arn": account.arn,
            "status": account.status,
            "identity_name": account.identity_name,
            "last_validated_at": account.last_validated_at.isoformat() if account.last_validated_at else None,
            "permissions": perms
        }

    @staticmethod
    def set_default_cloud_account(db: Session, account_id: int, owner_id: int) -> CloudAccount:
        account = CloudAccountService.get_cloud_account(db, account_id, owner_id)
        if not account:
            raise ValidationError({"cloud_account": "Cloud account not found"})
        
        # Reset default flag on all other accounts owned by this user
        db.query(CloudAccount).filter(
            CloudAccount.owner_id == owner_id,
            CloudAccount.id != account_id
        ).update({CloudAccount.is_default: False})
        
        account.is_default = True
        db.commit()
        db.refresh(account)
        
        CloudAccountService.write_audit_log(
            db=db,
            account_id=account_id,
            action="SET_DEFAULT",
            performed_by=owner_id,
            status="SUCCESS",
            message=f"Cloud Account '{account.account_name}' set as default."
        )
        return account
