class LambdaResponse:
    """
    Strongly typed response model representing AWS Lambda invocation status.
    """
    def __init__(self, accepted: bool, execution_id: str, message: str, data: dict = None):
        self.accepted = accepted
        self.execution_id = execution_id
        self.message = message
        self.data = data

    @classmethod
    def from_dict(cls, data: dict) -> 'LambdaResponse':
        return cls(
            accepted=bool(data.get("accepted", False)),
            execution_id=str(data.get("execution_id", "")),
            message=str(data.get("message", "")),
            data=data.get("data")
        )

    def to_dict(self) -> dict:
        res = {
            "accepted": self.accepted,
            "execution_id": self.execution_id,
            "message": self.message
        }
        if self.data is not None:
            res["data"] = self.data
        return res
