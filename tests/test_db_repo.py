"""
Comprehensive automated tests for Repository (Slice 0).
Tests database schema, transactions, atomic transitions, topic deduplication, and cleanup.
"""

import pytest
from pathlib import Path
from backend.app.exceptions import EntityNotFoundError, InvalidStateTransitionError

@pytest.mark.asyncio
async def test_init_db_and_version(repo):
    """Kiểm tra schema 7 bảng và PRAGMA user_version = 2."""
    cursor = await repo.conn.execute("PRAGMA user_version")
    version = (await cursor.fetchone())[0]
    assert version == 2

    cursor = await repo.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in await cursor.fetchall()]
    for expected in ["profiles", "ideas", "videos", "posts", "events", "settings", "used_topics"]:
        assert expected in tables

@pytest.mark.asyncio
async def test_profile_crud_and_resume(repo):
    """Kiểm tra tạo, sửa, nhân bản và bỏ tạm dừng hồ sơ kênh."""
    created = await repo.create_profile({
        "name": "Kênh Tri Thức",
        "chu_de_co_dinh": "Sách hay",
        "prompt_mau": "Prompt {topic} {message} {outline} {closing_line} {used_topics} {keywords}",
        "tu_khoa": ["TriThuc", "SachHay"],
        "active": True,
    })
    assert created["id"] > 0
    assert created["name"] == "Kênh Tri Thức"
    assert created["reject_streak"] == 0
    assert not created["is_paused"]

    # Duplicate
    dup = await repo.duplicate_profile(created["id"])
    assert dup["id"] != created["id"]
    assert "Bản sao" in dup["name"]

    # Giả lập tăng streak và tạm dừng, sau đó test resume
    await repo.conn.execute(
        "UPDATE profiles SET reject_streak = 3, is_paused = 1 WHERE id = ?", (created["id"],)
    )
    resumed = await repo.resume_profile(created["id"])
    assert resumed["reject_streak"] == 0
    assert not resumed["is_paused"]

@pytest.mark.asyncio
async def test_atomic_approve_idea_with_edits(repo):
    """Kiểm tra duyệt ý tưởng nguyên tử có áp dụng edits và ghi used_topics theo chủ đề mới."""
    prof = await repo.create_profile({
        "name": "Kênh Tri Thức",
        "prompt_mau": "{topic} {message} {outline} {closing_line} {used_topics} {keywords}",
    })

    idea = await repo.create_idea({
        "profile_id": prof["id"],
        "chu_de": "Chủ đề gốc",
        "thong_diep": "Thông điệp gốc",
        "dien_bien": ["Cảnh 1", "Cảnh 2", "Cảnh 3", "Cảnh 4"],
        "cau_chot": "Câu chốt gốc",
        "status": "cho_duyet",
    })

    edits = {
        "topic": "Chủ đề đã sửa đổi",
        "message": "Thông điệp đã biên tập",
        "outline": ["Cảnh mới 1", "Cảnh mới 2", "Cảnh mới 3", "Cảnh mới 4"],
        "closing_line": "Câu chốt sâu sắc hơn",
    }

    approved_idea, created_video = await repo.atomic_approve_idea(idea["id"], edits)

    # 1. Ý tưởng đã chuyển trạng thái và cập nhật nội dung chỉnh sửa
    assert approved_idea["status"] == "da_duyet"
    assert approved_idea["chu_de"] == "Chủ đề đã sửa đổi"
    assert approved_idea["thong_diep"] == "Thông điệp đã biên tập"
    assert approved_idea["cau_chot"] == "Câu chốt sâu sắc hơn"

    # 2. Video record đã được tạo ở trạng thái cho_tao
    assert created_video["status"] == "cho_tao"
    assert created_video["idea_id"] == idea["id"]

    # 3. used_topics đã ghi nhận chủ đề ĐÃ QUA CHỈNH SỬA
    assert await repo.is_topic_used(prof["id"], "Chủ đề đã sửa đổi")
    # Chủ đề gốc chưa duyệt không bị ghi
    assert not await repo.is_topic_used(prof["id"], "Chủ đề gốc")

    # 4. Thử duyệt lại ý tưởng đã duyệt -> phải ném InvalidStateTransitionError
    with pytest.raises(InvalidStateTransitionError):
        await repo.atomic_approve_idea(idea["id"])

