"""Explicit, repeat-safe showcase account creation; never runs at app startup."""
import argparse
from datetime import date, datetime, time, timedelta, timezone
import json
import os
from pathlib import Path
import secrets
from uuid import uuid4

from sqlalchemy import create_engine, inspect, text

from backend import auth, cooking, cooking_store, fridge, meal_plan, media, quests, recipe_store
from backend.demo_content import EXTRA_RECIPES, HISTORY, HOME_NOTES, WITHDRAWN_HISTORY
from backend.recipe_schema import Recipe, snapshot as original_snapshot

ROOT = Path(__file__).resolve().parents[1]
SHANGHAI = timezone(timedelta(hours=8))
VERSION = 1


def asset_path(url):
    if url.startswith('/api/demo/'):
        path = ROOT / 'backend' / 'demo_images' / url.rsplit('/', 1)[-1]
        if path.is_file():
            return path
    elif url.startswith('/editorial/'):
        for base in (ROOT/'frontend'/'public', ROOT/'_runtime'/'frontend-dist'):
            path = base / url.lstrip('/')
            if path.is_file():
                return path
    raise FileNotFoundError('演示图片不存在：' + url)


def moment(today, offset, hour):
    return datetime.combine(today-timedelta(days=offset), time(hour, 15), SHANGHAI).isoformat()


