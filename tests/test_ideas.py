import pytest
from unittest.mock import AsyncMock

SAMPLE_PROMPT = "Kịch bản {topic} với {message} theo {outline} câu kết {closing_line}, tránh {used_topics}, từ khóa {keywords}"

@pytest.mark.asyncio
async def test_ideas_api_full_lifecycle(async_client,monkeypatch):
    from backend.app.api.ideas import gemini_client
    monkeypatch.setattr(gemini_client,'generate_idea_summary',AsyncMock(return_value={
        'chu_de':'Generated topic','thong_diep':'Generated message','dien_bien':['A','B','C','D'],
        'cau_chot':'Generated closing','sach_tham_khao':'Book - Author'}))
    # 1. Tạo 1 profile trước
    prof_payload = {
        "name": "Kênh Tri Thức",
        "chu_de_co_dinh": "Sách hay",
        "boi_canh": "Studio hiện đại",
        "giong_van": "Trầm ấm",
        "prompt_mau": SAMPLE_PROMPT,
        "tu_khoa": ["Sach", "TriThuc"],
        "so_tu_min": 12,
        "so_tu_max": 15,
        "han_muc_ngay": 5,
        "active": True,
    }
    res_prof = await async_client.post("/api/profiles", json=prof_payload)
    assert res_prof.status_code == 201
    profile_id = res_prof.json()["id"]

    # 2. Tạo 2 ideas
    idea1_payload = {
        "profile_id": profile_id,
        "chu_de": "Tư duy nhanh và chậm",
        "the_loai": "Tâm lý học",
        "thong_diep": "Hệ thống 1 và hệ thống 2",
        "dien_bien": ["Cảnh 1", "Cảnh 2", "Cảnh 3", "Cảnh 4"],
        "cau_chot": "Hãy chậm lại để suy nghĩ sâu sắc hơn",
        "sach_tham_khao": "Thinking, Fast and Slow",
    }
    idea2_payload = {
        "profile_id": profile_id,
        "chu_de": "Sức mạnh của thói quen",
        "the_loai": "Phát triển bản thân",
        "thong_diep": "Vòng lặp thói quen: Gợi ý, hành động, phần thưởng",
        "dien_bien": ["Cảnh A", "Cảnh B", "Cảnh C", "Cảnh D"],
        "cau_chot": "Thay đổi thói quen, thay đổi cuộc đời",
        "sach_tham_khao": "The Power of Habit",
    }
    res_i1 = await async_client.post("/api/ideas", json=idea1_payload)
    assert res_i1.status_code == 201
    i1 = res_i1.json()

    res_i2 = await async_client.post("/api/ideas", json=idea2_payload)
    assert res_i2.status_code == 201
    i2 = res_i2.json()

    # 3. Lấy danh sách ý tưởng chờ duyệt
    res_list = await async_client.get(f"/api/ideas?profile_id={profile_id}&status=cho_duyet")
    assert res_list.status_code == 200
    data = res_list.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2

    # 4. Cập nhật bản nháp chỉnh sửa (draft_edit)
    res_edit = await async_client.put(
        f"/api/ideas/{i1['id']}",
        json={"chu_de": "Tư duy nhanh và chậm (Hiệu đính)", "draft_edit": {"note": "Chỉnh sửa câu chốt"}},
    )
    assert res_edit.status_code == 200
    assert res_edit.json()["chu_de"] == "Tư duy nhanh và chậm (Hiệu đính)"

    # 5. Duyệt ý tưởng 1 kèm edits
    res_approve = await async_client.post(
        f"/api/ideas/{i1['id']}/approve",
        json={"edits": {"topic": "Tư duy nhanh và chậm (Bản duyệt chính thức)", "message": "Thông điệp chốt"}},
    )
    assert res_approve.status_code == 200
    approve_data = res_approve.json()
    assert approve_data["success"] is True
    assert approve_data["idea"]["status"] == "da_duyet"
    assert "video_id" in approve_data

    # Thử duyệt lại ý tưởng 1 -> phải báo 409 Conflict
    res_reapprove = await async_client.post(f"/api/ideas/{i1['id']}/approve")
    assert res_reapprove.status_code == 409

    # 6. Từ chối ý tưởng 2
    res_reject = await async_client.post(
        f"/api/ideas/{i2['id']}/reject",
        json={"reason": "Nội dung chưa cuốn hút"},
    )
    assert res_reject.status_code == 200
    reject_data = res_reject.json()
    assert reject_data["success"] is True
    assert reject_data["idea"]["status"] == "tu_choi"
    assert reject_data["reject_streak"] == 1

    # 7. Test endpoint generate (202 Accepted)
    res_gen = await async_client.post("/api/ideas/generate", json={"profile_id": profile_id})
    assert res_gen.status_code == 202
    assert res_gen.json()["status"] in ["queued", "success"]
