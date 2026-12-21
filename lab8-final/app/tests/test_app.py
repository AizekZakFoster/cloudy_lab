import io
from contextlib import contextmanager
from unittest.mock import MagicMock

import app as app_module


def fake_db(monkeypatch, rows):
    cur = MagicMock()
    cur.fetchone.side_effect = rows
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur

    @contextmanager
    def fake_conn():
        yield conn
    monkeypatch.setattr(app_module, 'get_conn', fake_conn)
    return cur


def test_health_does_not_touch_db():
    resp = app_module.app.test_client().get('/health')
    assert resp.status_code == 200 and resp.get_json()['status'] == 'ok'


def test_ready_503_when_db_down(monkeypatch):
    @contextmanager
    def broken():
        raise RuntimeError('db down')
        yield
    monkeypatch.setattr(app_module, 'get_conn', broken)
    resp = app_module.app.test_client().get('/ready')
    assert resp.status_code == 503


def test_attach_uploads_file_and_saves_metadata(monkeypatch):
    cur = fake_db(monkeypatch, [(1,), (7,)])
    s3 = MagicMock()
    monkeypatch.setattr(app_module, 'get_s3', lambda: s3)
    monkeypatch.setenv('S3_BUCKET', 'b')
    resp = app_module.app.test_client().post(
        '/notes/5/attachments', data={'file': (io.BytesIO(b'data'), 'a b.txt')},
        content_type='multipart/form-data')
    assert resp.status_code == 201
    body = resp.get_json()
    assert body['id'] == 7 and body['key'].startswith('notes/5/') and body['key'].endswith('a_b.txt')
    s3.upload_fileobj.assert_called_once()
    assert cur.execute.call_count == 2


def test_attachment_url_404(monkeypatch):
    fake_db(monkeypatch, [None])
    resp = app_module.app.test_client().get('/attachments/99/url')
    assert resp.status_code == 404


def test_attachment_url_is_signed(monkeypatch):
    fake_db(monkeypatch, [('notes/1/x.txt',)])
    s3 = MagicMock()
    s3.generate_presigned_url.return_value = 'http://s3/x?sig'
    monkeypatch.setattr(app_module, 'get_s3', lambda: s3)
    monkeypatch.setenv('S3_BUCKET', 'b')
    resp = app_module.app.test_client().get('/attachments/1/url')
    assert resp.get_json() == {'url': 'http://s3/x?sig'}
    assert s3.generate_presigned_url.call_args.kwargs['ExpiresIn'] == 300