def populate(db, user_id, *, today, media_dir):
    """Populate only the new account inside auth.create_user's transaction."""
    db.execute(text('UPDATE users SET created_at=:stamp WHERE id=:uid'), {'uid':user_id,'stamp':moment(today,45,19)})
    recipes = {}
    for chapter in quests.CATALOG:
        for stage in chapter['stages']:
            raw = quests.quest_snapshot(stage['id'])
            raw['notes'] = HOME_NOTES[stage['id']]
            raw['source']['author'] = '演示厨房'
            raw['source']['original_text'] = '演示用整理笔记：' + raw['notes']
            raw['tags'] = [{'group':'我的分类','name':'常做家常菜'},
                           {'group':'口味','name':'清淡' if stage['id'] in ('s-3','s-5','s-7') else '咸鲜'},
                           {'group':'场景','name':'周末慢炖' if stage['id'] in ('s-8','s-9') else '下班快手'}]
            recipes[stage['name']] = raw
    for raw in EXTRA_RECIPES:
        recipes[raw['name']] = raw
    stored = {}
    for index, (name, raw) in enumerate(recipes.items()):
        body = Recipe.model_validate(raw).model_dump()
        body['created_at'] = moment(today, 40-index, 20)
        body['updated_at'] = moment(today, max(1,12-index), 20)
        body['original_snapshot'] = original_snapshot(body, 'demo_text_import' if index % 3 == 0 else 'demo_manual')
        body['tag_ids'] = recipe_store.tag_ids(db, body.pop('tags'), user_id)
        result = db.execute(text('INSERT INTO recipes(user_id,source,body) VALUES(:uid,NULL,:body)'),
                            {'uid':user_id,'body':json.dumps(body,ensure_ascii=False)})
        stored[name] = dict(body,id=result.lastrowid)

    inventory = fridge.new_state()
    categories = {c['name']:c['id'] for c in inventory['categories']}
    rows = (
        ('番茄','3','个','蔬菜','冷藏','active','周末买的，先用软一点的'),
        ('鸡蛋','7','个','蛋奶','冷藏','active','早餐留两枚蒸蛋'),
        ('小葱','2','根','蔬菜','冷藏','active','擦干后包厨房纸'),
        ('西兰花','1','颗','蔬菜','冷藏','active','明天焯一下配午饭'),
        ('土豆','2','个','蔬菜','常温','active','放阴凉处'),
        ('嫩豆腐','1','盒','其他','冷藏','active','今晚和香菇一起炖'),
        ('香菇','150','克','蔬菜','冷藏','active','准备晚饭用'),
        ('南瓜','300','克','蔬菜','冷藏','active','切面包好，周末煮粥'),
        ('面条','400','克','主食','常温','active','工作日备用'),
        ('鸡胸肉','2','块','肉禽','冷冻','active','分袋冷冻，每次取一块'),
        ('白菜','半','颗','蔬菜','冷藏','used','昨晚炖豆腐用完了'),
        ('生抽','半','瓶','调料','常温','active','小勺量着放'),
        ('盐','1','罐','调料','常温','active',''),
        ('食用油','半','瓶','调料','常温','active',''),
        ('香醋','1','瓶','调料','常温','active',''),
        ('黑胡椒','1','罐','调料','常温','active','煎土豆和鸡胸都用得上'),
    )
    for name,amount,unit,category,location,status,note in rows:
        inventory['items'].append(dict(id=uuid4().hex,name=name,amount=amount,unit=unit,
            kind='调料' if category=='调料' else '食材',category_id=categories[category],
            location=location,status=status,notes=note))
    fridge.write_document(db,f'{user_id}:fridge',inventory)
    fridge.write_document(db,f'{user_id}:nickname',{'nickname':'小禾的厨房'})

    menu_names = ['白菜香菇炖豆腐','葱花蒸蛋','番茄鸡蛋汤面']
    selected = [stored[name] for name in menu_names]
    shopping = meal_plan.build_shopping_items(selected,fridge.pantry_view(inventory))
    shopping = [item for item in shopping if item['name'] not in ('水','温水','清水','热水')]
    pending = [i for i in shopping if not i.get('pantry')]
    for index,item in enumerate(pending):
        item['checked'] = index == 0
    db.execute(text('INSERT INTO shopping(user_id,body) VALUES(:uid,:body)'),
               {'uid':user_id,'body':json.dumps(shopping,ensure_ascii=False)})
    for offset in (-7,0,7):
        week = meal_plan.week_key_for(today+timedelta(days=offset))
        plan = meal_plan.empty_plan(week)
        by_slot = {'breakfast':['葱花蒸蛋','南瓜小米粥','葱花鸡蛋饼'],
                   'lunch':['番茄炒蛋','葱油拌面','蒜蓉西兰花'],
                   'dinner':['白菜香菇炖豆腐','香煎土豆','番茄鸡蛋汤面']}
        for index, day in enumerate(plan['days']):
            for slot,names in by_slot.items():
                # Some space for a flexible weekend, like a real plan.
                if not (offset==7 and index>=4) and not (index==5 and slot=='lunch'):
                    day['meals'][slot] = stored[names[index%len(names)]]['id']
        db.execute(text('INSERT INTO meal_plan(user_id,week,body,updated_at) VALUES(:uid,:week,:body,:updated)'),
                   {'uid':user_id,'week':week,'body':json.dumps(plan,ensure_ascii=False),'updated':moment(today,1,20)})

    photo_cache = {}
    def photo_for(recipe):
        cover = recipe.get('cover','')
        if not cover:
            return []
        if cover not in photo_cache:
            photo_cache[cover] = media.save_upload(asset_path(cover).read_bytes(),media_dir)
            db.execute(text('INSERT OR IGNORE INTO cooking_uploads(user_id,url) VALUES(:uid,:url)'),
                       {'uid':user_id,'url':photo_cache[cover]})
        return [photo_cache[cover]]

    events = [(event,'completed') for event in HISTORY] + [(event,'withdrawn') for event in WITHDRAWN_HISTORY]
    events.sort(key=lambda row:(-row[0]['day_offset'],row[0]['hour']))
    number = 0
    def insert_session(session):
        nonlocal number
        number += 1
        session.update(number=number,client_id=str(uuid4()),version=1,title='',rank_rules_version=2)
        result = db.execute(text('INSERT INTO cooking_sessions(user_id,number,client_id,version,state,cooked_on,started_at,completed_at,updated_at,body) '
            'VALUES(:uid,:number,:client_id,:version,:state,:cooked_on,:started_at,:completed_at,:updated_at,:body)'),
            {**session,'uid':user_id,'body':'{}'})
        session['id'] = result.lastrowid
        cooking_store.save(db,user_id,session)
    for event,state in events:
        dishes=[]
        details = event.get('dishes') or ({'stage_id':event['stage_id'],'outcome':'pending','note':event['note'],'photo':False},)
        for detail in details:
            stage_id=detail.get('stage_id')
            if stage_id:
                recipe = quests.quest_snapshot(stage_id)
                key = f'quest:{stage_id}'
                dish = cooking.new_dish(None,recipe,key,stage_id)
                dish['quest_choice'] = stage_id+'-default'
            else:
                recipe = stored[detail['recipe_name']]
                dish = cooking.new_dish(recipe['id'],dict(recipe),cooking_store.recipe_instance(db,user_id,recipe['id']))
            dish.update(outcome=detail['outcome'],note=detail['note'],photos=photo_for(recipe) if detail['photo'] else [],
                        completed_steps=[step['id'] for step in recipe['steps']] if state=='completed' else [])
            dishes.append(dish)
        finished = moment(today,event['day_offset'],event['hour'])
        started = (datetime.fromisoformat(finished)-timedelta(minutes=30)).isoformat()
        session = dict(state=state,cooked_on=(today-timedelta(days=event['day_offset'])).isoformat(),
            meal_slot=event['meal_slot'],note=event.get('note',''),started_at=started,
            completed_at=finished if state=='completed' else None,updated_at=finished,dishes=dishes,
            rank_eligible=any(d.get('quest_stage') for d in dishes))
        if state=='withdrawn':
            session['abandon_penalty']=1
        insert_session(session)
    clock = datetime.now(SHANGHAI)
    finished = datetime.combine(today,clock.timetz())-timedelta(minutes=35)
    today_recipe = stored['葱花蒸蛋']
    today_dish = cooking.new_dish(today_recipe['id'],dict(today_recipe),cooking_store.recipe_instance(db,user_id,today_recipe['id']))
    today_dish.update(outcome='success',note='蛋液过筛以后细腻多了，两个人吃刚好。',photos=photo_for(today_recipe),
                      completed_steps=[step['id'] for step in today_recipe['steps']])
    insert_session(dict(state='completed',cooked_on=today.isoformat(),meal_slot='breakfast' if clock.hour<11 else 'lunch' if clock.hour<17 else 'dinner',
        note='简单吃一顿，给今晚的菜留点准备时间。',started_at=(finished-timedelta(minutes=20)).isoformat(),
        completed_at=finished.isoformat(),updated_at=finished.isoformat(),dishes=[today_dish],rank_eligible=False))
    draft_recipe = stored['白菜香菇炖豆腐']
    draft_dish = cooking.new_dish(draft_recipe['id'],dict(draft_recipe),cooking_store.recipe_instance(db,user_id,draft_recipe['id']))
    draft_dish['completed_steps']=[draft_recipe['steps'][0]['id']]
    draft_dish['note']='配菜已经切好，晚饭回来接着炖。'
    now = datetime.now(SHANGHAI)
    stamp = datetime.combine(today,now.timetz()).isoformat()
    insert_session(dict(state='in_progress',cooked_on=today.isoformat(),meal_slot='dinner',note='',
        started_at=(datetime.fromisoformat(stamp)-timedelta(minutes=15)).isoformat(),completed_at=None,
        updated_at=stamp,dishes=[draft_dish],rank_eligible=False))
    marker={'version':VERSION,'created_at':stamp,'menu_recipe_ids':[r['id'] for r in selected]}
    fridge.write_document(db,f'{user_id}:demo_fixture',marker)
    return {'recipes':len(stored),'completed_meals':len(HISTORY)+1,'photos':len(photo_cache)}


