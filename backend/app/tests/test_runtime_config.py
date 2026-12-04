import io
from types import SimpleNamespace

import pytest
from werkzeug.datastructures import FileStorage

from app import create_app
from app.services import storage, ticket_service


@pytest.mark.parametrize("secret", [None, "", "   "])
def test_missing_jwt_secret_stops_startup(secret):
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        create_app({"JWT_SECRET_KEY": secret})


def test_cron_requires_secret(app, monkeypatch):
    calls = []
    monkeypatch.setattr(ticket_service, "escalate_overdue_tickets", lambda: (calls.append(True) or (2, 1)))
    client = app.test_client()
    assert client.get("/api/tickets/cron/escalate").status_code == 401
    app.config["CRON_SECRET"] = "test-cron-secret"
    assert client.get("/api/tickets/cron/escalate", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert calls == []
    response = client.get("/api/tickets/cron/escalate", headers={"Authorization": "Bearer test-cron-secret"})
    assert response.status_code == 200
    assert response.json["escalated_to_urgent"] == 2
    assert len(calls) == 1


def test_s3_upload_download_without_disk(app, monkeypatch, tmp_path):
    objects = {}
    def put_object(**kwargs):
        objects[kwargs["Key"]] = kwargs["Body"].read()
    client = SimpleNamespace(put_object=put_object, get_object=lambda **kwargs: {"Body": io.BytesIO(objects[kwargs["Key"]])})
    monkeypatch.setattr(storage, "s3_client", lambda: client)
    app.config.update(STORAGE_BACKEND="s3", S3_BUCKET="test", UPLOAD_FOLDER=str(tmp_path / "unused"))
    file = FileStorage(stream=io.BytesIO(b"attachment"), filename="test.txt")
    assert storage.save_file(file, "key") == 10
    attachment = SimpleNamespace(storage_name="key", filename="test.txt", content_type="text/plain")
    with app.test_request_context():
        response = storage.download_file(attachment)
        response.direct_passthrough = False
        assert response.get_data() == b"attachment"
    assert not (tmp_path / "unused").exists()
