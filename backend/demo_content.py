"""Fictional demo fixtures for 小禾's two-person home kitchen.

These are authored examples, not real account activity, web imports or AI
responses. ``day_offset`` counts complete local calendar days before seeding;
HISTORY is oldest first. Dish references use exactly one of ``stage_id`` and
``recipe_name``. ``photo`` asks the seeder to attach a matching built-in
illustration; it never means that a real user photographed the meal.
"""

HOME_NOTES = {
    's-1': '两人吃放三个鸡蛋，蛋先盛出，番茄多炒半分钟出汁。',
    's-2': '周末一次摊四张，面糊再加一勺水，第二张开始小火。',
    's-3': '黄瓜先腌三分钟倒水，豆腐放凉再拌，醋只放半勺。',
    's-4': '土豆切薄厚一致，先煮透再沥干，留半盘装明天饭盒。',
    's-5': '蒜分两次放，焯水一分钟就捞，晚饭两人分一颗。',
    's-6': '上次鸡胸切得太厚，下回片薄一些，用温度计确认熟透。',
    's-7': '周末早上煮两碗，不加糖，南瓜切小块更省时间。',
    's-8': '下个周末想试，先买八个翅中，两人吃不要收汁太甜。',
    's-9': '先收藏着，等有整段空闲再炖，洋葱可以先切好。',
}

