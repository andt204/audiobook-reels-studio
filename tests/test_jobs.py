import pytest

SAMPLE_PROMPT = "Kịch bản {topic} với {message} theo {outline} câu kết {closing_line}, tránh {used_topics}, từ khóa {keywords}"

@pytest.mark.asyncio
async def test_jobs_api_full_flow(async_client, monkeypatch):
    # run-now must not open a real browser or touch the production database.
    from unittest.mock import AsyncMock
    from backend.app.api import jobs
    monkeypatch.setattr(jobs, "_bg_run_pipeline", AsyncMock())
    # 1. Tạo profile
    res_p = await async_client.post(
        "/api/profiles",
        json={
            "name": "Kênh Jobs Test",
            "chu_de_co_dinh": "Sách hay",
            "boi_canh": "Bối cảnh",
            "giong_van": "Trầm ấm",
            "prompt_mau": SAMPLE_PROMPT,
        },
    )
    pid = res_p.json()["id"]

    # 2. Tạo idea và duyệt để tạo video
    res_i = await async_client.post(
        "/api/ideas",
        json={
            "profile_id": pid,
            "chu_de": "Tư duy thiết kế",
            "the_loai": "Sáng tạo",
            "thong_diep": "Đồng cảm với người dùng",
            "dien_bien": ["B1", "B2"],
            "cau_chot": "Thiết kế cho tương lai",
            "sach_tham_khao": "Design Thinking",
        },
    )
    iid = res_i.json()["id"]
    res_app = await async_client.post(f"/api/ideas/{iid}/approve")
    vid = res_app.json()["video_id"]

    # 3. Lấy danh sách jobs -> phải thấy video với status = cho_tao
    res_jobs = await async_client.get(f"/api/jobs?profile_id={pid}")
    assert res_jobs.status_code == 200
    jobs_data = res_jobs.json()
    assert jobs_data["total"] >= 1
    found = next((j for j in jobs_data["items"] if j["id"] == vid), None)
    assert found is not None
    assert found["status"] == "cho_tao"
    assert found["task_code"] == f"#REEL-{vid:03d}"

    # 4. Lấy chi tiết job
    res_detail = await async_client.get(f"/api/jobs/{vid}")
    assert res_detail.status_code == 200
    assert res_detail.json()["id"] == vid
    assert isinstance(res_detail.json()["logs"], list)

    # 5. Giả lập video bị lỗi render hệ thống
    await async_client.post(f"/api/dev/simulate-render/{vid}?success=false")
    res_err = await async_client.get(f"/api/jobs/{vid}")
    assert res_err.json()["status"] == "loi"

    # Thử lại video bị lỗi render -> chuyển về cho_tao, không tăng regen_count
    res_retry = await async_client.post(f"/api/jobs/{vid}/retry")
    assert res_retry.status_code == 200
    assert res_retry.json()["video"]["status"] == "cho_tao"
    assert res_retry.json()["video"]["regen_count"] == 0

    # 6. Giả lập video render thành công và duyệt video -> tạo bài đăng
    await async_client.post(f"/api/dev/simulate-render/{vid}?success=true")
    res_approve_vid = await async_client.post(f"/api/videos/{vid}/approve")
    post_id = res_approve_vid.json()["post_id"]

    # 7. Kiểm tra job sau khi tạo bài đăng: status = cho_dang, post_id gắn đúng
    res_job_post = await async_client.get(f"/api/jobs/{vid}")
    assert res_job_post.json()["status"] == "cho_dang"
    assert res_job_post.json()["post_id"] == post_id

    # 8. Xác nhận bài đăng thủ công: POST /api/posts/{id}/confirm
    # Đặt post thành dang_chua_ro để xác nhận
    from backend.app.db import get_repo
    # Gọi confirm post khi post ở trạng thái cho_dang -> báo 409 vì chỉ cho phép khi dang_chua_ro hoặc loi
    res_bad_confirm = await async_client.post(
        f"/api/posts/{post_id}/confirm",
        json={"result": "posted"},
    )
    assert res_bad_confirm.status_code == 409

    # 9. Test run-now
    res_run = await async_client.post("/api/jobs/run-now")
    assert res_run.status_code == 200
    assert res_run.json()["status"] == "empty"
    assert res_run.json()["processed"] == 0

@pytest.mark.asyncio
async def test_run_now_paused_is_explicit(async_client, repo, monkeypatch):
    from unittest.mock import AsyncMock
    from backend.app.api import jobs
    worker = AsyncMock()
    monkeypatch.setattr(jobs, "_bg_run_pipeline", worker)
    await repo.set_setting("pipeline_paused", "true")
    response = await async_client.post("/api/jobs/run-now")
    assert response.status_code == 409
    assert "tạm dừng" in response.json()["detail"]
    worker.assert_not_called()

@pytest.mark.asyncio
async def test_delete_queue_protects_running_review_and_posts(async_client, repo):
    profile=await repo.create_profile({'name':'delete queue','prompt_mau':SAMPLE_PROMPT})
    other=await repo.create_profile({'name':'other channel','prompt_mau':SAMPLE_PROMPT})
    async def make(pid,state):
        idea=await repo.create_idea({'profile_id':pid,'chu_de':state,'thong_diep':'message'})
        _,video=await repo.atomic_approve_idea(idea['id'])
        await repo.conn.execute('UPDATE videos SET status=? WHERE id=?',(state,video['id']))
        return video['id']
    queued=await make(profile['id'],'cho_tao')
    failed=await make(profile['id'],'loi')
    running=await make(profile['id'],'dang_tao')
    review=await make(profile['id'],'cho_duyet_video')
    posted=await make(profile['id'],'cho_duyet_video')
    await repo.atomic_approve_video(posted)
    await repo.conn.execute("UPDATE videos SET status='loi' WHERE id=?",(posted,))
    unrelated=await make(other['id'],'cho_tao')
    for protected in (running,review,posted):
        assert (await async_client.delete(f'/api/jobs/{protected}')).status_code==409
    response=await async_client.delete(f"/api/jobs?profile_id={profile['id']}")
    assert response.status_code==200 and response.json()['deleted']==2
    assert await repo.get_video_with_details(queued) is None
    assert await repo.get_video_with_details(failed) is None
    for protected in (running,review,posted,unrelated):
        assert await repo.get_video_with_details(protected) is not None
    assert (await async_client.delete(f'/api/jobs/{queued}')).status_code==404
    response=await async_client.delete(f'/api/jobs/{unrelated}')
    assert response.status_code==200 and response.json()['deleted']==1
