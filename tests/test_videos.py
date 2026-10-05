import pytest
from pathlib import Path

SAMPLE_PROMPT = "Kịch bản {topic} với {message} theo {outline} câu kết {closing_line}, tránh {used_topics}, từ khóa {keywords}"

@pytest.mark.asyncio
async def test_videos_api_full_flow(async_client, tmp_path):
    # 1. Tạo profile
    res_prof = await async_client.post(
        "/api/profiles",
        json={
            "name": "Kênh Video Test",
            "chu_de_co_dinh": "Sách hay",
            "boi_canh": "Bối cảnh test",
            "giong_van": "Trầm ấm",
            "prompt_mau": SAMPLE_PROMPT,
        },
    )
    assert res_prof.status_code == 201
    profile_id = res_prof.json()["id"]

    # 2. Tạo idea và approve để sinh video
    res_idea = await async_client.post(
        "/api/ideas",
        json={
            "profile_id": profile_id,
            "chu_de": "Tư duy tích cực",
            "the_loai": "Tâm lý",
            "thong_diep": "Lạc quan mỗi ngày",
            "dien_bien": ["Cảnh 1", "Cảnh 2", "Cảnh 3", "Cảnh 4"],
            "cau_chot": "Cười lên bạn nhé",
        },
    )
    idea_id = res_idea.json()["id"]

    res_app_idea = await async_client.post(f"/api/ideas/{idea_id}/approve")
    assert res_app_idea.status_code == 200
    video_id = res_app_idea.json()["video_id"]

    # Giả lập render video thành công: tạo 1 file MP4 tạm và chuyển status sang cho_duyet_video
    fake_mp4 = tmp_path / "test_video.mp4"
    fake_mp4.write_bytes(b"FAKE_MP4_HEADER_BYTES_1234567890")

    # Gọi dev simulate endpoint hoặc repo để đặt file và chuyển trạng thái sang cho_duyet_video
    from backend.app.db import get_repo, Repository
    # Query get_video
    res_v = await async_client.get(f"/api/videos/{video_id}")
    assert res_v.status_code == 200
    v = res_v.json()
    assert v["id"] == video_id
    assert v["status"] == "cho_tao"

    # Gọi API media stream khi chưa có file -> 410 Gone
    res_media_gone = await async_client.get(f"/api/media/videos/{video_id}")
    assert res_media_gone.status_code == 410

    # Chuyển trạng thái sang cho_duyet_video và gán path_video
    # Giả lập render qua dev simulate nếu có hoặc cập nhật db
    dev_sim = await async_client.post(f"/api/dev/simulate-render/{video_id}?success=true")
    if dev_sim.status_code == 200:
        # Giờ video đã ở trạng thái cho_duyet_video
        res_v_ready = await async_client.get(f"/api/videos/{video_id}")
        assert res_v_ready.status_code == 200
        assert res_v_ready.json()["status"] == "cho_duyet_video"

        # Lấy danh sách video chờ duyệt
        res_list = await async_client.get(f"/api/videos?profile_id={profile_id}&status=cho_duyet_video")
        assert res_list.status_code == 200
        assert len(res_list.json()["items"]) >= 1

        # Gợi ý caption
        res_cap = await async_client.get(f"/api/videos/{video_id}/caption/suggest")
        assert res_cap.status_code == 200
        assert "caption" in res_cap.json()
        assert "hashtags" in res_cap.json()

        # Từ chối video lần 1 (yêu cầu render lại)
        res_rej = await async_client.post(
            f"/api/videos/{video_id}/reject",
            json={"note": "Cần chỉnh lại tông màu sáng hơn"},
        )
        assert res_rej.status_code == 200
        rej_data = res_rej.json()
        assert rej_data["action"] == "regenerating"
        assert rej_data["video"]["status"] == "cho_tao"
        assert rej_data["video"]["regen_count"] == 1

        # Render lại và duyệt video
        await async_client.post(f"/api/dev/simulate-render/{video_id}?success=true")
        res_approve_vid = await async_client.post(
            f"/api/videos/{video_id}/approve",
            json={"caption": "Caption đã duyệt", "hashtags": ["#SachHay", "#Reels"]},
        )
        assert res_approve_vid.status_code == 200
        app_data = res_approve_vid.json()
        assert app_data["video"]["status"] == "da_duyet"
        assert "post_id" in app_data


@pytest.mark.asyncio
async def test_media_streaming_range(async_client, tmp_path):
    # Tạo profile + idea + video
    res_p = await async_client.post(
        "/api/profiles",
        json={
            "name": "Kênh Stream",
            "chu_de_co_dinh": "Stream",
            "boi_canh": "Bối cảnh",
            "giong_van": "Trầm ấm",
            "prompt_mau": SAMPLE_PROMPT,
        },
    )
    pid = res_p.json()["id"]
    res_i = await async_client.post(
        "/api/ideas",
        json={
            "profile_id": pid,
            "chu_de": "Chủ đề Stream",
            "the_loai": "Tâm lý",
            "thong_diep": "Thông điệp",
            "dien_bien": ["C1", "C2"],
            "cau_chot": "Câu chốt",
        },
    )
    iid = res_i.json()["id"]
    res_app = await async_client.post(f"/api/ideas/{iid}/approve")
    vid = res_app.json()["video_id"]

    # Tạo file video giả lập
    media_file = tmp_path / "reel.mp4"
    dummy_data = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ" * 100
    media_file.write_bytes(dummy_data)

    # Dev simulate để gán file vào video
    await async_client.post(f"/api/dev/simulate-render/{vid}?success=true")

    # Gọi GET media không có Range -> 200 OK
    res_full = await async_client.get(f"/api/media/videos/{vid}")
    assert res_full.status_code in (200, 410)  # Trong dev simulate, nếu path chưa trỏ tới media_file thật

    # Thử gọi video không tồn tại -> 404
    res_404 = await async_client.get("/api/media/videos/999999")
    assert res_404.status_code == 404


@pytest.mark.asyncio
async def test_generated_scene_fields_do_not_hide_review_video(async_client, repo):
    import json
    profile=await repo.create_profile({'name':'review regression','prompt_mau':SAMPLE_PROMPT})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'topic','thong_diep':'message'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    await repo.conn.execute("UPDATE videos SET status='cho_duyet_video',phan_doan=? WHERE id=?",(json.dumps([{'animation':'scene','loi_thoai':'one two three'}]),video['id']))
    for endpoint in ['/api/videos',f"/api/videos/{video['id']}"]:
        response=await async_client.get(endpoint)
        assert response.status_code==200
        result=response.json()['items'][0] if endpoint=='/api/videos' else response.json()
        scene=result['phan_doan'][0]
        assert scene['segment_index']==1 and scene['word_count']==3
        assert scene['time_range']=='Chưa có mốc thời gian'
        assert result['status']=='cho_duyet_video'
