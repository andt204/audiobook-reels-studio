import pytest
import io

@pytest.mark.asyncio
async def test_dashboard_and_settings_full_flow(async_client, tmp_path, monkeypatch):
    from backend.app.api import settings
    monkeypatch.setattr(settings, "COOKIES_DIR", tmp_path / "cookies")
    # 1. Dashboard Overview
    res_dash = await async_client.get("/api/dashboard")
    assert res_dash.status_code == 200
    dash_data = res_dash.json()
    assert "stats" in dash_data
    assert "pipeline" in dash_data
    assert "activity" in dash_data
    assert "services" in dash_data
    assert "ideas_pending" in dash_data["stats"]
    assert "phase1_ideas" in dash_data["pipeline"]

    # 2. Dashboard Sync
    res_sync = await async_client.post("/api/dashboard/sync")
    assert res_sync.status_code == 200
    assert res_sync.json()["status"] == "synced"

    # 3. Settings Get
    res_settings = await async_client.get("/api/settings")
    assert res_settings.status_code == 200
    settings_data = res_settings.json()
    assert "pipeline" in settings_data
    assert "review" in settings_data
    assert "storage" in settings_data
    assert settings_data["review"]["max_video_regen"] == 2

    # 4. Settings Update
    update_payload = {
        "pipeline": {
            "max_concurrent": 3,
            "video_timeout_min": 20,
        },
        "review": {
            "max_reject_streak": 4,
        },
        "telegram_chat_id": "987654321",
    }
    res_update = await async_client.put("/api/settings", json=update_payload)
    assert res_update.status_code == 200
    updated_settings = res_update.json()
    assert updated_settings["pipeline"]["max_concurrent"] == 3
    assert updated_settings["review"]["max_reject_streak"] == 4
    assert updated_settings["telegram_chat_id"] == "987654321"

    # 5. Cookie Upload
    fake_cookie_content = b'[{"name": "session", "value": "test", "domain": ".muse.ai", "path": "/"}]'
    files = {"file": ("cookie.json", io.BytesIO(fake_cookie_content), "application/json")}
    res_cookie = await async_client.post("/api/settings/cookie", files=files)
    assert res_cookie.status_code == 200
    assert res_cookie.json()["status"] == "success"
    assert (tmp_path / "cookies" / "muse_cookie.json").exists()
    res_bad_cookie = await async_client.post("/api/settings/cookie", files={
        "file": ("facebook.json", b'{"c_user":"test","xs":"test"}', "application/json")
    })
    assert res_bad_cookie.status_code == 400
    assert "Facebook" in res_bad_cookie.json()["detail"]

    # 6. Cleanup Storage
    res_cleanup = await async_client.post("/api/settings/cleanup?days=7")
    assert res_cleanup.status_code == 200
    assert res_cleanup.json()["status"] == "ok"

    # 7. Events & Notifications
    res_events = await async_client.get("/api/events")
    assert res_events.status_code == 200
    events_list = res_events.json()
    assert len(events_list) > 0  # Gồm cookie_upload và sync vừa gọi

    res_unread = await async_client.get("/api/events/unread")
    assert res_unread.status_code == 200
    assert res_unread.json()["unread"] > 0

    res_mark = await async_client.post("/api/events/read-all")
    assert res_mark.status_code == 200
    assert res_mark.json()["success"] is True

    # 8. Status Polling Overview
    res_status = await async_client.get("/api/status")
    assert res_status.status_code == 200
    status_data = res_status.json()
    assert "ideas_pending" in status_data
    assert "videos_pending" in status_data
    assert "errors_count" in status_data
    assert "pipeline_paused" in status_data
    assert status_data["pipeline_paused"] is False

    # Pause and resume pipeline
    res_pause = await async_client.post("/api/status/pause")
    assert res_pause.status_code == 200
    assert res_pause.json()["pipeline_paused"] is True

    res_resume = await async_client.post("/api/status/resume")
    assert res_resume.status_code == 200
    assert res_resume.json()["pipeline_paused"] is False
