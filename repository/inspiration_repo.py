from sqlalchemy import func, select
from sqlalchemy.ext.asyncio.session import AsyncSession

from models.inspiration import InspirationCandidate, InspirationVote, InspirationWork
from schemas.inspiration_schemas import InspirationWorkCreate


class InspirationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_work(self, user_id: int, data: InspirationWorkCreate) -> int:
        async with self.session.begin():
            work = InspirationWork(
                user_id=user_id,
                title=data.title,
                category=data.category,
                description=data.description,
            )
            self.session.add(work)
            await self.session.flush()

            for index, item in enumerate(data.candidates):
                self.session.add(
                    InspirationCandidate(
                        work_id=work.id,
                        name=item.name,
                        reference=item.reference,
                        moral=item.moral,
                        sort_order=index,
                    )
                )
        return work.id

    async def get_work(self, work_id: int) -> InspirationWork | None:
        return await self.session.scalar(
            select(InspirationWork).where(InspirationWork.id == work_id)
        )

    async def list_works(self, offset: int, limit: int) -> list[InspirationWork]:
        result = await self.session.scalars(
            select(InspirationWork)
            .order_by(InspirationWork.created_time.desc(), InspirationWork.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result)

    async def get_user_vote(self, work_id: int, user_id: int) -> InspirationVote | None:
        return await self.session.scalar(
            select(InspirationVote).where(
                InspirationVote.work_id == work_id,
                InspirationVote.user_id == user_id,
            )
        )

    async def get_candidate(self, work_id: int, candidate_id: int) -> InspirationCandidate | None:
        return await self.session.scalar(
            select(InspirationCandidate).where(
                InspirationCandidate.id == candidate_id,
                InspirationCandidate.work_id == work_id,
            )
        )

    async def vote(self, work_id: int, candidate_id: int, user_id: int) -> None:
        self.session.add(
            InspirationVote(
                work_id=work_id,
                candidate_id=candidate_id,
                user_id=user_id,
            )
        )
        await self.session.commit()

    async def get_candidate_vote_rows(self, work_id: int) -> list[tuple[InspirationCandidate, int]]:
        result = await self.session.execute(
            select(InspirationCandidate, func.count(InspirationVote.id).label("vote_count"))
            .outerjoin(
                InspirationVote,
                InspirationVote.candidate_id == InspirationCandidate.id,
            )
            .where(InspirationCandidate.work_id == work_id)
            .group_by(InspirationCandidate.id)
            .order_by(InspirationCandidate.sort_order.asc(), InspirationCandidate.id.asc())
        )
        return [(candidate, int(vote_count)) for candidate, vote_count in result.all()]
