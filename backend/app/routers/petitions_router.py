from datetime import datetime, timezone
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_

from app.database import get_db
from app.models import (
    Petition,
    Department,
    PetitionClassification,
    DuplicateMatch,
    PetitionAssignment,
    StatusHistory,
    ClerkRemark,
    User,
)
from app.schemas import (
    PetitionCreate,
    PetitionListItem,
    GroupedPetitionItem,
    PetitionDetailOut,
    StatusUpdateRequest,
    DepartmentUpdateRequest,
    UrgencyUpdateRequest,
    RemarkCreateRequest,
    AnalyzeRequest,
    DuplicateMatchOut,
    ClerkRemarkOut,
)
from app.auth import require_clerk_or_admin, require_clerk, require_admin
from app.services.ai_engine import ai_engine
from app.services.file_parser import extract_text_from_upload
from app.services.geo_dedup import find_matching_master_ticket, haversine_distance_meters

router = APIRouter(prefix="/api/petitions", tags=["Petitions"])

VALID_STATUSES = {"Submitted", "Under Review", "Assigned", "In Progress", "Resolved", "Rejected"}
VALID_URGENCIES = {"HIGH", "MEDIUM", "LOW"}


def _build_candidate_pool(db: Session, exclude_id: Optional[int] = None) -> List[dict]:
    query = db.query(Petition)
    if exclude_id is not None:
        query = query.filter(Petition.id != exclude_id)
    rows = query.order_by(Petition.id.desc()).limit(300).all()
    return [
        {
            "id": p.id,
            "petition_code": p.petition_code,
            "location": p.location,
            "text": f"{p.title}. {p.description} {p.translated_text or ''} {p.location or ''}".strip(),
        }
        for p in rows
    ]


def _build_master_pool(db: Session, exclude_id: Optional[int] = None) -> List[dict]:
    query = db.query(Petition).filter(Petition.master_ticket_id.is_(None))
    if exclude_id is not None:
        query = query.filter(Petition.id != exclude_id)
    rows = query.order_by(Petition.id.desc()).limit(500).all()
    return [
        {
            "id": p.id,
            "petition_code": p.petition_code,
            "latitude": p.latitude,
            "longitude": p.longitude,
            "text": f"{p.title}. {p.description} {p.translated_text or ''}".strip(),
        }
        for p in rows
    ]


def _serialize_grouped(child: Petition, master: Petition) -> GroupedPetitionItem:
    dist = None
    if (
        child.latitude is not None
        and child.longitude is not None
        and master.latitude is not None
        and master.longitude is not None
    ):
        dist = round(
            haversine_distance_meters(master.latitude, master.longitude, child.latitude, child.longitude),
            1,
        )
    return GroupedPetitionItem(
        id=child.id,
        petition_code=child.petition_code,
        title=child.title,
        citizen_name=child.citizen_name,
        original_language=child.original_language,
        location=child.location,
        latitude=child.latitude,
        longitude=child.longitude,
        distance_meters=dist,
        submitted_at=child.submitted_at,
        status=child.status,
        urgency_level=child.urgency_level,
    )


def _serialize_list_item(p: Petition) -> PetitionListItem:
    children = [
        _serialize_grouped(c, p)
        for c in sorted(p.grouped_petitions or [], key=lambda x: x.submitted_at, reverse=True)
    ]
    return PetitionListItem(
        id=p.id,
        petition_code=p.petition_code,
        title=p.title,
        citizen_name=p.citizen_name,
        description=p.description,
        original_language=p.original_language,
        translated_text=p.translated_text,
        location=p.location,
        latitude=p.latitude,
        longitude=p.longitude,
        master_ticket_id=p.master_ticket_id,
        total_count=p.total_count or 1,
        submitted_at=p.submitted_at,
        status=p.status,
        urgency_level=p.urgency_level,
        duplicate_status=p.duplicate_status,
        assigned_department_id=p.assigned_department_id,
        assigned_department_name=p.assigned_department.name if p.assigned_department else None,
        summary=p.classification.summary if p.classification else None,
        department_confidence=p.classification.department_confidence if p.classification else None,
        ai_mode=p.classification.ai_mode if p.classification else None,
        duplicate_count=len(p.duplicate_matches) if p.duplicate_matches else 0,
        grouped_petitions=children,
    )


