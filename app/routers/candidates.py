import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.dependencies import verify_api_key
from app.models import Candidate, SeenListing
from app.schemas import AnalysisWrite, CandidateCreate, CandidateOut, CandidateUpdate

router = APIRouter(prefix="/candidates", tags=["candidates"], dependencies=[Depends(verify_api_key)])

DUPLICATE_DETAIL = "Candidate already exists for this listing"


async def _load(db: AsyncSession, candidate_id: uuid.UUID) -> Candidate:
    # Async sessions can't lazy-load the listing during serialization, so load it eagerly.
    result = await db.execute(
        select(Candidate).options(selectinload(Candidate.listing)).where(Candidate.id == candidate_id)
    )
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Not found")
    return obj


@router.post("", response_model=CandidateOut)
async def create_candidate(payload: CandidateCreate, db: AsyncSession = Depends(get_db)):
    if not await db.get(SeenListing, payload.seen_listing_id):
        raise HTTPException(status_code=404, detail="Seen listing not found")
    existing = await db.execute(select(Candidate.id).where(Candidate.seen_listing_id == payload.seen_listing_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=DUPLICATE_DETAIL)

    obj = Candidate(**payload.model_dump())
    db.add(obj)
    try:
        await db.commit()
    except IntegrityError:
        # Another scout promoted the same listing between the check and the insert.
        await db.rollback()
        raise HTTPException(status_code=409, detail=DUPLICATE_DETAIL)
    return await _load(db, obj.id)


@router.get("", response_model=list[CandidateOut])
async def list_candidates(
    status: str | None = None,
    property_type: str | None = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Candidate).options(selectinload(Candidate.listing))
    if status:
        stmt = stmt.where(Candidate.status == status)
    if property_type:
        stmt = stmt.where(Candidate.property_type == property_type)
    stmt = stmt.order_by(Candidate.created_at).limit(limit).offset(offset)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{candidate_id}", response_model=CandidateOut)
async def get_candidate(candidate_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await _load(db, candidate_id)


@router.put("/{candidate_id}/analysis", response_model=CandidateOut)
async def write_analysis(candidate_id: uuid.UUID, payload: AnalysisWrite, db: AsyncSession = Depends(get_db)):
    obj = await _load(db, candidate_id)
    now = datetime.utcnow()
    obj.analysis = payload.analysis
    obj.analysis_summary = payload.analysis_summary
    obj.analyst_name = payload.analyst_name
    obj.analysed_at = now
    obj.updated_at = now
    await db.commit()
    return await _load(db, candidate_id)


@router.patch("/{candidate_id}", response_model=CandidateOut)
async def update_candidate(candidate_id: uuid.UUID, payload: CandidateUpdate, db: AsyncSession = Depends(get_db)):
    obj = await _load(db, candidate_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    obj.updated_at = datetime.utcnow()
    await db.commit()
    return await _load(db, candidate_id)
