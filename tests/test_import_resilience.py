import importlib

from fastapi.testclient import TestClient


def signed_client(tmp_path, monkeypatch):
    monkeypatch.setenv('SHISHI_DATABASE_URL', 'sqlite:///' + str(tmp_path / 'imports.db'))
    import backend.main as module
    module = importlib.reload(module)
    client = TestClient(module.app)
    token = client.post('/api/auth/register', json={'username': 'importer', 'password': 'shishi123'}).json()['token']
    client.headers.update({'Authorization': 'Bearer ' + token})
    return module, client


def test_progress_import_reports_stages_and_draft(tmp_path, monkeypatch):
    module, client = signed_client(tmp_path, monkeypatch)

    def fetch(url, xhs_cookie='', on_stage=None):
        on_stage('extracting')
        return {
            'name': '阶段测试菜', 'author': '测试作者', 'source': url,
            'source_text': '阶段测试菜\n鸡蛋 2 个\n炒熟', 'minutes': '', 'servings': '',
            'tags': [], 'notes': '',
            'ingredients': [{'name': '鸡蛋', 'amount': '2 个', 'kind': '食材'}],
            'steps': ['炒熟'], 'source_images': [], 'step_images': [],
        }

    monkeypatch.setattr(module, 'fetch_recipe', fetch)
    monkeypatch.setattr(module, 'download_recipe_images', lambda draft: draft)
    response = client.post('/api/imports/progress', json={
        'url': 'https://www.douguo.com/cookbook/123456.html',
    })
    assert response.status_code == 200
    assert '"stage": "reading"' in response.text
    assert '"stage": "extracting"' in response.text
    assert '"stage": "images"' in response.text
    assert '"name": "阶段测试菜"' in response.text


def test_progress_import_surfaces_failure_event(tmp_path, monkeypatch):
    module, client = signed_client(tmp_path, monkeypatch)

    def fetch(url, xhs_cookie='', on_stage=None):
        raise ValueError('豆果限制了本次访问，请稍后再试')

    monkeypatch.setattr(module, 'fetch_recipe', fetch)
    response = client.post('/api/imports/progress', json={
        'url': 'https://www.douguo.com/cookbook/123456.html',
    })
    assert response.status_code == 200
    assert 'event: error' in response.text
    assert '豆果限制了本次访问' in response.text


def test_pasted_text_extract_returns_editable_draft(tmp_path, monkeypatch):
    module, client = signed_client(tmp_path, monkeypatch)

    def extract(text, settings):
        return {'multi': True, 'recipes': [{
            'name': '番茄炒蛋', 'minutes': '', 'servings': '',
            'ingredients': [{'name': '番茄', 'amount': '2 个', 'kind': '食材'}],
            'steps': ['炒熟'], 'notes': '', 'warnings': [],
        }, {
            'name': '凉拌番茄', 'minutes': '', 'servings': '',
            'ingredients': [{'name': '番茄', 'amount': '2 个', 'kind': '食材'}],
            'steps': ['切块'], 'notes': '', 'warnings': [],
        }]}

    monkeypatch.setattr(module.recipe_extract, 'extract', extract)
    response = client.post('/api/imports/extract', json={
        'text': '番茄炒蛋\n番茄 2 个\n炒熟',
        'source_url': 'https://www.douguo.com/cookbook/123456.html',
    })
    assert response.status_code == 200
    body = response.json()
    assert body['multi'] is True
    assert body['recipes'][0]['name'] == '番茄炒蛋'
    assert body['recipes'][0]['source']['original_text'].startswith('番茄炒蛋')
    assert body['recipes'][0]['source']['url'] == 'https://www.douguo.com/cookbook/123456.html'
    assert body['recipes'][1]['source']['url'] == ''

    response = client.post('/api/imports/extract', json={
        'text': '小红书正文',
        'source_url': 'https://xhslink.com/a/demo',
    })
    assert response.status_code == 200
    assert response.json()['recipes'][0]['source']['platform'] == 'xiaohongshu'


def test_complete_import_generates_only_requested_fallback_fields(tmp_path, monkeypatch):
    module, client = signed_client(tmp_path, monkeypatch)

    def generate(prompt, settings=None, tags=None):
        assert '制作步骤' in prompt
        return {
            'name': '番茄炒蛋', 'minutes': '15 分钟', 'servings': '2 人份',
            'ingredients': [{'name': '番茄', 'amount': '2 个'}],
            'steps': ['炒熟'], 'notes': '先炒蛋再合炒',
        }

    monkeypatch.setattr(module.ai_recipe, 'generate', generate)
    response = client.post('/api/imports/complete', json={
        'name': '番茄炒蛋',
        'ingredients': [{'name': '番茄', 'amount': '2 个'}],
        'steps': [],
        'original_text': '番茄炒蛋，番茄 2 个。',
    })
    assert response.status_code == 200
    assert response.json()['generated_fields'] == ['制作步骤']
    assert response.json()['steps'] == ['炒熟']
