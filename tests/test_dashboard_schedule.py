import json
import pytest
from backend.app.services.schedule_models import ScheduleConfig


@pytest.mark.asyncio
async def test_dashboard_capacity_uses_applied_schedule_not_render_quota(repo):
    profile = await repo.create_profile({'name': 'Channel', 'prompt_mau': '{topic}', 'han_muc_ngay': 9})
    assert (await repo.get_dashboard_data())['stats']['daily_limit'] == 2
    cfg = ScheduleConfig().snapshot()
    cfg['windows'].append({'name': 'Trưa', 'start': '12:00', 'end': '13:00', 'capacity': 1})
    draft = ScheduleConfig().snapshot()
    await repo.conn.execute('UPDATE profiles SET schedule_config_json=?,schedule_draft_json=? WHERE id=?',
                            (json.dumps(cfg), json.dumps(draft), profile['id']))
    await repo.conn.commit()
    assert (await repo.get_dashboard_data())['stats']['daily_limit'] == 3
    cfg['schedule_enabled'] = False
    await repo.conn.execute('UPDATE profiles SET schedule_config_json=? WHERE id=?', (json.dumps(cfg), profile['id']))
    await repo.conn.commit()
    assert (await repo.get_dashboard_data())['stats']['daily_limit'] == 0
    await repo.conn.execute('UPDATE profiles SET active=0 WHERE id=?', (profile['id'],))
    await repo.conn.commit()
    assert (await repo.get_dashboard_data())['stats']['daily_limit'] == 0
