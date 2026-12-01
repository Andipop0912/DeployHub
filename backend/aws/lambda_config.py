from config import Config


class LambdaConfig:
    """
    Configuration wrapper for AWS Lambda integration.
    Reads settings from the main DeployHub configuration.
    """

    def __init__(self):
        self.region_name = Config.AWS_REGION
        self.function_name = Config.AWS_LAMBDA_FUNCTION_NAME
        self.invocation_type = Config.AWS_LAMBDA_INVOCATION_TYPE
        self.timeout = Config.AWS_LAMBDA_TIMEOUT