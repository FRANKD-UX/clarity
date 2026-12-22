class Problem(Exception):
    def __init__(self, status, code, message, retryable=False):
        self.status = status
        self.error = {"code": code, "message": message, "retryable": retryable}
        super().__init__(message)