def _serialize_detail(p: Petition, db: Session) -> PetitionDetailOut:
    dup_outs: List[DuplicateMatchOut] = []
    for dm in p.duplicate_matches:
        matched = dm.matched_petition
        dup_outs.append(
            DuplicateMatchOut(
                id=dm.id,
                petition_id=dm.petition_id,
                matched_petition_id=dm.matched_petition_id,
                matched_petition_code=matched.petition_code if matched else None,
                matched_petition_title=matched.title if matched else None,
                matched_petition_location=matched.location if matched else None,
                matched_petition_summary=matched.classification.summary if (matched and matched.classification) else None,
                similarity_score=dm.similarity_score,
                match_type=dm.match_type,
                reason=dm.reason,
                status=dm.status,
                reviewed_at=dm.reviewed_at,
            )
        )

    remark_outs = [
        ClerkRemarkOut(
            id=r.id,
            user_id=r.user_id,
            username=r.user.username if r.user else "System",
            action_type=r.action_type,
            remark=r.remark,
            created_at=r.created_at,
        )
        for r in sorted(p.remarks, key=lambda x: x.created_at, reverse=True)
    ]

    base = _serialize_list_item(p).model_dump()
    return PetitionDetailOut(
        **base,
        source_filename=p.source_filename,
        is_synthetic=p.is_synthetic,
        dataset_split=p.dataset_split,
        classification=p.classification,
        duplicate_matches=dup_outs,
        status_history=sorted(p.status_history, key=lambda x: x.changed_at, reverse=True),
        remarks=remark_outs,
    )


def _create_and_analyze_petition(
    db: Session,
    title: str,
    description: str,
    citizen_name: Optional[str],
    language: Optional[str],
    location: Optional[str],
    submitted_at: Optional[datetime],
    source_filename: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> PetitionDetailOut:
    candidates = _build_candidate_pool(db)
    analysis = ai_engine.analyze_petition(
        title=title,
        description=description,
        language_hint=language,
        location=location,
        existing_candidates=candidates,
    )

    dept = db.query(Department).filter(Department.name == analysis["predicted_department"]).first()
    if not dept:
        dept = db.query(Department).first()

    total = db.query(Petition).count() + 1
    code = f"PET-2026-{total:04d}"
    while db.query(Petition).filter(Petition.petition_code == code).first():
        total += 1
        code = f"PET-2026-{total:04d}"

    dups = analysis["duplicate_matches"]
    if any(d["match_type"] == "recurring" for d in dups):
        dup_status = "Recurring Issue"
    elif dups:
        dup_status = "Potential Duplicate"
    else:
        dup_status = "Unique"

    # GPS (<= 100m) + Issue Similarity Master Ticket Clustering
    issue_text = f"{title}. {description} {analysis['translated_text'] or ''}".strip()
    master_candidates = _build_master_pool(db)
    geo_match = find_matching_master_ticket(
        issue_text=issue_text,
        latitude=latitude,
        longitude=longitude,
        master_candidates=master_candidates,
    )
    master_ticket_id = None
    if geo_match:
        master_ticket_id = geo_match["master_id"]
        master_obj = db.query(Petition).filter(Petition.id == master_ticket_id).first()
        if master_obj:
            master_obj.total_count = (master_obj.total_count or 1) + 1
            dup_status = "Confirmed Duplicate"

    now_dt = submitted_at or datetime.now(timezone.utc)
    petition = Petition(
        petition_code=code,
        title=title.strip(),
        citizen_name=citizen_name.strip() if citizen_name else None,
        description=description.strip(),
        original_language=analysis["detected_language"],
        translated_text=analysis["translated_text"],
        location=location.strip() if location else None,
        latitude=latitude,
        longitude=longitude,
        master_ticket_id=master_ticket_id,
        total_count=1,
        submitted_at=now_dt,
        status="Submitted",
        assigned_department_id=dept.id if dept else None,
        urgency_level=analysis["predicted_urgency"],
        duplicate_status=dup_status,
        source_filename=source_filename,
        is_synthetic=False,
        dataset_split="live",
    )
    db.add(petition)
    db.flush()

    clf = PetitionClassification(
        petition_id=petition.id,
        detected_language=analysis["detected_language"],
        language_confidence=analysis["language_confidence"],
        normalized_text=analysis["normalized_text"],
        translated_text=analysis["translated_text"],
        predicted_department=analysis["predicted_department"],
        department_confidence=analysis["department_confidence"],
        predicted_urgency=analysis["predicted_urgency"],
        urgency_confidence=analysis["urgency_confidence"],
        urgency_explanation=analysis["urgency_explanation"],
        summary=analysis["summary"],
        recommended_action=analysis["recommended_action"],
        ai_mode=analysis["ai_mode"],
        model_details=analysis["model_details"],
    )
    db.add(clf)

    for d in dups:
        db.add(
            DuplicateMatch(
                petition_id=petition.id,
                matched_petition_id=d["matched_petition_id"],
                similarity_score=d["similarity_score"],
                match_type=d["match_type"],
                reason=d["reason"],
                status="pending_review",
            )
        )
    if geo_match and not any(d["matched_petition_id"] == geo_match["master_id"] for d in dups):
        db.add(
            DuplicateMatch(
                petition_id=petition.id,
                matched_petition_id=geo_match["master_id"],
                similarity_score=geo_match["similarity_score"],
                match_type="same_location",
                reason=f"Grouped under Master Ticket {geo_match['petition_code']} ({geo_match['distance_meters']}m away, {geo_match['similarity_score']*100:.1f}% issue match).",
                status="confirmed",
            )
        )

    if dept:
        db.add(
            PetitionAssignment(
                petition_id=petition.id,
                department_id=dept.id,
                notes="Initial AI department routing",
            )
        )

    db.add(
        StatusHistory(
            petition_id=petition.id,
            old_status=None,
            new_status="Submitted",
            reason="Petition submitted and analyzed by AI Triage Engine",
        )
    )
    db.commit()

    petition = (
        db.query(Petition)
        .options(
            joinedload(Petition.assigned_department),
            joinedload(Petition.classification),
            joinedload(Petition.duplicate_matches).joinedload(DuplicateMatch.matched_petition),
            joinedload(Petition.status_history),
            joinedload(Petition.remarks).joinedload(ClerkRemark.user),
            joinedload(Petition.grouped_petitions),
        )
        .filter(Petition.id == petition.id)
        .first()
    )
    return _serialize_detail(petition, db)


@router.post("", response_model=PetitionDetailOut, status_code=status.HTTP_201_CREATED)
def create_petition(payload: PetitionCreate, db: Session = Depends(get_db)):
    return _create_and_analyze_petition(
        db=db,
        title=payload.title,
        description=payload.description,
        citizen_name=payload.citizen_name,
        language=payload.language,
        location=payload.location,
        submitted_at=payload.submitted_at,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )


@router.post("/upload", response_model=PetitionDetailOut, status_code=status.HTTP_201_CREATED)
async def upload_petition(
    title: str = Form(..., min_length=3, max_length=255),
    citizen_name: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    language: Optional[str] = Form(default="Auto"),
    location: Optional[str] = Form(default=None),
    latitude: Optional[float] = Form(default=None),
    longitude: Optional[float] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
):
    final_desc = (description or "").strip()
    source_name = None
    if file is not None and file.filename:
        extracted = await extract_text_from_upload(file)
        source_name = file.filename
        final_desc = f"{final_desc}\n\n{extracted}".strip() if final_desc else extracted

    if len(final_desc) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a petition description (at least 10 characters) or upload a valid TXT/PDF/DOCX file.",
        )

    return _create_and_analyze_petition(
        db=db,
        title=title,
        description=final_desc,
        citizen_name=citizen_name,
        language=language,
        location=location,
        submitted_at=None,
        source_filename=source_name,
        latitude=latitude,
        longitude=longitude,
    )


