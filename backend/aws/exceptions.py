class LambdaIntegrationError(Exception):
    """Base exception class for DeployHub V2 AWS Lambda integration."""
    pass


class AWSCredentialsMissingError(LambdaIntegrationError):
    """Raised when AWS credentials are not configured in environment or settings."""
    pass


class LambdaNotFoundError(LambdaIntegrationError):
    """Raised when the specified Lambda function does not exist in the region."""
    pass


class LambdaAccessDeniedError(LambdaIntegrationError):
    """Raised when boto3 lacks permissions to invoke the target Lambda function."""
    pass


class LambdaInvocationTimeoutError(LambdaIntegrationError):
    """Raised when the connection or invocation of the Lambda function times out."""
    pass


class LambdaSerializationError(LambdaIntegrationError):
    """Raised when payload serialization fails (e.g. non-serializable datatypes)."""
    pass


class LambdaNetworkError(LambdaIntegrationError):
    """Raised when network connection fails or the AWS endpoint is unreachable."""
    pass


class LambdaUnexpectedError(LambdaIntegrationError):
    """Catch-all exception for unexpected AWS API or botocore errors."""
    pass
