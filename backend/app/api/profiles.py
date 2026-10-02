from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from backend.app.db import Repository, get_repo
from backend.app.exceptions import EntityNotFoundError, InvalidStateTransitionError
from backend.app.schemas.profile import ProfileResponse, ProfileCreate, ProfileUpdate

router = APIRouter(tags=["profiles"])

@router.get("", response_model=List[ProfileResponse])
@router.get("/", response_model=List[ProfileResponse], include_in_schema=False)
async def list_profiles(repo: Repository = Depends(get_repo)):
    return await repo.list_profiles()

@router.get("/{id}", response_model=ProfileResponse)
async def get_profile(id: int, repo: Repository = Depends(get_repo)):
    profile = await repo.get_profile(id)
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Không tìm thấy hồ sơ kênh #{id}")
    return profile

@router.post("", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_profile(payload: ProfileCreate, repo: Repository = Depends(get_repo)):
    try:
        return await repo.create_profile(payload.model_dump())
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.put("/{id}", response_model=ProfileResponse)
async def update_profile(id: int, payload: ProfileUpdate, repo: Repository = Depends(get_repo)):
    try:
        update_data = payload.model_dump(exclude_unset=True)
        return await repo.update_profile(id, update_data)
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.delete("/{id}", status_code=status.HTTP_200_OK)
async def delete_profile(id: int, repo: Repository = Depends(get_repo)):
    try:
        await repo.delete_profile(id)
        return {"success": True, "message": f"Đã xóa hồ sơ kênh #{id}"}
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/{id}/duplicate", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def duplicate_profile(id: int, repo: Repository = Depends(get_repo)):
    try:
        return await repo.duplicate_profile(id)
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

@router.post("/{id}/resume", response_model=ProfileResponse)
async def resume_profile(id: int, repo: Repository = Depends(get_repo)):
    try:
        return await repo.resume_profile(id)
    except EntityNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
