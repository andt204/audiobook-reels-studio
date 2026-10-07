from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import Optional
from backend.app.db import Repository, get_repo
from backend.app.exceptions import EntityNotFoundError, InvalidStateTransitionError
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.idea import (
    IdeaResponse,
    IdeaCreate,
    IdeaUpdate,
    IdeaApproveRequest,
    IdeaRejectRequest,
    IdeaGenerateRequest,
)
from backend.app.services.gemini_client import gemini_client

router = APIRouter(tags=["ideas"])

@router.get("", response_model=PaginatedResponse[IdeaResponse])
@router.get("/", response_model=PaginatedResponse[IdeaResponse], include_in_schema=False)
async def list_ideas(
    profile_id: Optional[int] = Query(None, description="Lọc theo ID hồ sơ kênh"),
    status: str = Query("cho_duyet", description="Trạng thái kịch bản (cho_duyet, da_duyet, tu_choi)"),
    page: int = Query(1, ge=1, description="Số trang hiện tại"),
    page_size: int = Query(20, ge=1, le=100, description="Số mục trên mỗi trang"),
    repo: Repository = Depends(get_repo),
):
    items, total = await repo.list_ideas(profile_id=profile_id, status=status, page=page, page_size=page_size)
    return PaginatedResponse[IdeaResponse](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )

@router.get("/{id}", response_model=IdeaResponse)
async def get_idea(id: int, repo: Repository = Depends(get_repo)):
    idea = await repo.get_idea(id)
    if not idea:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Không tìm thấy ý tưởng #{id}")
    return idea

@router.post("", response_model=IdeaResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=IdeaResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_idea(payload: IdeaCreate, repo: Repository = Depends(get_repo)):
    try:
        return await repo.create_idea(payload.model_dump())
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.put("/{id}", response_model=IdeaResponse)
async def update_idea(id: int, payload: IdeaUpdate, repo: Repository = Depends(get_repo)):
    try:
        update_data = payload.model_dump(exclude_unset=True)
        return await repo.update_idea(id, update_data)
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/{id}/approve", status_code=status.HTTP_200_OK)
async def approve_idea(id: int, payload: Optional[IdeaApproveRequest] = None, repo: Repository = Depends(get_repo)):
    try:
        edits = payload.edits if payload else None
        idea, video = await repo.atomic_approve_idea(id, edits)
        return {
            "success": True,
            "message": "Đã duyệt kịch bản thành công và chuyển sang hàng đợi tạo video",
            "idea": idea,
            "video_id": video["id"],
        }
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/{id}/reject", status_code=status.HTTP_200_OK)
async def reject_idea(id: int, payload: Optional[IdeaRejectRequest] = None, repo: Repository = Depends(get_repo)):
    try:
        reason = payload.reason if payload else ""
        idea, streak, is_paused = await repo.atomic_reject_idea(id, reason)
        return {
            "success": True,
            "message": "Đã từ chối kịch bản",
            "idea": idea,
            "reject_streak": streak,
            "is_paused": is_paused,
        }
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_idea(payload: Optional[IdeaGenerateRequest] = None, repo: Repository = Depends(get_repo)):
    """Sinh kịch bản video Reels mới bằng Google Gemini AI theo hồ sơ kênh."""
    target_profile_id = payload.profile_id if payload else None
    
    if target_profile_id:
        profile = await repo.get_profile(target_profile_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Không tìm thấy hồ sơ kênh #{target_profile_id}",
            )
    else:
        profiles = await repo.list_profiles()
        active = [p for p in profiles if p.get("active", 1) and not p.get("is_paused", 0)]
        if not active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không có hồ sơ kênh nào đang hoạt động và sẵn sàng sinh kịch bản",
            )
        profile = active[0]

    if profile.get("is_paused"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Hồ sơ '{profile['name']}' đang tạm dừng tự sinh do từ chối liên tiếp. Vui lòng mở lại trong Hồ sơ kênh.",
        )

    # Lấy danh sách các chủ đề đã thực hiện để chống trùng lặp
    used_topics = await repo.list_recent_topics(profile["id"], limit=50)
    rejection_feedback = await repo.list_recent_rejection_feedback(profile["id"])
    keywords = payload.keywords if payload else None

    try:
        idea_data = await gemini_client.generate_idea_summary(
            profile=profile,
            used_topics=used_topics,
            keywords=keywords,
            rejection_feedback=rejection_feedback,
        )

        new_idea = await repo.create_idea({
            "profile_id": profile["id"],
            "chu_de": idea_data["chu_de"],
            "the_loai": idea_data.get("the_loai", ""),
            "thong_diep": idea_data["thong_diep"],
            "dien_bien": idea_data["dien_bien"],
            "cau_chot": idea_data["cau_chot"],
            "sach_tham_khao": idea_data.get("sach_tham_khao", ""),
            "status": "cho_duyet",
        })

        await repo.log_event(
            ref_type="idea",
            ref_id=new_idea["id"],
            event_type="idea_generated",
            level="info",
            message=f"Gemini AI đã sinh thành công kịch bản #{new_idea['id']}: \"{new_idea['chu_de']}\" cho kênh \"{profile['name']}\"; đã đưa {len(rejection_feedback)} góp ý từ chối gần đây vào prompt.",
        )

        return {
            "status": "success",
            "message": f"Đã sinh kịch bản thành công: {new_idea['chu_de']}",
            "idea_id": new_idea["id"],
            "idea": new_idea,
            "profile_id": profile["id"],
        }
    except Exception as e:
        await repo.log_event(
            ref_type="profile",
            ref_id=profile["id"],
            event_type="gemini_error",
            level="error",
            message=f"Lỗi khi sinh kịch bản từ Gemini: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi khi tạo kịch bản từ Gemini AI: {str(e)}",
        )
