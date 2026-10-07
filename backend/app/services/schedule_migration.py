"""Transactional v3 migration; rebuild the posts CHECK without losing identifiers."""
import re

POST_STATES=('cho_dang','dang_dang','da_dang','dang_chua_ro','loi','cho_xep_lich','da_xep_gio','dang_len_lich','da_len_lich','dang_huy','huy_chua_ro','da_huy')

async def migrate_v3(conn):
    await conn.execute('PRAGMA foreign_keys=OFF')
    await conn.execute('BEGIN IMMEDIATE')
    try:
        cursor=await conn.execute("SELECT sql FROM sqlite_master WHERE name='posts'")
        original=(await cursor.fetchone())[0]
        cursor=await conn.execute("SELECT sql FROM sqlite_master WHERE tbl_name='posts' AND type IN ('index','trigger') AND sql IS NOT NULL")
        original_objects=[r[0] for r in await cursor.fetchall()]
        cursor=await conn.execute('SELECT COUNT(*) FROM posts');count=(await cursor.fetchone())[0]
        cursor=await conn.execute("SELECT seq FROM sqlite_sequence WHERE name='posts'");seq=await cursor.fetchone()
        states=','.join(repr(s) for s in POST_STATES)
        new=re.sub(r'CREATE TABLE\s+(?:IF NOT EXISTS\s+)?["`\[]?posts["`\]]?', 'CREATE TABLE posts_v3',original,count=1,flags=re.I)
        if re.search(r'CHECK\s*\(status\s+IN',new,re.I):
            new=re.sub(r"CHECK\s*\(status\s+IN\s*\([^)]*\)\)",f'CHECK(status IN ({states}))',new,flags=re.I)
        else: new=new[:new.rfind(')')]+f', CHECK(status IN ({states}))'+new[new.rfind(')'):]
        await conn.execute(new)
        cursor=await conn.execute('PRAGMA table_info(posts)');columns=[r[1] for r in await cursor.fetchall()]
        names=','.join('"'+name+'"' for name in columns)
        await conn.execute(f'INSERT INTO posts_v3({names}) SELECT {names} FROM posts')
        await conn.execute('DROP TABLE posts');await conn.execute('ALTER TABLE posts_v3 RENAME TO posts')
        for sql in original_objects: await conn.execute(sql)
        if seq: await conn.execute("UPDATE sqlite_sequence SET seq=MAX(seq,?) WHERE name='posts'",(seq[0],))
        additions={
          'profiles':{'schedule_config_json':'TEXT','schedule_draft_json':'TEXT','schedule_revision':'INTEGER NOT NULL DEFAULT 1','schedule_chat_url':'TEXT','schedule_enabled':'INTEGER NOT NULL DEFAULT 1'},
          'posts':{'batch_id':'INTEGER REFERENCES schedule_batches(id)','generation':'INTEGER NOT NULL DEFAULT 1','approved_at':'TEXT','muse_schedule_id':'TEXT','cancel_attempts':'INTEGER NOT NULL DEFAULT 0','schedule_owner':"TEXT NOT NULL DEFAULT 'app' CHECK(schedule_owner IN ('app','manual','scheduled_muse'))",'last_checked_at':'TEXT'}
        }
        for table,fields in additions.items():
            cursor=await conn.execute(f'PRAGMA table_info({table})')
            existing={r[1] for r in await cursor.fetchall()}
            for name,declaration in fields.items():
                if name not in existing: await conn.execute(f'ALTER TABLE {table} ADD COLUMN {name} {declaration}')
        statements=[
          "CREATE TABLE schedule_batches(id INTEGER PRIMARY KEY,profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,version INTEGER NOT NULL,status TEXT NOT NULL CHECK(status IN ('planning','active','superseding','superseded','completed')),period_start TEXT NOT NULL,period_end TEXT NOT NULL,config_json TEXT NOT NULL,created_at TEXT NOT NULL,superseded_at TEXT,superseded_by INTEGER REFERENCES schedule_batches(id),last_wait_notice TEXT,UNIQUE(profile_id,version,period_start))",
          "CREATE TABLE schedule_slots(id INTEGER PRIMARY KEY,profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,batch_id INTEGER NOT NULL REFERENCES schedule_batches(id) ON DELETE CASCADE,local_date TEXT NOT NULL,window_name TEXT NOT NULL,window_start TEXT NOT NULL,window_end TEXT NOT NULL,position INTEGER NOT NULL,planned_at TEXT NOT NULL,post_id INTEGER REFERENCES posts(id) ON DELETE SET NULL,status TEXT NOT NULL CHECK(status IN ('open','assigned','done','locked','retired')),UNIQUE(batch_id,local_date,window_name,position))",
          "CREATE UNIQUE INDEX schedule_slot_post ON schedule_slots(post_id) WHERE status IN ('assigned','locked') AND post_id IS NOT NULL",
          "CREATE TABLE post_schedule_history(id INTEGER PRIMARY KEY,post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,generation INTEGER NOT NULL,batch_id INTEGER REFERENCES schedule_batches(id),scheduled_at TEXT,muse_schedule_id TEXT,outcome TEXT CHECK(outcome IN ('accepted','cancelled','posted','never_accepted','unknown')),created_at TEXT NOT NULL,UNIQUE(post_id,generation))",
          "CREATE UNIQUE INDEX one_effective_generation ON post_schedule_history(post_id) WHERE outcome IN ('accepted','unknown')",
          "CREATE TABLE replan_runs(id INTEGER PRIMARY KEY,profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,old_batch_id INTEGER REFERENCES schedule_batches(id),new_batch_id INTEGER REFERENCES schedule_batches(id),status TEXT NOT NULL CHECK(status IN ('running','done','failed','needs_attention')),step INTEGER NOT NULL DEFAULT 1,new_config_json TEXT NOT NULL,summary_json TEXT NOT NULL DEFAULT '{}',started_at TEXT NOT NULL,finished_at TEXT)",
          "CREATE UNIQUE INDEX one_running_replan ON replan_runs(profile_id) WHERE status='running'",
          "CREATE TABLE schedule_commands(id INTEGER PRIMARY KEY,request_id TEXT NOT NULL UNIQUE,profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,batch_id INTEGER REFERENCES schedule_batches(id),run_id INTEGER REFERENCES replan_runs(id),action TEXT NOT NULL CHECK(action IN ('schedule','cancel','query')),state TEXT NOT NULL CHECK(state IN ('prepared','sending','done','unknown','failed')),payload_json TEXT NOT NULL,reply_json TEXT,sent_at TEXT,created_at TEXT NOT NULL,finished_at TEXT)",
          "CREATE TABLE schedule_command_items(command_id INTEGER NOT NULL REFERENCES schedule_commands(id) ON DELETE CASCADE,post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,generation INTEGER NOT NULL,schedule_key TEXT NOT NULL,PRIMARY KEY(command_id,post_id))",
          "CREATE TRIGGER posted_video_terminal BEFORE UPDATE OF status ON posts WHEN OLD.status='da_dang' AND NEW.status!='da_dang' BEGIN SELECT RAISE(ABORT,'Published video cannot be rescheduled'); END"
        ]
        for sql in statements:
            sql=sql.replace('CREATE TABLE ', 'CREATE TABLE IF NOT EXISTS ').replace('CREATE UNIQUE INDEX ', 'CREATE UNIQUE INDEX IF NOT EXISTS ').replace('CREATE TRIGGER ', 'CREATE TRIGGER IF NOT EXISTS ')
            await conn.execute(sql)
        await conn.execute('UPDATE posts SET approved_at=created_at')
        cursor=await conn.execute('SELECT COUNT(*) FROM posts');assert (await cursor.fetchone())[0]==count
        cursor=await conn.execute('PRAGMA foreign_key_check')
        if await cursor.fetchall(): raise RuntimeError('Migration v3 violated foreign keys')
        await conn.execute('PRAGMA user_version=3');await conn.execute('COMMIT')
    except BaseException:
        await conn.execute('ROLLBACK');raise
    finally: await conn.execute('PRAGMA foreign_keys=ON')
