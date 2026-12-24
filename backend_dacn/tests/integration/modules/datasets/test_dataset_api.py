from app.modules.datasets.models import Dataset

def upload_sample(client):
    return client.post(
        "/api/ip-dca/datasets",
        files={
            "file": (
                "sample.csv",
                b"name,age\nAlice,20\nBob,25\n",
                "text/csv",
            )
        },
        data={
            "has_header": "true",
            "delimiter": ",",
            "encoding": "utf-8",
            "description": "Integration test dataset",
        },
    )


def test_upload_dataset_api_success(api_client):
    response = upload_sample(api_client)

    assert response.status_code == 201

    body = response.json()
    assert body["success"] is True
    assert body["data"]["dataset_id"].startswith("ds_")
    assert body["data"]["name"] == "sample"
    assert body["data"]["status"] == "UPLOADED"
    assert body["data"]["file_size"] > 0


def test_list_datasets_api_success(api_client):
    upload_response = upload_sample(api_client)
    assert upload_response.status_code == 201

    response = api_client.get(
        "/api/ip-dca/datasets",
        params={"page": 1, "page_size": 10},
    )

    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert len(body["data"]) == 1
    assert body["data"][0]["name"] == "sample"

    pagination = body["pagination"]
    assert pagination["page"] == 1
    assert pagination["page_size"] == 10
    assert pagination["total_items"] == 1
    assert pagination["total_pages"] == 1


def test_get_dataset_detail_api_success(api_client):
    upload_response = upload_sample(api_client)
    dataset_id = upload_response.json()["data"]["dataset_id"]

    response = api_client.get(
        f"/api/ip-dca/datasets/{dataset_id}"
    )

    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert body["data"]["dataset_id"] == dataset_id
    assert body["data"]["name"] == "sample"
    assert body["data"]["has_header"] is True
    assert body["data"]["delimiter"] == ","
    assert body["data"]["encoding"] == "utf-8"
    assert body["data"]["description"] == "Integration test dataset"


def test_preview_dataset_api_success(api_client):
    upload_response = upload_sample(api_client)
    dataset_id = upload_response.json()["data"]["dataset_id"]

    response = api_client.get(
        f"/api/ip-dca/datasets/{dataset_id}/preview"
    )

    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True

    data = body["data"]
    assert data["dataset_id"] == dataset_id
    assert data["columns"] == ["name", "age"]
    assert data["rows"] == [
        ["Alice", "20"],
        ["Bob", "25"],
    ]
    assert data["total_rows"] == 2


def test_validate_dataset_api_success(api_client):
    upload_response = api_client.post(
        "/api/ip-dca/datasets",
        files={
            "file": (
                "sample.csv",
                b"name,age,city\nAlice,20,Hanoi\nBob,25,Danang\n",
                "text/csv",
            )
        },
        data={
            "has_header": "true",
            "delimiter": ",",
            "encoding": "utf-8",
            "target_column": "age",
        },
    )

    assert upload_response.status_code == 201
    dataset_id = upload_response.json()["data"]["dataset_id"]

    response = api_client.post(
        f"/api/ip-dca/datasets/{dataset_id}/validate",
        json={
            "check_duplicates": True,
            "check_missing_values": True,
            "check_invalid_values": True,
        },
    )

    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True

    data = body["data"]
    assert data["dataset_id"] == dataset_id
    assert data["status"] == "READY"
    assert data["is_valid"] is True
    assert data["row_count"] == 2
    assert data["column_count"] == 3
    assert len(data["columns"]) == 3
    assert data["validation_report"]["error_count"] == 0

def test_update_dataset_api_success(api_client):
    upload_response = upload_sample(api_client)
    dataset_id = upload_response.json()["data"]["dataset_id"]

    response = api_client.patch(
        f"/api/ip-dca/datasets/{dataset_id}",
        json={
            "description": "Updated description",
            "target_column": "age",
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is True

    detail_response = api_client.get(
        f"/api/ip-dca/datasets/{dataset_id}"
    )

    assert detail_response.status_code == 200

    data = detail_response.json()["data"]
    assert data["description"] == "Updated description"
    assert data["target_column"] == "age"


def test_delete_dataset_api_success(api_client):
    upload_response = upload_sample(api_client)
    dataset_id = upload_response.json()["data"]["dataset_id"]

    response = api_client.delete(
        f"/api/ip-dca/datasets/{dataset_id}"
    )

    assert response.status_code == 204
    assert response.content == b""

    detail_response = api_client.get(
        f"/api/ip-dca/datasets/{dataset_id}"
    )

    assert detail_response.status_code == 404
    assert detail_response.json()["success"] is False

    list_response = api_client.get("/api/ip-dca/datasets")

    assert list_response.status_code == 200
    assert list_response.json()["pagination"]["total_items"] == 0


def test_get_dataset_api_invalid_id(api_client):
    response = api_client.get(
        "/api/ip-dca/datasets/invalid-id"
    )

    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"]


def test_get_dataset_api_not_found(api_client):
    response = api_client.get(
        "/api/ip-dca/datasets/ds_999999"
    )

    assert response.status_code == 404
    assert response.json()["success"] is False


def test_upload_dataset_api_rejects_non_csv(api_client):
    response = api_client.post(
        "/api/ip-dca/datasets",
        files={
            "file": (
                "sample.xlsx",
                b"not a csv file",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )

    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"]


def test_validate_dataset_api_not_found(api_client):
    response = api_client.post(
        "/api/ip-dca/datasets/ds_999999/validate",
        json={},
    )

    assert response.status_code == 404
    assert response.json()["success"] is False


def test_delete_dataset_api_not_found(api_client):
    response = api_client.delete(
        "/api/ip-dca/datasets/ds_999999"
    )

    assert response.status_code == 404
    assert response.json()["success"] is False


def test_delete_dataset_api_rejects_validating_status(api_client):
    upload_response = upload_sample(api_client)
    dataset_id = upload_response.json()["data"]["dataset_id"]

    dataset = (
        api_client.test_session.query(Dataset)
        .filter(Dataset.id == int(dataset_id.removeprefix("ds_")))
        .one()
    )

    dataset.status = Dataset.STATUS_VALIDATING
    api_client.test_session.commit()

    response = api_client.delete(
        f"/api/ip-dca/datasets/{dataset_id}"
    )

    assert response.status_code == 409

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"]

    api_client.test_session.refresh(dataset)
    assert dataset.status == Dataset.STATUS_VALIDATING