@router.get("")
def list_petitions(
    search: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    urgency: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    language: Optional[str] = Query(default=None),
    duplicate_status: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    masters_only: bool = Query(default=True),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk_or_admin),
):
    query = (
        db.query(Petition)
        .options(
            joinedload(Petition.assigned_department),
            joinedload(Petition.classification),
            joinedload(Petition.duplicate_matches),
            joinedload(Petition.grouped_petitions),
        )
    )
    if masters_only:
        query = query.filter(Petition.master_ticket_id.is_(None))

    if search:
        like_term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Petition.petition_code.ilike(like_term),
                Petition.title.ilike(like_term),
                Petition.description.ilike(like_term),
                Petition.location.ilike(like_term),
            )
        )
    if department and department != "All":
        query = query.join(Department, Petition.assigned_department_id == Department.id).filter(
            Department.name == department
        )
    if urgency and urgency != "All":
        query = query.filter(Petition.urgency_level == urgency)
    if status_filter and status_filter != "All":
        query = query.filter(Petition.status == status_filter)
    if language and language != "All":
        query = query.filter(Petition.original_language == language)
    if duplicate_status and duplicate_status != "All":
        query = query.filter(Petition.duplicate_status == duplicate_status)
    if date_from:
        try:
            dt_from = datetime.fromisoformat(date_from)
            query = query.filter(Petition.submitted_at >= dt_from)
        except ValueError:
            pass
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to)
            query = query.filter(Petition.submitted_at <= dt_to)
        except ValueError:
            pass

    total = query.count()
    items = (
        query.order_by(Petition.submitted_at.desc(), Petition.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": [_serialize_list_item(p) for p in items],
    }


@router.get("/{petition_id}", response_model=PetitionDetailOut)
def get_petition(
    petition_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk_or_admin),
):
    p = (
        db.query(Petition)
        .options(
            joinedload(Petition.assigned_department),
            joinedload(Petition.classification),
            joinedload(Petition.duplicate_matches).joinedload(DuplicateMatch.matched_petition),
            joinedload(Petition.status_history),
            joinedload(Petition.remarks).joinedload(ClerkRemark.user),
            joinedload(Petition.grouped_petitions),
        )
        .filter(Petition.id == petition_id)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Petition not found.")
    return _serialize_detail(p, db)


@router.post("/{petition_id}/analyze", response_model=PetitionDetailOut)
def reanalyze_petition(
    petition_id: int,
    payload: Optional[AnalyzeRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    p = db.query(Petition).filter(Petition.id == petition_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Petition not found.")

    threshold = payload.similarity_threshold if payload else None
    candidates = _build_candidate_pool(db, exclude_id=p.id)
    analysis = ai_engine.analyze_petition(
        title=p.title,
        description=p.description,
        language_hint=p.original_language,
        location=p.location,
        existing_candidates=candidates,
        similarity_threshold=threshold,
    )

    p.original_language = analysis["detected_language"]
    p.translated_text = analysis["translated_text"]
    p.urgency_level = analysis["predicted_urgency"]

    dept = db.query(Department).filter(Department.name == analysis["predicted_department"]).first()
    if dept:
        p.assigned_department_id = dept.id

    dups = analysis["duplicate_matches"]
    p.duplicate_status = (
        "Recurring Issue" if any(d["match_type"] == "recurring" for d in dups)
        else ("Potential Duplicate" if dups else "Unique")
    )

    if p.classification:
        db.delete(p.classification)
    db.query(DuplicateMatch).filter(DuplicateMatch.petition_id == p.id).delete()
    db.flush()

    db.add(
        PetitionClassification(
            petition_id=p.id,
            detected_language=analysis["detected_language"],
            language_confidence=analysis["language_confidence"],
            normalized_text=analysis["normalized_text"],
            translated_text=analysis["translated_text"],
            predicted_department=analysis["predicted_department"],
            department_confidence=analysis["department_confidence"],
            predicted_urgency=analysis["predicted_urgency"],
            urgency_confidence=analysis["urgency_confidence"],
            urgency_explanation=analysis["urgency_explanation"],
            summary=analysis["summary"],
            recommended_action=analysis["recommended_action"],
            ai_mode=analysis["ai_mode"],
            model_details=analysis["model_details"],
        )
    )
    for d in dups:
        db.add(
            DuplicateMatch(
                petition_id=p.id,
                matched_petition_id=d["matched_petition_id"],
                similarity_score=d["similarity_score"],
                match_type=d["match_type"],
                reason=d["reason"],
                status="pending_review",
            )
        )
    db.commit()
    return get_petition(petition_id, db)


@router.put("/{petition_id}/status", response_model=PetitionDetailOut)
def update_status(
    petition_id: int,
    payload: StatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk),
):
    if payload.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of {sorted(VALID_STATUSES)}")
    p = db.query(Petition).filter(Petition.id == petition_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Petition not found.")

    old_status = p.status
    p.status = payload.status
    db.add(
        StatusHistory(
            petition_id=p.id,
            old_status=old_status,
            new_status=payload.status,
            changed_by_user_id=current_user.id,
            reason=payload.reason or f"Updated by {current_user.username}",
        )
    )
    db.add(
        ClerkRemark(
            petition_id=p.id,
            user_id=current_user.id,
            action_type="status_change",
            remark=f"Status changed from '{old_status}' to '{payload.status}'. {payload.reason or ''}".strip(),
        )
    )
    db.commit()
    return get_petition(petition_id, db)


@router.put("/{petition_id}/department", response_model=PetitionDetailOut)
def update_department(
    petition_id: int,
    payload: DepartmentUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk_or_admin),
):
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Citizen petitions cannot be edited or modified by Admins or Clerks.",
    )


@router.put("/{petition_id}/urgency", response_model=PetitionDetailOut)
def update_urgency(
    petition_id: int,
    payload: UrgencyUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk_or_admin),
):
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Citizen petitions cannot be edited or modified by Admins or Clerks.",
    )


@router.post("/{petition_id}/remarks", response_model=PetitionDetailOut)
def add_remark(
    petition_id: int,
    payload: RemarkCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk_or_admin),
):
    p = db.query(Petition).filter(Petition.id == petition_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Petition not found.")
    db.add(
        ClerkRemark(
            petition_id=p.id,
            user_id=current_user.id,
            action_type=payload.action_type,
            remark=payload.remark.strip(),
        )
    )
    db.commit()
    return get_petition(petition_id, db)
