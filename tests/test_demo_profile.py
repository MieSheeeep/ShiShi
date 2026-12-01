import json

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from backend.profile import install


def test_demo_profile_is_authenticated_scoped_and_whitelisted():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    with engine.begin() as db:
        db.execute(text('CREATE TABLE settings (key TEXT PRIMARY KEY, body TEXT NOT NULL)'))
        db.execute(text('INSERT INTO settings VALUES (:key,:body)'), {
            'key': '1:demo_fixture', 'body': json.dumps({
                'version': 1, 'created_at': 'example', 'secret': 'must-not-return',
                'menu_recipe_ids': [3, 3, 5, True, -1, '8', 9007199254740992],
            })})
    account = {'id': None}

    def current_user():
        if account['id'] is None:
            raise HTTPException(401, '请先登录')
        return account

    app = FastAPI()
    install(app, engine, current_user)
    client = TestClient(app)
    assert client.get('/api/profile/demo').status_code == 401
    account['id'] = 1
    assert client.get('/api/profile/demo').json() == {'enabled': True, 'menu_recipe_ids': [3, 5]}
    account['id'] = 2
    assert client.get('/api/profile/demo').json() == {'enabled': False, 'menu_recipe_ids': []}
    for body in ['invalid json', '[]', '{"version": 2}', '{"version":1,"menu_recipe_ids":{}}']:
        with engine.begin() as db:
            db.execute(text('INSERT INTO settings(key,body) VALUES (:key,:body) ON CONFLICT(key) DO UPDATE SET body=excluded.body'),
                       {'key': '2:demo_fixture', 'body': body})
        response = client.get('/api/profile/demo')
        assert response.status_code == 200
        assert response.json() == {'enabled': body.startswith('{"version":1,'), 'menu_recipe_ids': []}
