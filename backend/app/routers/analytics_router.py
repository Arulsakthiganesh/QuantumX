from datetime import datetime, timezone
from typing import Optional
from collections import defaultdict
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from app.database import get_db
from app.models import (
    Petition,
    Department,
    DuplicateMatch,
    AIEvaluationResult,
    ClerkRemark,
    User,
)
from app.schemas import DuplicateReviewRequest, DepartmentOut
from app.auth import require_clerk_or_admin, require_admin
from app.services.ai_engine import ai_engine
from app.services.evaluation import run_evaluation

router = APIRouter(prefix="/api", tags=["Analytics & Management"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    total_petitions = db.query(Petition).count()
    return {
        "status": "ok",
        "database": "connected",
        "total_petitions": total_petitions,
        "ai": ai_engine.get_status_details(),
    }


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk_or_admin),
):
    return db.query(Department).order_by(Department.id.asc()).all()


@router.get("/dashboard/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk_or_admin),
):
    total = db.query(Petition).count()
    pending = db.query(Petition).filter(Petition.status.in_(["Submitted", "Under Review", "Assigned", "In Progress"])).count()
    resolved = db.query(Petition).filter(Petition.status == "Resolved").count()
    high_priority = db.query(Petition).filter(Petition.urgency_level == "HIGH").count()
    duplicates_detected = db.query(Petition).filter(
        Petition.duplicate_status.in_(["Potential Duplicate", "Confirmed Duplicate", "Recurring Issue"])
    ).count()

    # Department distribution
    dept_rows = (
        db.query(Department.name, func.count(Petition.id))
        .outerjoin(Petition, Petition.assigned_department_id == Department.id)
        .group_by(Department.id)
        .all()
    )
    department_distribution = [{"name": name, "count": count} for name, count in dept_rows]

    # Urgency distribution
    urg_rows = (
        db.query(Petition.urgency_level, func.count(Petition.id))
        .group_by(Petition.urgency_level)
        .all()
    )
    urgency_distribution = [{"name": urg, "count": count} for urg, count in urg_rows]

    # Daily & Weekly trends from actual submitted_at timestamps
    all_petitions = db.query(Petition).order_by(Petition.submitted_at.asc()).all()
    daily_map = defaultdict(int)
    weekly_map = defaultdict(int)
    for p in all_petitions:
        dt = p.submitted_at
        daily_map[dt.strftime("%Y-%m-%d")] += 1
        iso_year, iso_week, _ = dt.isocalendar()
        weekly_map[f"{iso_year}-W{iso_week:02d}"] += 1

    daily_trends = [{"date": k, "count": v} for k, v in sorted(daily_map.items())[-14:]]
    weekly_trends = [{"week": k, "count": v} for k, v in sorted(weekly_map.items())[-8:]]

    # Recent activity
    recent = (
        db.query(Petition)
        .options(joinedload(Petition.assigned_department), joinedload(Petition.classification))
        .order_by(Petition.submitted_at.desc(), Petition.id.desc())
        .limit(8)
        .all()
    )
    recent_activity = [
        {
            "id": p.id,
            "petition_code": p.petition_code,
            "title": p.title,
            "department": p.assigned_department.name if p.assigned_department else "Unassigned",
            "urgency": p.urgency_level,
            "status": p.status,
            "language": p.original_language,
            "duplicate_status": p.duplicate_status,
            "submitted_at": p.submitted_at,
        }
        for p in recent
    ]

    return {
        "kpis": {
            "total_petitions": total,
            "pending_petitions": pending,
            "resolved_petitions": resolved,
            "high_priority_petitions": high_priority,
            "duplicates_detected": duplicates_detected,
        },
        "department_distribution": department_distribution,
        "urgency_distribution": urgency_distribution,
        "daily_trends": daily_trends,
        "weekly_trends": weekly_trends,
        "recent_activity": recent_activity,
        "ai_status": ai_engine.get_status_details(),
    }


@router.get("/analytics")
def get_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk_or_admin),
):
    stats = get_dashboard_stats(db)

    lang_rows = (
        db.query(Petition.original_language, func.count(Petition.id))
        .group_by(Petition.original_language)
        .all()
    )
    status_rows = (
        db.query(Petition.status, func.count(Petition.id))
        .group_by(Petition.status)
        .all()
    )
    loc_rows = (
        db.query(Petition.location, func.count(Petition.id))
        .filter(Petition.location.isnot(None))
        .group_by(Petition.location)
        .order_by(func.count(Petition.id).desc())
        .limit(10)
        .all()
    )

    stats["language_distribution"] = [{"name": l, "count": c} for l, c in lang_rows]
    stats["status_distribution"] = [{"name": s, "count": c} for s, c in status_rows]
    stats["top_locations"] = [{"location": loc, "count": c} for loc, c in loc_rows]
    return stats


