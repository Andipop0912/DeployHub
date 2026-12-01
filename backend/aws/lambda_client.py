import json
import logging

import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import (
    ClientError,
    ConnectTimeoutError,
    CredentialRetrievalError,
    NoCredentialsError,
)

from aws.lambda_config import LambdaConfig
from aws.lambda_response import LambdaResponse
from aws.exceptions import (
    AWSCredentialsMissingError,
    LambdaNotFoundError,
    LambdaAccessDeniedError,
    LambdaInvocationTimeoutError,
    LambdaSerializationError,
    LambdaNetworkError,
    LambdaUnexpectedError,
)

logger = logging.getLogger(__name__)


class LambdaClient:
    """
    Dedicated AWS Lambda client.

    Handles:
    - Lambda invocation
    - Payload serialization
    - Response parsing
    - AWS exception translation

    Business logic should NOT be placed here.
    """

    ALLOWED_INVOCATION_TYPES = {
        "Event",
        "RequestResponse",
        "DryRun",
    }

    def __init__(self, config: LambdaConfig, aws_access_key_id: str = None, aws_secret_access_key: str = None, aws_session_token: str = None, region_name: str = None, session: boto3.Session = None):
        self.config = config
        self.aws_access_key_id = aws_access_key_id
        self.aws_secret_access_key = aws_secret_access_key
        self.aws_session_token = aws_session_token
        self.region_name = region_name or config.region_name
        self.session = session
        self._client = None

    def _get_client(self):
        """
        Lazily create the boto3 Lambda client.

        Credentials are loaded dynamically if custom credentials are provided,
        otherwise it defaults to the standard AWS SDK credential provider chain.
        """

        if self._client is not None:
            return self._client

        try:
            botocore_config = BotoConfig(
                connect_timeout=self.config.timeout,
                read_timeout=self.config.timeout,
                retries={
                    "max_attempts": 3,
                    "mode": "standard",
                },
            )

            # Build dynamic session
            if self.session:
                self._client = self.session.client(
                    "lambda",
                    config=botocore_config,
                )
            else:
                session_kwargs = {}
                if self.aws_access_key_id:
                    session_kwargs["aws_access_key_id"] = self.aws_access_key_id
                if self.aws_secret_access_key:
                    session_kwargs["aws_secret_access_key"] = self.aws_secret_access_key
                if self.aws_session_token:
                    session_kwargs["aws_session_token"] = self.aws_session_token

                if session_kwargs:
                    session = boto3.Session(**session_kwargs)
                    self._client = session.client(
                        "lambda",
                        region_name=self.region_name,
                        config=botocore_config,
                    )
                else:
                    self._client = boto3.client(
                        "lambda",
                        region_name=self.region_name,
                        config=botocore_config,
                    )

            logger.info(
                "AWS Lambda client initialized for region '%s'.",
                self.region_name,
            )

            return self._client

        except (NoCredentialsError, CredentialRetrievalError) as e:
            logger.exception("AWS credentials could not be loaded.")
            raise AWSCredentialsMissingError(str(e))

        except Exception as e:
            logger.exception("Failed to initialize AWS Lambda client.")
            raise LambdaUnexpectedError(
                f"Failed to initialize boto3 client: {str(e)}"
            )

    def invoke(self, payload: dict) -> LambdaResponse:
        """
        Invoke the configured AWS Lambda function.
        """

        client = self._get_client()

        try:
            payload_bytes = json.dumps(payload).encode("utf-8")

        except (TypeError, ValueError) as e:
            raise LambdaSerializationError(
                f"Payload serialization failed: {str(e)}"
            )

        invocation_type = self.config.invocation_type

        if invocation_type not in self.ALLOWED_INVOCATION_TYPES:
            raise ValueError(
                f"Invalid InvocationType '{invocation_type}'. "
                f"Expected one of {self.ALLOWED_INVOCATION_TYPES}"
            )

        logger.info(
            "Invoking Lambda '%s' with InvocationType '%s'.",
            self.config.function_name,
            invocation_type,
        )

        try:
            response = client.invoke(
                FunctionName=self.config.function_name,
                InvocationType=invocation_type,
                Payload=payload_bytes,
            )

            status_code = response.get("StatusCode")
            request_id = response.get(
                "ResponseMetadata", {}
            ).get("RequestId", "unknown")

            logger.info(
                "Lambda invocation completed. StatusCode=%s RequestId=%s",
                status_code,
                request_id,
            )

            # --------------------------------------------------
            # Asynchronous Invocation
            # --------------------------------------------------

            if invocation_type == "Event":

                if status_code in (200, 202, 204):
                    return LambdaResponse(
                        accepted=True,
                        execution_id=request_id,
                        message="Deployment accepted.",
                    )

                raise LambdaUnexpectedError(
                    f"Unexpected Lambda status code: {status_code}"
                )

            # --------------------------------------------------
            # Synchronous Invocation
            # --------------------------------------------------

            response_payload = response.get("Payload")

            if response_payload is None:
                return LambdaResponse(
                    accepted=True,
                    execution_id=request_id,
                    message="Deployment accepted (Empty Response).",
                )

            body = json.loads(
                response_payload.read().decode("utf-8")
            )

            if "FunctionError" in response:
                raise LambdaUnexpectedError(
                    f"Lambda execution failed: {body}"
                )

            return LambdaResponse.from_dict(body)

        except ConnectTimeoutError as e:
            logger.exception("Lambda connection timed out.")
            raise LambdaInvocationTimeoutError(str(e))

        except ClientError as e:

            error_code = e.response.get("Error", {}).get("Code")
            error_message = e.response.get("Error", {}).get("Message", "")

            logger.exception(
                "AWS ClientError: %s - %s",
                error_code,
                error_message,
            )

            if error_code == "ResourceNotFoundException":
                raise LambdaNotFoundError(
                    f"Lambda '{self.config.function_name}' not found."
                )

            if error_code in (
                "AccessDeniedException",
                "UnrecognizedClientException",
                "InvalidSignatureException",
            ):
                raise LambdaAccessDeniedError(error_message)

            raise LambdaUnexpectedError(
                f"{error_code}: {error_message}"
            )

        except LambdaUnexpectedError:
            raise

        except Exception as e:

            logger.exception("Unexpected Lambda invocation error.")

            error = str(e).lower()

            if "timeout" in error:
                raise LambdaInvocationTimeoutError(str(e))

            if "connection" in error or "endpoint" in error:
                raise LambdaNetworkError(str(e))

            raise LambdaUnexpectedError(str(e))