HISTORY = (
    {'day_offset': 35, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'stage_id': 's-1', 'outcome': 'practice', 'note': '下班回来太着急，鸡蛋炒老了，下次先盛出来。', 'photo': False},
    )},
    {'day_offset': 33, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'stage_id': 's-1', 'outcome': 'success', 'note': '这次蛋刚凝固就盛出，两个人把汤汁拌饭吃光了。', 'photo': True},
    )},
    {'day_offset': 32, 'hour': 8, 'meal_slot': 'breakfast', 'dishes': (
        {'stage_id': 's-2', 'outcome': 'practice', 'note': '第一张翻早了有点散，面糊还要再调稀一点。', 'photo': False},
    )},
    {'day_offset': 30, 'hour': 12, 'meal_slot': 'lunch', 'dishes': (
        {'recipe_name': '葱油拌面', 'outcome': 'success', 'note': '周末在家吃两碗面，葱段小火炸香后再拌汁。', 'photo': True},
        {'stage_id': 's-3', 'outcome': 'success', 'note': '黄瓜先倒掉腌出的水，豆腐没碎，清爽得刚好。', 'photo': True},
    )},
    {'day_offset': 28, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'stage_id': 's-4', 'outcome': 'practice', 'note': '土豆没沥干就下锅，表面不脆，下次多晾一会儿。', 'photo': False},
    )},
    {'day_offset': 27, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'recipe_name': '白菜香菇炖豆腐', 'outcome': 'success', 'note': '下班晚了煮一锅，白菜帮先下，两个人吃很省事。', 'photo': True},
    )},
    {'day_offset': 26, 'hour': 8, 'meal_slot': 'breakfast', 'dishes': (
        {'stage_id': 's-2', 'outcome': 'success', 'note': '面糊多加一勺水，小火摊四张，边缘终于不硬了。', 'photo': True},
    )},
    {'day_offset': 24, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'stage_id': 's-5', 'outcome': 'practice', 'note': '焯水时去拿碗耽误了，颜色偏黄，下次设一分钟。', 'photo': False},
        {'recipe_name': '番茄炒蛋', 'outcome': 'success', 'note': '熟悉的菜很安心，今天番茄酸，补了一小撮糖。', 'photo': False},
    )},
    {'day_offset': 23, 'hour': 12, 'meal_slot': 'lunch', 'dishes': (
        {'recipe_name': '番茄鸡蛋汤面', 'outcome': 'success', 'note': '午饭用了剩下的番茄，两人份面条分开煮不粘。', 'photo': True},
    )},
    {'day_offset': 22, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'stage_id': 's-4', 'outcome': 'success', 'note': '煮透晾干再煎，外面有脆边，留半盘明天带饭。', 'photo': True},
    )},
    {'day_offset': 20, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'stage_id': 's-5', 'outcome': 'success', 'note': '计时一分钟就捞出来，蒜末留一半出锅前放更香。', 'photo': True},
        {'recipe_name': '葱花蒸蛋', 'outcome': 'success', 'note': '用温水兑蛋液，盖个盘子蒸，表面平了不少。', 'photo': True},
    )},
    {'day_offset': 19, 'hour': 8, 'meal_slot': 'breakfast', 'dishes': (
        {'stage_id': 's-7', 'outcome': 'practice', 'note': '水放少了有点稠，添热水后还能吃，下次提前量好。', 'photo': False},
    )},
    {'day_offset': 17, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'recipe_name': '白菜香菇炖豆腐', 'outcome': 'success', 'note': '周末洗好的白菜用完了，豆腐少翻动就不会散。', 'photo': False},
    )},
    {'day_offset': 16, 'hour': 12, 'meal_slot': 'lunch', 'dishes': (
        {'stage_id': 's-1', 'outcome': 'success', 'note': '第三次做已经顺手，少放一点盐，汤汁留着拌饭。', 'photo': True},
        {'recipe_name': '蒜蓉西兰花', 'outcome': 'success', 'note': '这顿配个绿菜刚好，茎削皮切片一起炒不浪费。', 'photo': False},
        {'recipe_name': '白萝卜排骨汤', 'outcome': 'success', 'note': '周末多炖一锅汤，萝卜最后放，晚饭还能喝一碗。', 'photo': True},
    )},
    {'day_offset': 14, 'hour': 8, 'meal_slot': 'breakfast', 'dishes': (
        {'stage_id': 's-7', 'outcome': 'success', 'note': '按刻度加水，小火时搅了两次锅底，南瓜已经很甜。', 'photo': True},
    )},
    {'day_offset': 12, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'stage_id': 's-6', 'outcome': 'practice', 'note': '鸡肉熟了但有点柴，下次片薄再煎，今天先记住。', 'photo': False},
    )},
    {'day_offset': 10, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'recipe_name': '葱油拌面', 'outcome': 'success', 'note': '加班回来吃个快手面，酱汁先少放，拌完再补。', 'photo': False},
        {'recipe_name': '清爽黄瓜拌豆腐', 'outcome': 'success', 'note': '这回蒜只放一瓣，两个人都觉得清淡些更好。', 'photo': True},
    )},
    {'day_offset': 7, 'hour': 12, 'meal_slot': 'lunch', 'dishes': (
        {'recipe_name': '白萝卜排骨汤', 'outcome': 'success', 'note': '周末备菜顺手炖汤，分两盒放凉冷藏，明天带饭。', 'photo': True},
        {'recipe_name': '香煎土豆', 'outcome': 'success', 'note': '土豆切得薄厚一致后，好掌握多了，撒点黑胡椒。', 'photo': False},
    )},
    {'day_offset': 5, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'recipe_name': '番茄鸡蛋汤面', 'outcome': 'success', 'note': '冰箱还有一颗番茄，加两个蛋煮汤，两碗正好。', 'photo': True},
    )},
    {'day_offset': 4, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'recipe_name': '葱花蒸蛋', 'outcome': 'practice', 'note': '这次火开大了有蜂窝，下次水开后就转小火。', 'photo': False},
        {'recipe_name': '蒜蓉西兰花', 'outcome': 'success', 'note': '配菜还是用焯水再炒的办法，十来分钟就能上桌。', 'photo': False},
    )},
    {'day_offset': 2, 'hour': 8, 'meal_slot': 'breakfast', 'dishes': (
        {'recipe_name': '南瓜小米粥', 'outcome': 'success', 'note': '出门前慢慢喝完一碗，今天没加糖，南瓜味更清楚。', 'photo': True},
    )},
    {'day_offset': 1, 'hour': 19, 'meal_slot': 'dinner', 'dishes': (
        {'stage_id': 's-1', 'outcome': 'success', 'note': '现在能边煮饭边炒蛋了，两人份十五分钟就齐活。', 'photo': True},
        {'recipe_name': '白菜香菇炖豆腐', 'outcome': 'success', 'note': '把周末剩的半颗白菜用掉，热乎乎一锅正适合晚饭。', 'photo': True},
    )},
)

