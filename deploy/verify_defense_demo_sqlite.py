"""Exercise the defense demo against a disposable SQLite database."""
import argparse
import ast
import json
from contextlib import contextmanager
from datetime import date
from pathlib import Path
import secrets
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

# Direct script execution should import this worktree and leave no bytecode behind.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError

from backend import auth, cooking, cooking_store, demo_account, quest_assessments, recipe_store
from backend.recipe_schema import Recipe


USERNAME = 'shishi-defense-demo'
REFERENCE = Path('E:/co/ShiShi-cooking-stats')
FIXTURE_DATE = date(2026, 6, 15)
TEST_DATE = '2026-07-12'


def reference_tables():
    migration = REFERENCE / 'deploy/migrate_sqlite_to_opengauss.py'
    tree = ast.parse(migration.read_text(encoding='utf-8-sig'), filename=str(migration))
    return set(next(ast.literal_eval(node.value) for node in tree.body
                    if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'TABLES'
                            for target in node.targets)))


def counts(engine, user_id):
    names = ('sessions', 'recipes', 'tag_groups', 'tags', 'settings', 'shopping', 'meal_plan',
             'cooking_sessions', 'cooking_dishes', 'cooking_uploads',
             'cooking_recipe_instances', 'quest_assessments')
    filters = {
        'tags': 'group_id IN (SELECT id FROM tag_groups WHERE user_id=:uid)',
        'settings': 'key LIKE :prefix',
    }
    with engine.connect() as db:
        return {'users': db.execute(text('SELECT COUNT(*) FROM users WHERE id=:uid'),
                                    {'uid': user_id}).scalar_one(), **{
            name: db.execute(text(f"SELECT COUNT(*) FROM {name} WHERE {filters.get(name, 'user_id=:uid')}"),
                             {'uid': user_id, 'prefix': f'{user_id}:%'}).scalar_one()
            for name in names
        }}


def check_unique_source(engine, user_id, other_id):
    params = {'user': user_id, 'source': 'https://example.invalid/defense', 'body': '{}'}
    insert = text('INSERT INTO recipes(user_id,source,body) VALUES(:user,:source,:body)')
    with engine.begin() as db:
        db.execute(insert, params)
    try:
        with engine.begin() as db:
            db.execute(insert, params)
    except IntegrityError as error:
        assert 'UNIQUE constraint failed: recipes.user_id, recipes.source' in str(error.orig)
    else:
        raise AssertionError('同一账号重复来源应触发 IntegrityError')
    with engine.begin() as db:
        db.execute(insert, {**params, 'user': other_id})
        rows = db.execute(text('SELECT user_id FROM recipes WHERE source=:source'), params)
        assert set(rows.scalars()) == {user_id, other_id}
        # The uniqueness probe bypassed Recipe validation. Remove its dummy documents.
        db.execute(text('DELETE FROM recipes WHERE source=:source'), params)


def response_json(response):
    assert response.is_success, (response.status_code, response.text)
    return response.json()


def complete_meal(client, recipe_id, day):
    session = response_json(client.post('/api/cooking-sessions', json={
        'client_id': str(uuid4()), 'recipe_ids': [recipe_id], 'cooked_on': day,
    }))
    url = f"/api/cooking-sessions/{session['id']}"
    session = response_json(client.patch(url, json={
        'version': session['version'],
        'dishes': [{'id': session['dishes'][0]['id'], 'outcome': 'success'}],
    }))
    completed = response_json(client.post(url + '/complete', json={'version': session['version']}))
    assert completed['state'] == 'completed'
    return completed


def monthly(engine, user_id):
    # Same aggregate as the experiment's cooking_store.monthly_counts.
    with engine.connect() as db:
        row = db.execute(text(
            "SELECT COUNT(*) AS meals, COUNT(DISTINCT cooked_on) AS cooked_days "
            "FROM cooking_sessions WHERE user_id=:uid AND state='completed' "
            "AND cooked_on BETWEEN :first_day AND :last_day"
        ), {'uid': user_id, 'first_day': '2026-07-01', 'last_day': '2026-07-31'}).mappings().one()
        return dict(row)


