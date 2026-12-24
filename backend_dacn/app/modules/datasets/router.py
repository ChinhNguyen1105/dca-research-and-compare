from math import ceil
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.modules.datasets.service import DatasetService
from app.modules.datasets.schemas import (
    DatasetDetailSchema,
    DatasetFromUrlRequest,
    DatasetPreviewResponse,
    DatasetUpdateRequest,
    DatasetValidationRequest,
)
from app.shared.dependencies.common import (
    get_database,
    get_pagination_params,
)
from app.shared.schemas.pagination import PaginationParams


router = APIRouter(prefix="/datasets", tags=["Datasets"])


def get_dataset_service(
    db: Session = Depends(get_database),
) -> DatasetService:
    return DatasetService(db)


DatasetServiceDependency = Annotated[
    DatasetService,
    Depends(get_dataset_service),
]


def _dataset_id(dataset) -> str:
    return f"ds_{dataset.id}"


def _dataset_data(dataset) -> dict:
    return {
        "dataset_id": _dataset_id(dataset),
        "name": dataset.name,
        "file_size": dataset.file_size,
        "row_count": dataset.row_count,
        "column_count": dataset.column_count,
        "status": dataset.status,
        "created_at": dataset.created_at,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    service: DatasetServiceDependency,
    file: Annotated[UploadFile, File(...)],
    has_header: Annotated[bool, Form()] = True,
    delimiter: Annotated[str, Form()] = ",",
    encoding: Annotated[str, Form()] = "utf-8",
    target_column: Annotated[str | None, Form()] = None,
    description: Annotated[str | None, Form()] = None,
):
    content = await file.read()

    dataset = service.upload_dataset(
        content=content,
        original_filename=file.filename or "dataset.csv",
        has_header=has_header,
        delimiter=delimiter,
        encoding=encoding,
        target_column=target_column,
        description=description,
    )

    return {
        "success": True,
        "message": "Dataset uploaded successfully.",
        "data": _dataset_data(dataset),
    }


@router.get("")
def list_datasets(
    service: DatasetServiceDependency,
    pagination: PaginationParams = Depends(get_pagination_params),
    dataset_status: Annotated[str | None, Query(alias="status")] = None,
):
    datasets, total_items = service.list_datasets(
        pagination,
        status=dataset_status,
    )

    total_pages = ceil(total_items / pagination.page_size) if total_items else 0

    return {
        "success": True,
        "data": [_dataset_data(dataset) for dataset in datasets],
        "pagination": {
            "page": pagination.page,
            "page_size": pagination.page_size,
            "total_items": total_items,
            "total_pages": total_pages,
        },
    }


@router.get("/benchmarks")
def list_benchmarks(service: DatasetServiceDependency):
    return {
        "success": True,
        "data": service.list_benchmarks(),
    }


@router.post("/benchmarks/{benchmark_name}", status_code=status.HTTP_201_CREATED)
def import_benchmark_dataset(
    benchmark_name: str,
    service: DatasetServiceDependency,
):
    dataset = service.import_benchmark(benchmark_name)
    return {
        "success": True,
        "message": f"Benchmark dataset '{benchmark_name}' imported and validated.",
        "data": _dataset_data(dataset),
    }


@router.post("/from-url", status_code=status.HTTP_201_CREATED)
def import_dataset_from_url(
    payload: DatasetFromUrlRequest,
    service: DatasetServiceDependency,
):
    dataset = service.import_from_url(
        url=payload.url,
        name=payload.name,
        has_header=payload.has_header,
        delimiter=payload.delimiter,
        encoding=payload.encoding,
        target_column=payload.target_column,
        description=payload.description,
    )
    return {
        "success": True,
        "message": "Dataset imported from URL successfully.",
        "data": _dataset_data(dataset),
    }


@router.get("/{dataset_id}")
def get_dataset(
    dataset_id: str,
    service: DatasetServiceDependency,
):
    dataset = service.get_dataset(dataset_id)

    data = _dataset_data(dataset)
    data.update({
        "has_header": dataset.has_header,
        "delimiter": dataset.delimiter,
        "encoding": dataset.encoding,
        "target_column": dataset.target_column,
        "description": dataset.description,
    })

    return {
        "success": True,
        "data": data,
    }


@router.get("/{dataset_id}/preview")
def get_dataset_preview(
    dataset_id: str,
    service: DatasetServiceDependency,
    limit: Annotated[int, Query(ge=1)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
    columns: str = "All",
):
    result = service.get_dataset_preview(
        dataset_id,
        limit=limit,
        offset=offset,
        columns=columns,
    )

    return {
        "success": True,
        "data": result,
    }


@router.post("/{dataset_id}/validate")
def validate_dataset(
    dataset_id: str,
    payload: DatasetValidationRequest,
    service: DatasetServiceDependency,
):
    result = service.validate_dataset(
        dataset_id,
        target_column=payload.target_column,
        check_duplicates=payload.check_duplicates,
        check_missing_values=payload.check_missing_values,
        check_invalid_values=payload.check_invalid_values,
    )

    return {
        "success": True,
        "message": "Dataset validation completed.",
        "data": result,
    }


@router.patch("/{dataset_id}")
def update_dataset(
    dataset_id: str,
    payload: DatasetUpdateRequest,
    service: DatasetServiceDependency,
):
    values = payload.model_dump(exclude_unset=True)
    dataset = service.update_dataset(dataset_id, **values)

    return {
        "success": True,
        "message": "Dataset metadata updated successfully.",
        "data": _dataset_data(dataset),
    }


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: str,
    service: DatasetServiceDependency,
):
    service.delete_dataset(dataset_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
