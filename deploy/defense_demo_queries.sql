-- openGauss 7.0.0 gsql，连接应用业务 schema 后运行。
\echo '整份执行：gsql ... -v demo_user="<带单引号的用户名>" -f deploy/defense_demo_queries.sql'
\echo '单段粘贴：先设置 demo_user，默认演示用户名为 shishi-defense-demo。具体命令见下方注释。'
-- 整份执行示例：gsql ... -v demo_user="'shishi-defense-demo'" -f deploy/defense_demo_queries.sql
-- 单段粘贴前，在 gsql 中运行一次：\set demo_user '\'shishi-defense-demo\''
-- 换账号时替换 'shishi-defense-demo' 中的用户名，保留 SQL 引号。
-- 也可在复制的 SQL 中直接将 :demo_user 换成 'shishi-defense-demo'。
\set ON_ERROR_STOP on

-- Step 0 核对版本、连接身份与 13 张业务表行数
SELECT version();
SELECT current_user, current_database(), current_schema();

SELECT 'users' AS table_name, COUNT(*) AS row_count FROM users
UNION ALL SELECT 'sessions', COUNT(*) FROM sessions
UNION ALL SELECT 'recipes', COUNT(*) FROM recipes
UNION ALL SELECT 'tag_groups', COUNT(*) FROM tag_groups
UNION ALL SELECT 'tags', COUNT(*) FROM tags
UNION ALL SELECT 'settings', COUNT(*) FROM settings
UNION ALL SELECT 'shopping', COUNT(*) FROM shopping
UNION ALL SELECT 'meal_plan', COUNT(*) FROM meal_plan
UNION ALL SELECT 'cooking_sessions', COUNT(*) FROM cooking_sessions
UNION ALL SELECT 'cooking_dishes', COUNT(*) FROM cooking_dishes
UNION ALL SELECT 'cooking_uploads', COUNT(*) FROM cooking_uploads
UNION ALL SELECT 'cooking_recipe_instances', COUNT(*) FROM cooking_recipe_instances
UNION ALL SELECT 'quest_assessments', COUNT(*) FROM quest_assessments;

-- Step 1 查看演示账号、记录归属与自增 ID
SELECT id, username, created_at FROM users WHERE username = :demo_user;

WITH demo AS (SELECT id FROM users WHERE username = :demo_user)
SELECT 'sessions' AS table_name, COUNT(*) AS row_count FROM sessions JOIN demo ON sessions.user_id = demo.id
UNION ALL SELECT 'recipes', COUNT(*) FROM recipes JOIN demo ON recipes.user_id = demo.id
UNION ALL SELECT 'tag_groups', COUNT(*) FROM tag_groups JOIN demo ON tag_groups.user_id = demo.id
UNION ALL SELECT 'tags', COUNT(*) FROM tags JOIN tag_groups ON tags.group_id = tag_groups.id
    JOIN demo ON tag_groups.user_id = demo.id
UNION ALL SELECT 'settings', COUNT(*) FROM settings JOIN demo ON split_part(settings.key, ':', 1) = demo.id::text
UNION ALL SELECT 'shopping', COUNT(*) FROM shopping JOIN demo ON shopping.user_id = demo.id
UNION ALL SELECT 'meal_plan', COUNT(*) FROM meal_plan JOIN demo ON meal_plan.user_id = demo.id
UNION ALL SELECT 'cooking_sessions', COUNT(*) FROM cooking_sessions JOIN demo ON cooking_sessions.user_id = demo.id
UNION ALL SELECT 'cooking_dishes', COUNT(*) FROM cooking_dishes JOIN demo ON cooking_dishes.user_id = demo.id
UNION ALL SELECT 'cooking_uploads', COUNT(*) FROM cooking_uploads JOIN demo ON cooking_uploads.user_id = demo.id
UNION ALL SELECT 'cooking_recipe_instances', COUNT(*) FROM cooking_recipe_instances
    JOIN demo ON cooking_recipe_instances.user_id = demo.id
UNION ALL SELECT 'quest_assessments', COUNT(*) FROM quest_assessments JOIN demo ON quest_assessments.user_id = demo.id;

SELECT r.id, r.user_id, r.source, left(r.body, 140) AS body_excerpt
FROM recipes r JOIN users u ON u.id = r.user_id
WHERE u.username = :demo_user
ORDER BY r.id DESC LIMIT 5;

-- 序列绑定与表内最大 ID。max_id 是现存数据的上界。
SELECT 'users' AS table_name, pg_get_serial_sequence('users', 'id') AS sequence_name,
       MAX(id) AS max_id FROM users
