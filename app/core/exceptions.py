from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

class CitizenAlertException(Exception):
    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST):
        self.message = message
        self.status_code = status_code
        super().__init__(message)

class NotFoundException(CitizenAlertException):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status.HTTP_404_NOT_FOUND)

class ForbiddenException(CitizenAlertException):
    def __init__(self, message: str = "Not enough permissions"):
        super().__init__(message, status.HTTP_403_FORBIDDEN)

class UnauthorizedException(CitizenAlertException):
    def __init__(self, message: str = "Could not validate credentials"):
        super().__init__(message, status.HTTP_401_UNAUTHORIZED)

def register_exception_handlers(app: FastAPI):
    @app.exception_handler(CitizenAlertException)
    async def citizen_alert_exception_handler(request: Request, exc: CitizenAlertException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "status_code": exc.status_code},
        )
        
    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        # In a real environment, we'd log the stack trace here.
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal server error occurred.", "error": str(exc)},
        )
