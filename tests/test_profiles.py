import pytest

SAMPLE_PROMPT = "Kịch bản {topic} với {message} theo {outline} câu kết {closing_line}, tránh {used_topics}, từ khóa {keywords}"

@pytest.mark.asyncio
async def test_profiles_api_crud(async_client):
    # 1. Ban đầu danh sách rỗng
    res = await async_client.get("/api/profiles")
    assert res.status_code == 200
    assert res.json() == []

    # 2. Tạo profile lỗi do thiếu placeholder
    bad_payload = {
        "name": "Kênh Lỗi",
        "chu_de_co_dinh": "Chủ đề A",
        "boi_canh": "Bối cảnh B",
        "giong_van": "Giọng văn C",
        "prompt_mau": "Chỉ có {topic}",
    }
    res_bad = await async_client.post("/api/profiles", json=bad_payload)
    assert res_bad.status_code == 422  # Pydantic validation error

    # 3. Tạo profile thành công với đủ 6 placeholder
    good_payload = {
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
    res_create = await async_client.post("/api/profiles", json=good_payload)
    assert res_create.status_code == 201
    p = res_create.json()
    assert p["id"] == 1
    assert p["name"] == "Kênh Tri Thức"
    assert p["reject_streak"] == 0
    assert p["is_paused"] is False

    # 4. Lấy chi tiết profile
    res_get = await async_client.get(f"/api/profiles/{p['id']}")
    assert res_get.status_code == 200
    assert res_get.json()["name"] == "Kênh Tri Thức"

    # 5. Cập nhật profile
    res_update = await async_client.put(f"/api/profiles/{p['id']}", json={"name": "Kênh Tri Thức Mới"})
    assert res_update.status_code == 200
    assert res_update.json()["name"] == "Kênh Tri Thức Mới"

    # 6. Duplicate profile
    res_dup = await async_client.post(f"/api/profiles/{p['id']}/duplicate")
    assert res_dup.status_code == 201
    dup_p = res_dup.json()
    assert dup_p["id"] == 2
    assert "Bản sao" in dup_p["name"]

    # 7. Resume profile
    res_resume = await async_client.post(f"/api/profiles/{p['id']}/resume")
    assert res_resume.status_code == 200
    assert res_resume.json()["reject_streak"] == 0

    # 8. Xóa profile bản sao
    res_del = await async_client.delete(f"/api/profiles/{dup_p['id']}")
    assert res_del.status_code == 200

    # 9. Kiểm tra lại danh sách chỉ còn 1 profile
    res_list = await async_client.get("/api/profiles")
    assert len(res_list.json()) == 1