UNION ALL SELECT 'recipes', pg_get_serial_sequence('recipes', 'id'), MAX(id) FROM recipes
UNION ALL SELECT 'cooking_sessions', pg_get_serial_sequence('cooking_sessions', 'id'),
                 MAX(id) FROM cooking_sessions;

-- Step 2 对比最近修改的食谱和保存同一食谱的历史快照
-- 彩排用单菜餐次。逐道展开历史菜品，按同一用户与 recipe_id 匹配。
WITH latest_recipe AS (
    SELECT r.id, r.user_id, r.body, r.body::json AS doc
    FROM recipes r JOIN users u ON u.id = r.user_id
    WHERE u.username = :demo_user
    ORDER BY COALESCE(r.body::json ->> 'updated_at', r.body::json ->> 'created_at') DESC NULLS LAST,
             r.id DESC
    LIMIT 1
), history AS (
    SELECT s.id, s.state, s.cooked_on, left(s.body, 200) AS session_excerpt,
           json_array_elements(s.body::json -> 'dishes') AS dish
    FROM cooking_sessions s JOIN latest_recipe r ON r.user_id = s.user_id
    WHERE s.state IN ('completed', 'withdrawn')
)
SELECT r.id AS recipe_id, r.doc ->> 'updated_at' AS recipe_edited_at,
       left(r.body, 140) AS recipe_excerpt,
       h.id AS session_id, h.state, h.cooked_on, h.session_excerpt,
       r.doc -> 'ingredients' -> 0 ->> 'amount' AS current_amount,
       h.dish -> 'snapshot' -> 'ingredients' -> 0 ->> 'amount' AS historical_amount
FROM latest_recipe r
LEFT JOIN history h ON h.dish ->> 'recipe_id' = r.id::text
ORDER BY h.cooked_on DESC NULLS LAST, h.id DESC NULLS LAST LIMIT 5;

-- Step 3 先看近期下厨明细，再汇总上海当前月的完成餐次与开火天数
SELECT s.id, s.cooked_on, s.state, s.number, s.version
FROM cooking_sessions s JOIN users u ON u.id = s.user_id
WHERE u.username = :demo_user
ORDER BY s.cooked_on DESC, s.state, s.id DESC LIMIT 12;

WITH month_start AS (
    SELECT date_trunc('month', current_timestamp AT TIME ZONE 'Asia/Shanghai') AS first_day
)
SELECT COUNT(*) AS meals, COUNT(DISTINCT cooked_on) AS cooked_days
FROM cooking_sessions CROSS JOIN month_start
WHERE user_id = (SELECT id FROM users WHERE username = :demo_user)
  AND state = 'completed'
  AND cooked_on BETWEEN to_char(first_day, 'YYYY-MM-DD')
                    AND to_char(first_day + interval '1 month' - interval '1 day', 'YYYY-MM-DD');

-- Step 4 核对业务表约束、索引与行删除后的清理触发器
SELECT r.relname AS table_name, c.conname, c.contype, pg_get_constraintdef(c.oid) AS definition
FROM pg_constraint c
JOIN pg_class r ON r.oid = c.conrelid
JOIN pg_namespace n ON n.oid = r.relnamespace
WHERE n.nspname = current_schema() AND c.contype IN ('p', 'u', 'c', 'f')
  AND r.relname IN ('users', 'sessions', 'recipes', 'tag_groups', 'tags', 'settings',
                    'shopping', 'meal_plan', 'cooking_sessions', 'cooking_dishes',
                    'cooking_uploads', 'cooking_recipe_instances', 'quest_assessments')
ORDER BY r.relname, c.contype, c.conname;

SELECT tablename, indexname, indexdef FROM pg_indexes
WHERE schemaname = current_schema()
  AND tablename IN ('users', 'sessions', 'recipes', 'tag_groups', 'tags', 'settings',
                    'shopping', 'meal_plan', 'cooking_sessions', 'cooking_dishes',
                    'cooking_uploads', 'cooking_recipe_instances', 'quest_assessments')
ORDER BY tablename, indexname;

-- tgtype=9 表示逐行（1）、删除事件（8）、事件之后执行。
SELECT r.relname AS table_name, t.tgname, t.tgenabled, pg_get_triggerdef(t.oid) AS definition
FROM pg_trigger t
JOIN pg_class r ON r.oid = t.tgrelid
JOIN pg_namespace n ON n.oid = r.relnamespace
WHERE n.nspname = current_schema() AND r.relname IN ('users', 'recipes')
  AND t.tgtype = 9 AND left(t.tgname, 6) = 'purge_'
ORDER BY r.relname, t.tgname;
