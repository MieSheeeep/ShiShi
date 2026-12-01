from datetime import date

import pytest
from sqlalchemy import create_engine, text

from backend import auth, recipe_store, cooking_store, demo_account


@pytest.fixture
def engine(tmp_path):
    engine = create_engine('sqlite:///' + str(tmp_path / 'demo.db'))
    recipe_store.initialize(engine)
    cooking_store.initialize(engine)
    yield engine
    engine.dispose()


def test_demo_covers_modules_and_is_repeat_safe(engine, tmp_path):
    result = demo_account.create_demo_account(engine, 'showcase', 'test-password', media_dir=tmp_path/'media', today=date(2026,12,1))
    assert result['created'] is True
    uid = result['user_id']
    assert auth.authenticate(engine, 'showcase', 'test-password')['id'] == uid
    assert len(recipe_store.list_recipes(engine, uid)) >= 12
    assert len(recipe_store.read_settings(engine, uid)['ingredients']) >= 8
    assert any(i['checked'] for i in recipe_store.read_list(engine, uid))
    assert not any(i['name'] in ('水','温水') for i in recipe_store.read_list(engine, uid))
    assert recipe_store.read_plan(engine, uid, '2026-11-30')
    with engine.connect() as db:
        records = cooking_store.all_sessions(db, uid)
        assert len([s for s in records if s['state']=='completed']) >= 20
        assert any(s['state']=='in_progress' and s['dishes'][0]['completed_steps'] for s in records)
        assert any(s.get('abandon_penalty') == 1 for s in records)
        photos = [p for s in records for d in s['dishes'] for p in d['photos']]
        assert len(photos) >= 8
        for photo in photos:
            assert (tmp_path/'media'/photo.rsplit('/',1)[-1]).is_file()
        assert not db.execute(text('SELECT 1 FROM settings WHERE key=:key'),{'key':f'{uid}:ai'}).first()
        from backend import quests
        quest = quests.payload(db,uid)
        assert 3 < quest['totals']['cleared'] < 9
    again = demo_account.create_demo_account(engine, 'showcase', 'another-password', media_dir=tmp_path/'media', today=date(2026,12,2))
    assert again['created'] is False
    with engine.connect() as db:
        assert len(cooking_store.all_sessions(db,uid)) == len(records)
    assert auth.authenticate(engine,'showcase','test-password')
    assert not auth.authenticate(engine,'showcase','another-password')


def test_demo_never_claims_legacy_or_overwrites_other_accounts(engine,tmp_path):
    existing = auth.create_user(engine,'existing','test-password')
    own = recipe_store.write_recipe(engine, __import__('backend.recipe_schema',fromlist=['Recipe']).Recipe(name='自有记录',ingredients=[{'name':'蛋','amount':'1个'}],steps=['煮熟']), existing['id'])
    with engine.begin() as db:
        db.execute(text('INSERT INTO recipes(user_id,source,body) VALUES(NULL,NULL,:body)'),{'body':'{"schema_version":2,"name":"旧资料"}'})
    with pytest.raises(LookupError):
        demo_account.create_demo_account(engine,'existing','new-password',media_dir=tmp_path/'media',today=date(2026,12,1))
    demo_account.create_demo_account(engine,'showcase','test-password',media_dir=tmp_path/'media',today=date(2026,12,1))
    assert recipe_store.list_recipes(engine,existing['id'])[0]['name'] == own['name']
    with engine.connect() as db:
        assert db.execute(text('SELECT COUNT(*) FROM recipes WHERE user_id IS NULL')).scalar_one()==1


def test_seed_error_rolls_back_new_user(engine,tmp_path,monkeypatch):
    def fail(*args,**kwargs):
        raise RuntimeError('fixture failure')
    monkeypatch.setattr(demo_account,'populate',fail)
    with pytest.raises(RuntimeError):
        demo_account.create_demo_account(engine,'showcase','test-password',media_dir=tmp_path/'media',today=date(2026,12,1))
    with engine.connect() as db:
        assert db.execute(text("SELECT COUNT(*) FROM users WHERE username='showcase'")).scalar_one()==0


def test_cli_creates_fresh_database_and_never_prints_supplied_password(tmp_path,monkeypatch,capsys):
    monkeypatch.setenv('SHISHI_DEMO_PASSWORD','cli-only-password')
    database = tmp_path/'nested'/'demo.db'
    args=['--database-url','sqlite:///'+str(database),'--media-dir',str(tmp_path/'media')]
    demo_account.main(args)
    output=capsys.readouterr().out
    assert 'cli-only-password' not in output
    assert '"created": true' in output
    demo_account.main(args)
    assert '"created": false' in capsys.readouterr().out


def test_docker_asset_fallback(tmp_path,monkeypatch):
    target=tmp_path/'_runtime'/'frontend-dist'/'editorial'/'steamed-egg.webp'
    target.parent.mkdir(parents=True)
    target.write_bytes(b'fixture')
    monkeypatch.setattr(demo_account,'ROOT',tmp_path)
    assert demo_account.asset_path('/editorial/steamed-egg.webp') == target
