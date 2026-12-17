import random
from datetime import timedelta
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import (
    User,
    Department,
    Petition,
    PetitionClassification,
    DuplicateMatch,
    PetitionAssignment,
    StatusHistory,
    AIEvaluationResult,
)
from app.data.generate_dataset import DEPARTMENTS_DATA, generate_synthetic_petitions, SEED
from app.services.ai_engine import ai_engine
from app.services.evaluation import run_evaluation
from app.services.geo_dedup import find_matching_master_ticket


def seed_and_initialize(db: Session):
    # 1. Seed Users
    if db.query(User).count() == 0:
        users = [
            User(
                username="admin",
                email="admin@gov-triage.demo",
                full_name="Dr. Meenakshi Sundaram (District Collectorate Admin)",
                hashed_password=hash_password("Admin@123"),
                role="admin",
            ),
            User(
                username="clerk",
                email="clerk@gov-triage.demo",
                full_name="Raghavan Iyer (Senior Grievance Clerk)",
                hashed_password=hash_password("Clerk@123"),
                role="clerk",
            ),
        ]
        db.add_all(users)
        db.commit()

    # 2. Seed Departments
    dept_map = {}
    if db.query(Department).count() == 0:
        for d in DEPARTMENTS_DATA:
            dept = Department(**d)
            db.add(dept)
        db.commit()

    for dept in db.query(Department).all():
        dept_map[dept.name] = dept

    # 3. Seed 240 Synthetic Petitions if DB is empty
    if db.query(Petition).count() == 0:
        records = generate_synthetic_petitions(240)
        train_records = [r for r in records if r["dataset_split"] == "train"]
        ai_engine.fit_from_records(train_records)

        rng = random.Random(SEED)
        candidate_pool = []
        master_pool = []
        master_obj_map = {}

        for idx, rec in enumerate(records, start=1):
            code = f"PET-2026-{idx:04d}"
            analysis = ai_engine.analyze_petition(
                title=rec["title"],
                description=rec["description"],
                language_hint=rec["original_language"],
                location=rec["location"],
                existing_candidates=candidate_pool,
            )

            pred_dept_name = analysis["predicted_department"]
            dept_obj = dept_map.get(pred_dept_name) or next(iter(dept_map.values()))

            # Assign realistic workflow statuses based on age
            age_days = (records[-1]["submitted_at"] - rec["submitted_at"]).days
            if age_days >= 18:
                status = rng.choices(["Resolved", "In Progress", "Rejected"], weights=[0.72, 0.2, 0.08])[0]
            elif age_days >= 8:
                status = rng.choices(["In Progress", "Assigned", "Resolved", "Under Review"], weights=[0.4, 0.3, 0.2, 0.1])[0]
            elif age_days >= 3:
                status = rng.choices(["Assigned", "Under Review", "In Progress"], weights=[0.45, 0.35, 0.2])[0]
            else:
                status = rng.choices(["Submitted", "Under Review", "Assigned"], weights=[0.5, 0.3, 0.2])[0]

            dups = analysis["duplicate_matches"]
            if any(d["match_type"] == "recurring" for d in dups):
                dup_status = "Recurring Issue"
            elif dups:
                dup_status = "Potential Duplicate"
            else:
                dup_status = "Unique"

            issue_text = f"{rec['title']}. {rec['description']} {analysis['translated_text'] or ''}".strip()
            geo_match = find_matching_master_ticket(
                issue_text=issue_text,
                latitude=rec.get("latitude"),
                longitude=rec.get("longitude"),
                master_candidates=master_pool,
            )

            master_ticket_id = None
            if geo_match:
                master_ticket_id = geo_match["master_id"]
                master_obj = master_obj_map[master_ticket_id]
                master_obj.total_count = (master_obj.total_count or 1) + 1
                dup_status = "Confirmed Duplicate"

            petition = Petition(
                petition_code=code,
                title=rec["title"],
                citizen_name=rec["citizen_name"],
                description=rec["description"],
                original_language=analysis["detected_language"],
                translated_text=analysis["translated_text"],
                location=rec["location"],
                latitude=rec.get("latitude"),
                longitude=rec.get("longitude"),
                master_ticket_id=master_ticket_id,
                total_count=1,
                submitted_at=rec["submitted_at"],
                status=status,
                assigned_department_id=dept_obj.id,
                urgency_level=analysis["predicted_urgency"],
                duplicate_status=dup_status,
                is_synthetic=True,
                dataset_split=rec["dataset_split"],
                ground_truth_department=rec["ground_truth_department"],
                ground_truth_urgency=rec["ground_truth_urgency"],
                ground_truth_duplicate_group=rec["ground_truth_duplicate_group"],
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
                dm = DuplicateMatch(
                    petition_id=petition.id,
                    matched_petition_id=d["matched_petition_id"],
                    similarity_score=d["similarity_score"],
                    match_type=d["match_type"],
                    reason=d["reason"],
                    status="pending_review",
                )
                db.add(dm)

            db.add(
                PetitionAssignment(
                    petition_id=petition.id,
                    department_id=dept_obj.id,
                    notes="Auto-routed by AI Triage Engine",
                    assigned_at=rec["submitted_at"],
                )
            )
            db.add(
                StatusHistory(
                    petition_id=petition.id,
                    old_status=None,
                    new_status="Submitted",
                    reason="Citizen petition received",
                    changed_at=rec["submitted_at"],
                )
            )
            if status != "Submitted":
                db.add(
                    StatusHistory(
                        petition_id=petition.id,
                        old_status="Submitted",
                        new_status=status,
                        reason="Automated triage & departmental workflow update",
                        changed_at=rec["submitted_at"] + timedelta(hours=4),
                    )
                )

            candidate_pool.append({
                "id": petition.id,
                "petition_code": petition.petition_code,
                "location": petition.location,
                "text": f"{petition.title}. {petition.description} {petition.translated_text or ''} {petition.location or ''}".strip(),
            })
            if master_ticket_id is None:
                master_obj_map[petition.id] = petition
                master_pool.append({
                    "id": petition.id,
                    "petition_code": petition.petition_code,
                    "latitude": petition.latitude,
                    "longitude": petition.longitude,
                    "text": issue_text,
                })

        db.commit()
    else:
        # Train AI engine from existing train split in DB
        train_rows = db.query(Petition).filter(Petition.dataset_split == "train").all()
        if train_rows:
            records = [
                {
                    "title": p.title,
                    "description": p.description,
                    "original_language": p.original_language,
                    "ground_truth_department": p.ground_truth_department or (p.assigned_department.name if p.assigned_department else "Roads and Infrastructure"),
                    "ground_truth_urgency": p.ground_truth_urgency or p.urgency_level,
                }
                for p in train_rows
            ]
            ai_engine.fit_from_records(records)

    # 4. Run initial evaluation if none exists
    if db.query(AIEvaluationResult).count() == 0:
        run_evaluation(db)