@router.get("/duplicates")
def get_duplicates(
    min_similarity: float = Query(default=0.0, ge=0.0, le=1.0),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk_or_admin),
):
    query = (
        db.query(DuplicateMatch)
        .options(
            joinedload(DuplicateMatch.petition).joinedload(Petition.classification),
            joinedload(DuplicateMatch.petition).joinedload(Petition.assigned_department),
            joinedload(DuplicateMatch.matched_petition).joinedload(Petition.classification),
        )
        .filter(DuplicateMatch.similarity_score >= min_similarity)
    )
    if status_filter and status_filter != "All":
        query = query.filter(DuplicateMatch.status == status_filter)

    matches = query.order_by(DuplicateMatch.similarity_score.desc()).all()

    items = []
    recurring_clusters = defaultdict(lambda: {"location": None, "department": None, "petitions": set(), "summaries": []})

    for m in matches:
        p = m.petition
        mp = m.matched_petition
        if not p or not mp:
            continue
        items.append({
            "match_id": m.id,
            "petition_id": p.id,
            "petition_code": p.petition_code,
            "petition_title": p.title,
            "petition_location": p.location,
            "petition_language": p.original_language,
            "petition_summary": p.classification.summary if p.classification else p.title,
            "matched_petition_id": mp.id,
            "matched_petition_code": mp.petition_code,
            "matched_petition_title": mp.title,
            "matched_petition_location": mp.location,
            "matched_petition_summary": mp.classification.summary if mp.classification else mp.title,
            "similarity_score": m.similarity_score,
            "match_type": m.match_type,
            "reason": m.reason,
            "status": m.status,
            "department": p.assigned_department.name if p.assigned_department else "Unassigned",
        })

        cluster_key = f"{p.location or 'Unknown'}::{p.assigned_department.name if p.assigned_department else 'General'}"
        recurring_clusters[cluster_key]["location"] = p.location or "Unspecified Location"
        recurring_clusters[cluster_key]["department"] = p.assigned_department.name if p.assigned_department else "General"
        recurring_clusters[cluster_key]["petitions"].add(p.petition_code)
        recurring_clusters[cluster_key]["petitions"].add(mp.petition_code)
        if p.classification and p.classification.summary:
            recurring_clusters[cluster_key]["summaries"].append(p.classification.summary)

    groups = [
        {
            "cluster_key": k,
            "location": v["location"],
            "department": v["department"],
            "complaint_count": len(v["petitions"]),
            "petition_codes": sorted(v["petitions"]),
            "common_summary": v["summaries"][0] if v["summaries"] else "Recurring civic complaint",
        }
        for k, v in recurring_clusters.items()
    ]
    groups.sort(key=lambda g: g["complaint_count"], reverse=True)

    return {
        "total_matches": len(items),
        "matches": items,
        "recurring_groups": groups[:20],
    }


@router.put("/duplicates/{match_id}/review")
def review_duplicate_match(
    match_id: int,
    payload: DuplicateReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if payload.status not in ("confirmed", "rejected"):
        raise HTTPException(status_code=400, detail="Status must be 'confirmed' or 'rejected'.")
    dm = db.query(DuplicateMatch).filter(DuplicateMatch.id == match_id).first()
    if not dm:
        raise HTTPException(status_code=404, detail="Duplicate match not found.")

    dm.status = payload.status
    dm.reviewed_by_user_id = current_user.id
    dm.reviewed_at = datetime.now(timezone.utc)

    p = db.query(Petition).filter(Petition.id == dm.petition_id).first()
    if p:
        if payload.status == "confirmed":
            p.duplicate_status = "Confirmed Duplicate"
        else:
            # Check if any other confirmed or pending matches remain
            other = (
                db.query(DuplicateMatch)
                .filter(
                    DuplicateMatch.petition_id == p.id,
                    DuplicateMatch.id != dm.id,
                    DuplicateMatch.status != "rejected",
                )
                .count()
            )
            if other == 0:
                p.duplicate_status = "Unique"

        db.add(
            ClerkRemark(
                petition_id=p.id,
                user_id=current_user.id,
                action_type="duplicate_review",
                remark=f"Duplicate match #{dm.id} marked as '{payload.status}'. {payload.notes or ''}".strip(),
            )
        )

    db.commit()
    return {"id": dm.id, "status": dm.status, "petition_duplicate_status": p.duplicate_status if p else None}


@router.get("/evaluation")
def get_latest_evaluation(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_clerk_or_admin),
):
    latest = db.query(AIEvaluationResult).order_by(AIEvaluationResult.id.desc()).first()
    if not latest:
        latest = run_evaluation(db)
    return {
        "id": latest.id,
        "run_at": latest.run_at,
        "ai_mode": latest.ai_mode,
        "dataset_size": latest.dataset_size,
        "department_accuracy": latest.department_accuracy,
        "urgency_accuracy": latest.urgency_accuracy,
        "precision_macro": latest.precision_macro,
        "recall_macro": latest.recall_macro,
        "f1_macro": latest.f1_macro,
        "duplicate_precision": latest.duplicate_precision,
        "duplicate_recall": latest.duplicate_recall,
        "metrics": latest.metrics_json,
        "error_analysis": latest.error_analysis_json,
    }


@router.post("/evaluation/run")
def trigger_evaluation(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    latest = run_evaluation(db)
    return {
        "id": latest.id,
        "run_at": latest.run_at,
        "ai_mode": latest.ai_mode,
        "dataset_size": latest.dataset_size,
        "department_accuracy": latest.department_accuracy,
        "urgency_accuracy": latest.urgency_accuracy,
        "precision_macro": latest.precision_macro,
        "recall_macro": latest.recall_macro,
        "f1_macro": latest.f1_macro,
        "duplicate_precision": latest.duplicate_precision,
        "duplicate_recall": latest.duplicate_recall,
        "metrics": latest.metrics_json,
        "error_analysis": latest.error_analysis_json,
    }
