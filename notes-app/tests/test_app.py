from unittest.mock import MagicMock

import app as app_module


def test_health():
    resp = app_module.app.test_client().get('/health')
    assert resp.status_code == 200
    assert resp.get_json()['status'] == 'ok'


def test_add_note_with_fake_db(monkeypatch):
    cur = MagicMock()
    cur.fetchone.return_value = (42,)
    conn = MagicMock()
    conn.__enter__.return_value = conn
    conn.cursor.return_value.__enter__.return_value = cur
    monkeypatch.setattr(app_module, 'get_conn', lambda: conn)

    resp = app_module.app.test_client().post('/notes', json={'title': 'тест', 'body': 'x'})

    assert resp.status_code == 201
    assert resp.get_json() == {'id': 42}
    cur.execute.assert_called_once()
    assert cur.execute.call_args[0][1] == ('тест', 'x')


def test_add_note_requires_title():
    resp = app_module.app.test_client().post('/notes', json={'body': 'без заголовка'})
    assert resp.status_code == 400
