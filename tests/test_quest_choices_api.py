from uuid import uuid4
from tests.test_quests import client, complete


def create(client, **fields):
    return client.post('/api/cooking-sessions', json={'client_id': str(uuid4()), **fields})


def test_three_choices_share_one_stage(client):
    stage = client.get('/api/kitchen-quest').json()['chapters'][0]['stages'][0]
    assert len(stage['choices']) == 3
    option = stage['choices'][1]
    result = create(client, quest_stage='s-1', quest_choice=option['id'])
    assert result.status_code == 200, result.text
    session = result.json()
    assert session['dishes'][0]['snapshot']['name'] == option['name']
    assert session['rank_eligible'] is True
    result = client.patch(f"/api/cooking-sessions/{session['id']}", json={'version': 1, 'dishes': [{'id': session['dishes'][0]['id'], 'outcome': 'success'}]}).json()
    client.post(f"/api/cooking-sessions/{session['id']}/complete", json={'version': result['version']})
    quest = client.get('/api/kitchen-quest').json()
    assert quest['totals']['cleared'] == 1
    assert quest['totals']['stars'] == 2
    assert create(client, quest_stage='s-1', quest_choice='s-2-a').status_code == 404


def test_abandon_penalty_once_and_demotion(client):
    for stage in ('s-1', 's-2', 's-3'):
        complete(client, stage, stars=2)
    before = client.get('/api/kitchen-quest').json()['rank']
    assert before['points'] == 4
    for _ in range(2):
        session = create(client, quest_stage='s-1').json()
        for repeat in range(2):
            result = client.post(f"/api/cooking-sessions/{session['id']}/withdraw", json={'version': 1})
            assert result.status_code == 200
            assert result.json()['abandon_penalty'] == 1
    after = client.get('/api/kitchen-quest').json()['rank']
    assert after['points'] == 2 and after['title'] == '青铜'
    assert client.get('/api/cooking-summary').json()['level']['points'] == 2


def test_manual_does_not_bypass_assessment_and_zero_floor(client):
    session = create(client, manual_name='番茄炒蛋').json()
    patched = client.patch(f"/api/cooking-sessions/{session['id']}", json={'version': 1, 'dishes': [{'id': session['dishes'][0]['id'], 'outcome': 'success'}]}).json()
    client.post(f"/api/cooking-sessions/{session['id']}/complete", json={'version': patched['version']})
    quest = client.get('/api/kitchen-quest').json()
    assert quest['totals']['stars'] == 0
    assert quest['rank']['points'] == 0
    assert create(client, quest_stage='s-8').status_code == 409
    session = create(client, quest_stage='s-1').json()
    client.post(f"/api/cooking-sessions/{session['id']}/withdraw", json={'version': 1})
    assert client.get('/api/kitchen-quest').json()['rank']['points'] == 0


def candidate():
    return {'name': '试验炒饭', 'ingredients': [{'name': '米饭', 'amount': '1 碗'}],
            'steps': ['热油炒散米饭，翻炒至全部热透。']}


def mock_ai(monkeypatch, grade=2):
    from backend import main, ai_recipe
    monkeypatch.setattr(main, 'ai_settings', lambda uid: {'key': 'test-only', 'base': 'https://example.com/v1', 'model': 'mock'})
    monkeypatch.setattr(ai_recipe, '_chat', lambda *args, **kwargs: '{"difficulty": %d, "reason": "需要控制翻炒与火候"}' % grade)


def test_assessment_required_and_bound_to_stage_owner_and_content(client, monkeypatch):
    from backend import main
    monkeypatch.setattr(main, 'ai_settings', lambda uid: {'key': ''})
    body = {'stage_id': 's-1', 'candidate': candidate()}
    assert client.post('/api/kitchen-quest/assessments', json=body).status_code == 409
    mock_ai(monkeypatch)
    response = client.post('/api/kitchen-quest/assessments', json=body)
    assert response.status_code == 200, response.text
    assessment = response.json()
    assert assessment['eligible'] is True
    assert create(client, quest_stage='s-2', quest_assessment_id=assessment['id']).status_code == 409
    started = create(client, quest_stage='s-1', quest_assessment_id=assessment['id'])
    assert started.status_code == 200, started.text
    assert started.json()['dishes'][0]['assessed_difficulty'] == 2
    old_token = client.headers['Authorization']
    other = client.post('/api/auth/register', json={'username': 'another-quest', 'password': 'secret123'}).json()
    client.headers['Authorization'] = 'Bearer ' + other['token']
    assert create(client, quest_stage='s-1', quest_assessment_id=assessment['id']).status_code == 404
    client.headers['Authorization'] = old_token
    monkeypatch.setattr(main, 'ai_settings', lambda uid: {'key': ''})
    assert create(client, quest_stage='s-1', quest_assessment_id=assessment['id']).status_code == 409