def verify(engine, media_dir):
    recipe_store.initialize(engine)
    app = FastAPI()
    owner = {}

    def current_user():
        return owner

    cooking.install(app, engine, current_user)
    inspector = inspect(engine)
    actual = set(inspector.get_table_names())
    expected = reference_tables()
    assert len(expected) == 13 and actual == expected, (sorted(actual), sorted(expected))
    columns = sum(len(inspector.get_columns(table)) for table in actual)
    assert columns == 54, columns
    print(f'[通过] SQLite {len(actual)} 张业务表与实验三迁移清单一致，合计 {columns} 列')

    password = secrets.token_urlsafe(18)
    first = demo_account.create_demo_account(engine, USERNAME, password,
                                             media_dir=media_dir, today=FIXTURE_DATE)
    assert first['created']
    user_id = owner['id'] = first['user_id']
    initial = counts(engine, user_id)
    second = demo_account.create_demo_account(engine, USERNAME, password,
                                              media_dir=media_dir, today=FIXTURE_DATE)
    assert not second['created'] and second['user_id'] == user_id
    assert counts(engine, user_id) == initial and initial['recipes'] == first['recipes']
    print(f'[通过] {USERNAME} 首次创建成功，重复调用复用账号 id={user_id}，各表行数不变')
    print('       账号行数：' + ', '.join(f'{name}={count}' for name, count in initial.items()))

    other = auth.create_user(engine, 'shishi-defense-peer', secrets.token_urlsafe(18))
    check_unique_source(engine, user_id, other['id'])
    print('[通过] 同账号重复非空来源触发 IntegrityError，另一账号可保存同一来源')

    recipe = recipe_store.list_recipes(engine, user_id)[0]
    recipe_id = recipe['id']
    with TestClient(app) as client:
        first_meal = complete_meal(client, recipe_id, TEST_DATE)
        snapshot = first_meal['dishes'][0]['snapshot']
        old_amount = snapshot['ingredients'][0]['amount']
        assert old_amount != '99 克'
        recipe['ingredients'][0]['amount'] = '99 克'
        recipe_store.write_recipe(engine, Recipe.model_validate(recipe), user_id, recipe_id)
        with engine.connect() as db:
            current = json.loads(db.execute(text(
                'SELECT body FROM recipes WHERE id=:id AND user_id=:uid'
            ), {'id': recipe_id, 'uid': user_id}).scalar_one())
            saved = cooking_store.get(db, user_id, first_meal['id'])['dishes'][0]['snapshot']
        assert current['ingredients'][0]['amount'] == '99 克' and saved == snapshot
        assert current['original_snapshot'] == snapshot['original_snapshot']
        print(f'[通过] 食谱用量 {old_amount!r} → {current["ingredients"][0]["amount"]!r}，导入原版和历史下厨快照保留')

        second_meal = complete_meal(client, recipe_id, TEST_DATE)
        before = monthly(engine, user_id)
        assert before == {'meals': 2, 'cooked_days': 1}, before
        withdrawn = response_json(client.post(f"/api/cooking-sessions/{second_meal['id']}/withdraw",
                                              json={'version': second_meal['version']}))
        assert withdrawn['state'] == 'withdrawn'
        with engine.connect() as db:
            state = db.execute(text('SELECT state FROM cooking_sessions WHERE id=:id'),
                               {'id': second_meal['id']}).scalar_one()
            assert state == 'withdrawn'
        after = monthly(engine, user_id)
        assert after == {'meals': 1, 'cooked_days': 1}, after
        print(f'[通过] {TEST_DATE} 同日两餐 {before}，撤回一餐后 {after}')

        temporary = recipe_store.write_recipe(engine, Recipe.model_validate({
            'name': '答辩触发器样例', 'ingredients': [{'name': '鸡蛋', 'amount': '1 个'}],
            'steps': [{'text': '蒸熟'}],
        }), user_id)
        rid = temporary['id']
        completed = complete_meal(client, rid, TEST_DATE)
        quest_assessments.save_assessment(
            engine, user_id, 's-1', completed['dishes'][0]['snapshot'],
            {'difficulty': 1, 'reason': '本地固定评估样例'}, rid,
        )
        params = {'uid': user_id, 'rid': rid}
        related = (
            text('SELECT COUNT(*) FROM cooking_recipe_instances WHERE user_id=:uid AND recipe_id=:rid'),
            text('SELECT COUNT(*) FROM quest_assessments WHERE user_id=:uid AND recipe_id=:rid'),
        )
        with engine.connect() as db:
            assert [db.execute(query, params).scalar_one() for query in related] == [1, 1]
        recipe_store.delete_recipe(engine, rid, user_id)
        with engine.connect() as db:
            assert [db.execute(query, params).scalar_one() for query in related] == [0, 0]
            history = cooking_store.get(db, user_id, completed['id'])
        assert history == completed
        print('[通过] 删除食谱后两个关联表各由 1 行归零，已完成餐次及其快照完整可读')


@contextmanager
def demo_directory(keep_dir):
    if keep_dir is None:
        with TemporaryDirectory(prefix='shishi-defense-') as directory:
            yield Path(directory)
    else:
        directory = keep_dir.resolve()
        directory.mkdir(parents=True, exist_ok=True)
        if any(directory.iterdir()):
            raise ValueError('--keep-dir 必须为空，以免混入已有数据')
        yield directory


def main():
    if not __debug__:
        raise RuntimeError('请关闭 Python 优化模式，以启用验证断言')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep-dir', type=Path, help='保留演示库和媒体到指定空目录')
    args = parser.parse_args()
    with demo_directory(args.keep_dir) as directory:
        engine = create_engine(URL.create('sqlite', database=str(directory / 'defense.sqlite3')))
        media_dir = directory / 'media'
        media_dir.mkdir()
        try:
            verify(engine, media_dir)
        finally:
            engine.dispose()
    if args.keep_dir:
        print(f'保留演示库和媒体：{directory}')
    else:
        print('临时 SQLite 库与媒体目录已清理')
    print('SQLite 答辩演示验证全部通过')


if __name__ == '__main__':
    main()