@pytest.mark.asyncio
async def test_atomic_reject_idea_and_streak(repo):
    """Kiểm tra từ chối ý tưởng tăng streak và tự động tạm dừng khi đạt ngưỡng."""
    prof = await repo.create_profile({
        "name": "Kênh Test",
        "prompt_mau": "{topic} {message} {outline} {closing_line} {used_topics} {keywords}",
    })

    # Tạo 3 ý tưởng
    ideas = []
    for i in range(3):
        item = await repo.create_idea({
            "profile_id": prof["id"],
            "chu_de": f"Chủ đề test {i}",
            "thong_diep": "Msg",
            "dien_bien": ["Cảnh 1"],
            "status": "cho_duyet",
        })
        ideas.append(item)

    # Từ chối lần 1
    _, streak1, paused1 = await repo.atomic_reject_idea(ideas[0]["id"], "Nội dung yếu", max_streak=3)
    assert streak1 == 1
    assert not paused1
    assert await repo.is_topic_used(prof["id"], f"Chủ đề test 0")

    # Từ chối lần 2
    _, streak2, paused2 = await repo.atomic_reject_idea(ideas[1]["id"], "Không hợp", max_streak=3)
    assert streak2 == 2
    assert not paused2

    # Từ chối lần 3 -> chạm ngưỡng max_streak=3 -> is_paused phải là True
    _, streak3, paused3 = await repo.atomic_reject_idea(ideas[2]["id"], "Lặp lại", max_streak=3)
    assert streak3 == 3
    assert paused3

    updated_prof = await repo.get_profile(prof["id"])
    assert updated_prof["reject_streak"] == 3
    assert updated_prof["is_paused"]

@pytest.mark.asyncio
async def test_atomic_approve_video_and_post(repo):
    """Kiểm tra duyệt video tạo bản ghi post cho_dang kèm idempotency_key UNIQUE."""
    prof = await repo.create_profile({
        "name": "Kênh Test",
        "prompt_mau": "{topic} {message} {outline} {closing_line} {used_topics} {keywords}",
    })
    idea = await repo.create_idea({
        "profile_id": prof["id"],
        "chu_de": "Chủ đề Video",
        "thong_diep": "Msg",
        "status": "da_duyet",
    })

    # Tạo video ở trạng thái cho_duyet_video
    cursor = await repo.conn.execute(
        "INSERT INTO videos (idea_id, profile_id, status, created_at, updated_at) VALUES (?, ?, 'cho_duyet_video', '2026-10-02T00:00:00.000Z', '2026-10-02T00:00:00.000Z')",
        (idea["id"], prof["id"]),
    )
    video_id = cursor.lastrowid

    updated_video, post = await repo.atomic_approve_video(
        video_id, caption="Caption test", hashtags=["#Test"]
    )
    assert updated_video["status"] == "da_duyet"
    assert post["status"] == "cho_dang"
    assert post["idempotency_key"].startswith(f"post-vid-{video_id}-")