def test_assessment_rejects_stale_recipe_and_failure(client, monkeypatch):
    from backend import ai_recipe
    mock_ai(monkeypatch)
    saved = client.post('/api/recipes', json=candidate()).json()
    assessment = client.post('/api/kitchen-quest/assessments', json={'stage_id': 's-1', 'recipe_id': saved['id']}).json()
    saved['steps'][0]['text'] = '改成水煮。'
    changed = client.put('/api/recipes/%s' % saved['id'], json=saved)
    assert changed.status_code == 200, changed.text
    assert create(client, quest_stage='s-1', quest_assessment_id=assessment['id']).status_code == 409
    monkeypatch.setattr(ai_recipe, '_chat', lambda *a, **kw: 'invalid')
    assert client.post('/api/kitchen-quest/assessments', json={'stage_id': 's-1', 'candidate': candidate()}).status_code == 422
    assert create(client, quest_stage='s-1', quest_assessment_id='fabricated').status_code == 404


def test_weak_ai_grade_cannot_start_higher_stage(client, monkeypatch):
    complete(client, 's-1', stars=3)
    mock_ai(monkeypatch, grade=1)
    response = client.post('/api/kitchen-quest/assessments', json={'stage_id': 's-4', 'candidate': candidate()})
    assert response.status_code == 200
    assert response.json()['eligible'] is False
    assert 'id' not in response.json()


def test_legacy_history_preserved_and_retraction_no_extra_penalty(client):
    from backend import main, cooking_store
    session = create(client, manual_name='番茄炒蛋').json()
    with main.engine.begin() as db:
        session.pop('rank_rules_version')
        session.pop('rank_eligible')
        session['state'] = 'completed'
        session['completed_at'] = cooking_store.now()
        session['dishes'][0]['outcome'] = 'success'
        cooking_store.save(db, 1, session)
    assert client.get('/api/kitchen-quest').json()['totals']['stars'] == 2
    withdrawn = client.post(f"/api/cooking-sessions/{session['id']}/withdraw", json={'version': 1}).json()
    assert 'abandon_penalty' not in withdrawn
    assert client.get('/api/kitchen-quest').json()['rank']['points'] == 0


def test_zero_floor_does_not_create_future_debt(client):
    session = create(client, quest_stage='s-1').json()
    client.post(f"/api/cooking-sessions/{session['id']}/withdraw", json={'version': 1})
    complete(client, 's-1', stars=2)
    assert client.get('/api/kitchen-quest').json()['rank']['points'] == 1


def test_invalid_candidate_is_422(client, monkeypatch):
    mock_ai(monkeypatch)
    for invalid in ({'name': 'bad', 'ingredients': [1], 'steps': ['test']},
                    {'name': 'bad', 'ingredients': [{'name': 'egg'}], 'steps': [None]}):
        assert client.post('/api/kitchen-quest/assessments', json={'stage_id': 's-1', 'candidate': invalid}).status_code == 422


def test_retry_from_records_preserves_validated_quest_choice(client):
    original = create(client, quest_stage='s-1', quest_choice='s-1-a').json()
    retry = create(client, manual_name='继续练习', dish_key=original['dishes'][0]['dish_key']).json()
    assert retry['rank_eligible'] is True
    assert retry['dishes'][0]['quest_stage'] == 's-1'
    assert retry['dishes'][0]['quest_choice'] == 's-1-a'
    assert retry['dishes'][0]['dish_key'] == original['dishes'][0]['dish_key']
    primary = create(client, quest_stage='s-1').json()
    assert primary['dishes'][0]['dish_key'] == 'quest:s-1'
