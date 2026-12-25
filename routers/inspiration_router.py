from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core.auth import AuthHandler
from dependencies import get_session
from repository.inspiration_repo import InspirationRepository
from schemas.inspiration_schemas import (
    InspirationCandidateOut,
    InspirationVoteCreate,
    InspirationWorkCreate,
    InspirationWorkListOut,
    InspirationWorkOut,
)


auth_handler = AuthHandler()
router = APIRouter(prefix="/inspiration", tags=["灵感投票所"])


async def build_work_out(
    repo: InspirationRepository,
    work_id: int,
    user_id: int,
) -> InspirationWorkOut:
    work = await repo.get_work(work_id)
    if not work:
        raise HTTPException(status_code=404, detail="作品不存在")

    vote_rows = await repo.get_candidate_vote_rows(work_id)
    my_vote = await repo.get_user_vote(work_id, user_id)
    candidates = [
        InspirationCandidateOut(
            id=candidate.id,
            name=candidate.name,
            reference=candidate.reference,
            moral=candidate.moral,
            vote_count=vote_count,
        )
        for candidate, vote_count in vote_rows
    ]

    return InspirationWorkOut(
        id=work.id,
        user_id=work.user_id,
        title=work.title,
        category=work.category,
        description=work.description,
        created_time=work.created_time,
        total_votes=sum(item.vote_count for item in candidates),
        my_vote_candidate_id=my_vote.candidate_id if my_vote else None,
        candidates=candidates,
    )


@router.post("/works", response_model=InspirationWorkOut)
async def create_inspiration_work(
    data: InspirationWorkCreate,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(auth_handler.auth_access_dependency),
):
    repo = InspirationRepository(session)
    work_id = await repo.create_work(int(user_id), data)
    return await build_work_out(repo, work_id, int(user_id))


@router.get("/works", response_model=InspirationWorkListOut)
async def list_inspiration_works(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(auth_handler.auth_access_dependency),
):
    repo = InspirationRepository(session)
    works = await repo.list_works(offset, limit)
    return {
        "works": [
            await build_work_out(repo, work.id, int(user_id))
            for work in works
        ]
    }


@router.get("/works/{work_id}", response_model=InspirationWorkOut)
async def get_inspiration_work(
    work_id: int,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(auth_handler.auth_access_dependency),
):
    repo = InspirationRepository(session)
    return await build_work_out(repo, work_id, int(user_id))


@router.post("/works/{work_id}/vote", response_model=InspirationWorkOut)
async def vote_inspiration_work(
    work_id: int,
    data: InspirationVoteCreate,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(auth_handler.auth_access_dependency),
):
    repo = InspirationRepository(session)

    if not await repo.get_work(work_id):
        raise HTTPException(status_code=404, detail="作品不存在")
    if not await repo.get_candidate(work_id, data.candidate_id):
        raise HTTPException(status_code=400, detail="候选名字不属于该作品")
    if await repo.get_user_vote(work_id, int(user_id)):
        raise HTTPException(status_code=409, detail="你已经给该作品投过票")

    try:
        await repo.vote(work_id, data.candidate_id, int(user_id))
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="你已经给该作品投过票") from exc

    return await build_work_out(repo, work_id, int(user_id))