def create_demo_account(engine, username, password, *, media_dir=None, today=None):
    today=today or datetime.now(SHANGHAI).date()
    media_dir=Path(media_dir) if media_dir is not None else media.MEDIA_DIR
    with engine.connect() as db:
        existing=db.execute(text('SELECT id FROM users WHERE username=:name'),{'name':auth.clean_username(username)}).first()
        if existing:
            marker=fridge.read_document(db,f'{existing.id}:demo_fixture')
            if not isinstance(marker,dict) or marker.get('version') != VERSION:
                raise LookupError('该用户名属于已有账号，未修改任何数据；请换一个演示用户名')
            return {'created':False,'user_id':existing.id,'username':username}
    counts={}
    def bootstrap(_engine,user_id,*,connection):
        counts.update(populate(connection,user_id,today=today,media_dir=media_dir))
    user=auth.create_user(engine,username,password,bootstrap=bootstrap)
    return {'created':True,'user_id':user['id'],'username':user['username'],**counts}


def main(argv=None):
    parser=argparse.ArgumentParser(description='显式创建包含虚构使用记录的演示账号；已有账号不会被覆盖')
    parser.add_argument('--username',default='shishi-demo')
    parser.add_argument('--password-env',default='SHISHI_DEMO_PASSWORD',help='从此环境变量读取密码；缺省时自动生成，仅创建成功后显示')
    parser.add_argument('--database-url',default=os.getenv('SHISHI_DATABASE_URL',f'sqlite:///{ROOT / "data" / "shishi.db"}'))
    parser.add_argument('--media-dir',type=Path,default=media.MEDIA_DIR)
    args=parser.parse_args(argv)
    engine=create_engine(args.database_url,connect_args={'check_same_thread':False})
    try:
        if engine.url.database and engine.url.database != ':memory:':
            Path(engine.url.database).parent.mkdir(parents=True,exist_ok=True)
        if not inspect(engine).has_table('users'):
            recipe_store.initialize(engine)
        cooking_store.initialize(engine)
        supplied=os.getenv(args.password_env)
        password=supplied or secrets.token_urlsafe(12)
        result=create_demo_account(engine,args.username,password,media_dir=args.media_dir)
        print(json.dumps(result,ensure_ascii=False))
        if result['created'] and not supplied:
            print('演示账号密码：'+password)
        elif not result['created']:
            print('演示账号已存在，记录和密码均保持原样。')
    finally:
        engine.dispose()


if __name__=='__main__':
    main()