WITHDRAWN_HISTORY = ({
    'day_offset': 8, 'hour': 19, 'meal_slot': 'dinner', 'stage_id': 's-4',
    'note': '临时要出门，土豆还没下锅，这次先撤回，周末再做。',
    'score_penalty': 1,
},)

EXTRA_RECIPES = (
    {
        'name': '葱油拌面', 'emoji': '🍜', 'minutes': '20', 'servings': '2人份',
        'source': {'platform': 'manual', 'author': '演示厨房', 'url': ''},
        'cover': '/editorial/scallion-noodles.webp', 'images': ['/editorial/scallion-noodles.webp'],
        'tags': [{'group': '口味', 'name': '咸鲜'}, {'group': '场景', 'name': '下班快手'}, {'group': '厨具', 'name': '炒锅'}],
        'notes': '虚构演示食谱。两人份先放两勺酱汁，拌匀后再加；葱段炸到浅褐就关火。封面为 AI 示意图。',
        'ingredients': [{'name': '面条', 'amount': '200克'}, {'name': '小葱', 'amount': '4根'}, {'name': '生抽', 'amount': '2勺', 'kind': '调料'}, {'name': '老抽', 'amount': '半勺', 'kind': '调料'}, {'name': '油', 'amount': '2勺', 'kind': '调料'}],
        'steps': ['小葱洗净擦干切段，生抽和老抽拌匀备用。', '锅中倒油，小火煎葱段至浅褐，关火后稍放凉，倒入酱汁。', '另起锅把面条煮熟，捞出沥水，分两碗拌入葱油酱汁。'],
    },
    {
        'name': '葱花蒸蛋', 'emoji': '🥚', 'minutes': '20', 'servings': '2人份',
        'source': {'platform': 'manual', 'author': '演示厨房', 'url': ''},
        'cover': '/editorial/steamed-egg.webp', 'images': ['/editorial/steamed-egg.webp'],
        'tags': [{'group': '口味', 'name': '清淡'}, {'group': '场景', 'name': '家常晚饭'}, {'group': '厨具', 'name': '蒸锅'}],
        'notes': '虚构演示食谱。蛋液过筛后盖盘蒸，碗别选太深；下次再少放一点生抽。封面为 AI 示意图。',
        'ingredients': [{'name': '鸡蛋', 'amount': '3个'}, {'name': '温水', 'amount': '225毫升'}, {'name': '小葱', 'amount': '1根'}, {'name': '盐', 'amount': '1克', 'kind': '调料'}, {'name': '生抽', 'amount': '半勺', 'kind': '调料'}],
        'steps': ['鸡蛋打散，拌入温水和盐，过筛倒入浅碗。', '蒸锅水开后放入蛋碗，盖耐热盘，中小火蒸约十二分钟，确认中心完全凝固。', '关火焖两分钟，取出淋少量生抽，撒葱花。'],
    },
    {
        'name': '白菜香菇炖豆腐', 'emoji': '🥘', 'minutes': '25', 'servings': '2人份',
        'source': {'platform': 'manual', 'author': '演示厨房', 'url': ''},
        'cover': '/editorial/mushroom-tofu.webp', 'images': ['/editorial/mushroom-tofu.webp'],
        'tags': [{'group': '口味', 'name': '清淡'}, {'group': '场景', 'name': '家常晚饭'}, {'group': '四季', 'name': '冬天'}, {'group': '厨具', 'name': '炖锅'}],
        'notes': '虚构演示食谱。白菜帮先下，叶子后下；豆腐用锅铲轻推，别翻碎。封面为 AI 示意图。',
        'ingredients': [{'name': '白菜', 'amount': '300克'}, {'name': '香菇', 'amount': '4朵'}, {'name': '豆腐', 'amount': '300克'}, {'name': '蒜', 'amount': '2瓣'}, {'name': '生抽', 'amount': '1勺', 'kind': '调料'}, {'name': '盐', 'amount': '1克', 'kind': '调料'}, {'name': '油', 'amount': '1勺', 'kind': '调料'}],
        'steps': ['白菜帮叶分开切块，香菇切片，豆腐切厚块。', '热锅放油炒香蒜末和香菇，加入白菜帮炒软。', '加豆腐和三百毫升水，放生抽小火炖十分钟。', '加入白菜叶再煮三分钟，确认豆腐热透，按口味加盐。'],
    },
    {
        'name': '白萝卜排骨汤', 'emoji': '🍲', 'minutes': '70', 'servings': '2人份',
        'source': {'platform': 'manual', 'author': '演示厨房', 'url': ''},
        'cover': '/editorial/radish-rib-soup.webp', 'images': ['/editorial/radish-rib-soup.webp'],
        'tags': [{'group': '口味', 'name': '清淡'}, {'group': '场景', 'name': '周末备菜'}, {'group': '四季', 'name': '冬天'}, {'group': '厨具', 'name': '炖锅'}],
        'notes': '虚构演示食谱。周末多炖一锅，留出的汤分浅盒及时冷藏；萝卜后放保留形状。封面为 AI 示意图。',
        'ingredients': [{'name': '排骨', 'amount': '400克'}, {'name': '白萝卜', 'amount': '400克'}, {'name': '姜', 'amount': '3片'}, {'name': '盐', 'amount': '3克', 'kind': '调料'}, {'name': '水', 'amount': '1200毫升'}],
        'steps': ['排骨冷水下锅煮开，撇去浮沫，捞出用温水冲净。', '排骨和姜片入锅，加水煮开后小火炖四十分钟。', '白萝卜去皮切块，下锅继续炖二十分钟至排骨熟软。', '按口味加盐，盛出两碗；需留存的部分及时分装冷藏。'],
    },
    {
        'name': '番茄鸡蛋汤面', 'emoji': '🍅', 'minutes': '15', 'servings': '2人份',
        'source': {'platform': 'manual', 'author': '演示厨房', 'url': ''},
        'cover': '/editorial/tomato-egg-noodles.webp', 'images': ['/editorial/tomato-egg-noodles.webp'],
        'tags': [{'group': '口味', 'name': '酸甜'}, {'group': '场景', 'name': '下班快手'}, {'group': '厨具', 'name': '汤锅'}],
        'notes': '虚构演示食谱。番茄先炒出汁，面条另煮再合在一起，汤不容易糊。封面为 AI 示意图。',
        'ingredients': [{'name': '番茄', 'amount': '2个'}, {'name': '鸡蛋', 'amount': '2个'}, {'name': '面条', 'amount': '200克'}, {'name': '青菜', 'amount': '100克'}, {'name': '盐', 'amount': '2克', 'kind': '调料'}, {'name': '油', 'amount': '1勺', 'kind': '调料'}, {'name': '水', 'amount': '700毫升'}],
        'steps': ['番茄切块，鸡蛋打散，青菜洗净。', '锅中热油，蛋液炒至凝固盛出，原锅炒软番茄。', '加水煮开，放回鸡蛋和青菜，煮至青菜熟透后加盐。', '另锅将面条煮熟沥水，分两碗，浇上番茄鸡蛋汤。'],
    },
)
