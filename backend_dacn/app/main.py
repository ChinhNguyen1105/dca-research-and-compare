from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.exceptions import AppException
from app.modules.algorithm_documentation.router import router as algorithm_documentation_router
from app.modules.artifacts import models as artifact_models
from app.modules.artifacts.router import router as artifact_router
from app.modules.comparison import models as comparison_models
from app.modules.comparison.router import router as comparison_router
from app.modules.datasets import models as dataset_models
from app.modules.datasets.router import router as dataset_router
from app.modules.evaluation.router import router as evaluation_router
from app.modules.experiments import models as experiment_models
from app.modules.experiments.router import router as experiment_router
from app.modules.preprocessing import models as preprocessing_models
from app.modules.preprocessing.router import router as preprocessing_router
from app.modules.sensitivity import models as sensitivity_models
from app.modules.sensitivity.router import router as sensitivity_router

app = FastAPI(
    title="Clustering Research & Benchmark API",
    description="API for researching and benchmarking IP-DCA, K-Means, MW-K-Means, and GK-RDCA.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/ip-dca"

app.include_router(dataset_router, prefix=API_PREFIX)
app.include_router(preprocessing_router, prefix=API_PREFIX)
app.include_router(algorithm_documentation_router, prefix=API_PREFIX)
app.include_router(experiment_router, prefix=API_PREFIX)
app.include_router(evaluation_router, prefix=API_PREFIX)
app.include_router(comparison_router, prefix=API_PREFIX)
app.include_router(sensitivity_router, prefix=API_PREFIX)
app.include_router(artifact_router, prefix=API_PREFIX)


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    details = exc.details
    if details is not None and not isinstance(details, list):
        details = [details]
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.message,
            "error": {
                "code": exc.error_code,
                "details": details,
            },
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [
        {
            "field": ".".join(str(part) for part in error["loc"]),
            "message": error["msg"],
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": "Validation failed",
            "error": {
                "code": "INVALID_REQUEST",
                "details": details,
            },
        },
    )


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "success": True,
        "message": "Clustering Research & Benchmark API is running.",
        "data": {"status": "healthy"},
    }