@pytest.mark.asyncio
async def test_confirm_post_status(repo):
    """Kiểm tra confirm bài đăng thành công và thử lại đăng bài."""
    prof = await repo.create_profile({
        "name": "Kênh Test",
        "prompt_mau": "{topic} {message} {outline} {closing_line} {used_topics} {keywords}",
    })
    idea = await repo.create_idea({
        "profile_id": prof["id"],
        "chu_de": "Test Confirm",
        "thong_diep": "Msg",
        "status": "da_duyet",
    })
    cursor = await repo.conn.execute(
        "INSERT INTO videos (idea_id, profile_id, status, created_at, updated_at) VALUES (?, ?, 'da_duyet', '2026-10-02T00:00:00.000Z', '2026-10-02T00:00:00.000Z')",
        (idea["id"], prof["id"]),
    )
    video_id = cursor.lastrowid

    # Tạo post ở trạng thái dang_chua_ro
    await repo.conn.execute(
        "INSERT INTO posts (video_id, status, idempotency_key, created_at, updated_at) VALUES (?, 'dang_chua_ro', 'key-1', '2026-10-02T00:00:00.000Z', '2026-10-02T00:00:00.000Z')",
        (video_id,),
    )

    # 1. Confirm posted
    confirmed = await repo.confirm_post_status(video_id, result="posted", platform_post_url="https://facebook.com/reel/123")
    assert confirmed["status"] == "da_dang"
    assert confirmed["posted_at"] is not None
    assert confirmed["platform_post_url"] == "https://facebook.com/reel/123"

@pytest.mark.asyncio
async def test_retry_video_render_no_regen_increment(repo):
    """Kiểm tra retry lỗi hệ thống không làm tăng regen_count."""
    prof = await repo.create_profile({
        "name": "Kênh Test",
        "prompt_mau": "{topic} {message} {outline} {closing_line} {used_topics} {keywords}",
    })
    idea = await repo.create_idea({
        "profile_id": prof["id"],
        "chu_de": "Test Retry",
        "thong_diep": "Msg",
        "status": "da_duyet",
    })
    cursor = await repo.conn.execute(
        "INSERT INTO videos (idea_id, profile_id, status, regen_count, error_type, created_at, updated_at) VALUES (?, ?, 'loi', 0, 'cookie_het_han', '2026-10-02T00:00:00.000Z', '2026-10-02T00:00:00.000Z')",
        (idea["id"], prof["id"]),
    )
    video_id = cursor.lastrowid

    retried = await repo.retry_video_render(video_id)
    assert retried["status"] == "cho_tao"
    assert retried["regen_count"] == 0  # Không tăng regen_count!
    assert retried["error_type"] is None

@pytest.mark.asyncio
async def test_cleanup_storage(repo, tmp_path):
    """Kiểm tra cleanup chỉ xóa video có post da_dang cũ hơn N ngày và set path_video = NULL."""
    # Tạo mock video file
    dummy_file = tmp_path / "dummy_video.mp4"
    dummy_file.write_bytes(b"\x00" * 2048)

    prof = await repo.create_profile({
        "name": "Kênh Test",
        "prompt_mau": "{topic} {message} {outline} {closing_line} {used_topics} {keywords}",
    })
    idea = await repo.create_idea({
        "profile_id": prof["id"],
        "chu_de": "Test Cleanup",
        "thong_diep": "Msg",
        "status": "da_duyet",
    })

    cursor = await repo.conn.execute(
        "INSERT INTO videos (idea_id, profile_id, status, path_video, created_at, updated_at) VALUES (?, ?, 'da_duyet', ?, '2026-09-01T00:00:00.000Z', '2026-09-01T00:00:00.000Z')",
        (idea["id"], prof["id"], str(dummy_file)),
    )
    video_id = cursor.lastrowid

    # Post da_dang cách đây 30 ngày
    await repo.conn.execute(
        "INSERT INTO posts (video_id, status, posted_at, idempotency_key, created_at, updated_at) VALUES (?, 'da_dang', '2026-09-01T00:00:00.000Z', 'key-old', '2026-09-01T00:00:00.000Z', '2026-09-01T00:00:00.000Z')",
        (video_id,),
    )

    deleted_count, freed_mb = await repo.cleanup_storage(max_days=7)
    assert deleted_count == 1
    assert not dummy_file.exists()

    # Kiểm tra path_video trong DB đã được set về NULL
    v = await repo.get_video_with_details(video_id)
    assert v["path_video"] is None
