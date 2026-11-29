import importlib
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text


@pytest.fixture
def site(tmp_path, monkeypatch):
    monkeypatch.setenv('SHISHI_DATABASE_URL', 'sqlite:///' + str(tmp_path / 'onboarding.db'))
    import backend.main as main
    main = importlib.reload(main)
    with TestClient(main.app) as client:
        yield main, client


def register(client, username='starter'):
    response = client.post('/api/auth/register', json={'username': username, 'password': 'secret123'})
    assert response.status_code == 200
    client.headers['Authorization'] = 'Bearer ' + response.json()['token']
    return response.json()['user']['id']


def test_new_account_is_empty(site):
    main, client = site
    uid = register(client)
    main.store.initialize(main.engine)
    assert client.get('/api/recipes').json() == []
    catalogue = client.get('/api/tags').json()
    assert {group['name'] for group in catalogue['groups']} == {'我的分类', '四季', '厨具', '口味'}
    assert catalogue['tags'] == []
    for _ in range(2):
        assert client.get('/api/settings').json() == {'ingredients': [], 'staples': []}
        fridge = client.get('/api/fridge').json()
        assert fridge['items'] == []
        assert len(fridge['categories']) == 8
    assert client.get('/api/shopping').json() == []
    assert client.get('/api/cooking-summary').json()['meals'] == 0
    with main.engine.connect() as db:
        assert db.execute(text('SELECT key FROM settings')).scalars().all() == [f'{uid}:fridge']


def test_starter_catalogue_requires_login_and_does_not_write(site):
    main, client = site
    assert client.get('/api/starter-recipes').status_code == 401
    assert client.post('/api/starter-recipes/import', json={'names': []}).status_code == 401
    register(client)
    with main.engine.connect() as db:
        before = list(db.connection.driver_connection.iterdump())
    response = client.get('/api/starter-recipes')
    assert response.status_code == 200
    items = response.json()['items']
    assert len(items) == 6
    for item in items:
        assert item.keys() == {'name', 'emoji', 'minutes', 'servings', 'cover', 'tags', 'ingredients_count', 'summary'}
        assert item['summary'] and item['ingredients_count'] > 0
        assert client.get(item['cover']).headers['content-type'] == 'image/jpeg'
    with main.engine.connect() as db:
        assert list(db.connection.driver_connection.iterdump()) == before


def test_import_only_selected_names_in_order_and_skip_duplicates(site):
    _, client = site
    register(client)
    names = ['香煎土豆', '不存在的菜', '番茄炒蛋', '香煎土豆']
    response = client.post('/api/starter-recipes/import', json={'names': names})
    assert response.status_code == 200
    imported = response.json()['imported']
    assert response.json()['count'] == 2
    assert [row['name'] for row in imported] == ['香煎土豆', '番茄炒蛋']
    assert {tag['name'] for tag in imported[1]['tags']} == {'快手菜', '夏天'}
    assert imported[1]['cover'] == '/api/demo/tomato-egg.jpg'
    assert client.post('/api/starter-recipes/import', json={'names': names}).json() == {'imported': [], 'count': 0}
    assert client.get('/api/recipes').json() == imported[::-1]
    register(client, 'another')
    assert client.get('/api/recipes').json() == []
    assert client.post('/api/starter-recipes/import', json={'names': names}).json()['count'] == 2


def test_only_first_account_claims_legacy_data(site):
    main, client = site

    def add_orphan(name):
        body = main.Recipe.model_validate({'name': name, 'ingredients': [{'name': '米'}], 'steps': ['煮熟']})
        with main.engine.begin() as db:
            db.execute(text('INSERT INTO recipes (body) VALUES (:body)'), {'body': body.model_dump_json()})
            db.execute(text("INSERT INTO settings VALUES ('pantry', :body)"),
                       {'body': json.dumps({'ingredients': ['米'], 'staples': []})})

    add_orphan('旧食谱')
    register(client)
    assert [row['name'] for row in client.get('/api/recipes').json()] == ['旧食谱']
    assert client.get('/api/settings').json()['ingredients'][0]['name'] == '米'
    add_orphan('后出现的孤儿食谱')
    register(client, 'second')
    assert client.get('/api/recipes').json() == []
    assert client.get('/api/settings').json()['ingredients'] == []
    with main.engine.connect() as db:
        assert db.execute(text('SELECT COUNT(*) FROM recipes WHERE user_id IS NULL')).scalar() == 1
        assert db.execute(text("SELECT COUNT(*) FROM settings WHERE key='pantry'")).scalar() == 1
