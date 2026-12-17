"""
Real AI Model Evaluation Service
Evaluates trained models against the held-out 'eval' split of synthetic petitions.
Computes actual accuracy, precision, recall, F1, duplicate precision/recall,
language-wise breakdown, and concrete error analysis examples.
"""
from typing import Dict, Any, List
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sqlalchemy.orm import Session

from app.models import Petition, AIEvaluationResult
from app.services.ai_engine import ai_engine


def run_evaluation(db: Session) -> AIEvaluationResult:
    eval_petitions: List[Petition] = (
        db.query(Petition)
        .filter(Petition.dataset_split == "eval", Petition.ground_truth_department.isnot(None))
        .order_by(Petition.submitted_at.asc())
        .all()
    )
    train_petitions: List[Petition] = (
        db.query(Petition)
        .filter(Petition.dataset_split == "train")
        .all()
    )

    # Candidate pool for duplicate evaluation includes train + earlier eval petitions
    candidate_pool: List[Dict[str, Any]] = [
        {
            "id": p.id,
            "petition_code": p.petition_code,
            "location": p.location,
            "ground_truth_duplicate_group": p.ground_truth_duplicate_group,
            "text": f"{p.title}. {p.description} {p.translated_text or ''} {p.location or ''}".strip(),
        }
        for p in train_petitions
    ]

    y_dept_true, y_dept_pred = [], []
    y_urg_true, y_urg_pred = [], []
    langs = []

    dept_errors = []
    urg_errors = []
    missed_duplicates = []
    false_duplicates = []
    lang_stats: Dict[str, Dict[str, int]] = {}

    dup_tp = 0
    dup_fp = 0
    dup_fn = 0

    for p in eval_petitions:
        res = ai_engine.analyze_petition(
            title=p.title,
            description=p.description,
            language_hint=p.original_language,
            location=p.location,
            existing_candidates=candidate_pool,
        )

        gt_dept = p.ground_truth_department
        gt_urg = p.ground_truth_urgency
        pred_dept = res["predicted_department"]
        pred_urg = res["predicted_urgency"]
        lang = p.original_language

        y_dept_true.append(gt_dept)
        y_dept_pred.append(pred_dept)
        y_urg_true.append(gt_urg)
        y_urg_pred.append(pred_urg)
        langs.append(lang)

        if lang not in lang_stats:
            lang_stats[lang] = {"total": 0, "dept_correct": 0, "urg_correct": 0}
        lang_stats[lang]["total"] += 1
        if pred_dept == gt_dept:
            lang_stats[lang]["dept_correct"] += 1
        else:
            dept_errors.append({
                "petition_code": p.petition_code,
                "language": lang,
                "title": p.title,
                "expected": gt_dept,
                "predicted": pred_dept,
                "confidence": res["department_confidence"],
            })

        if pred_urg == gt_urg:
            lang_stats[lang]["urg_correct"] += 1
        else:
            urg_errors.append({
                "petition_code": p.petition_code,
                "language": lang,
                "title": p.title,
                "expected": gt_urg,
                "predicted": pred_urg,
                "explanation": res["urgency_explanation"],
            })

        # Evaluate duplicate detection against ground_truth_duplicate_group
        gt_group = p.ground_truth_duplicate_group
        true_match_ids = {
            c["id"]
            for c in candidate_pool
            if gt_group and c.get("ground_truth_duplicate_group") == gt_group
        }
        pred_match_ids = {m["matched_petition_id"] for m in res["duplicate_matches"]}

        if true_match_ids:
            if pred_match_ids & true_match_ids:
                dup_tp += 1
            else:
                dup_fn += 1
                missed_duplicates.append({
                    "petition_code": p.petition_code,
                    "language": lang,
                    "title": p.title,
                    "location": p.location,
                    "expected_group": gt_group,
                })
        else:
            if pred_match_ids:
                dup_fp += 1
                false_duplicates.append({
                    "petition_code": p.petition_code,
                    "language": lang,
                    "title": p.title,
                    "matched_count": len(pred_match_ids),
                    "top_score": res["duplicate_matches"][0]["similarity_score"],
                })

        candidate_pool.append({
            "id": p.id,
            "petition_code": p.petition_code,
            "location": p.location,
            "ground_truth_duplicate_group": p.ground_truth_duplicate_group,
            "text": f"{p.title}. {p.description} {res['translated_text'] or ''} {p.location or ''}".strip(),
        })

    dept_acc = float(accuracy_score(y_dept_true, y_dept_pred)) if y_dept_true else 0.0
    urg_acc = float(accuracy_score(y_urg_true, y_urg_pred)) if y_urg_true else 0.0
    prec, rec, f1, _ = (
        precision_recall_fscore_support(y_dept_true, y_dept_pred, average="macro", zero_division=0)
        if y_dept_true
        else (0.0, 0.0, 0.0, None)
    )

    dup_prec = (dup_tp / (dup_tp + dup_fp)) if (dup_tp + dup_fp) > 0 else 1.0
    dup_rec = (dup_tp / (dup_tp + dup_fn)) if (dup_tp + dup_fn) > 0 else 1.0

    lang_breakdown = [
        {
            "language": l,
            "total": s["total"],
            "department_accuracy": round(s["dept_correct"] / s["total"], 4),
            "urgency_accuracy": round(s["urg_correct"] / s["total"], 4),
        }
        for l, s in lang_stats.items()
    ]

    language_failures = [
        e for e in dept_errors if e["language"] != "English"
    ] + [
        e for e in urg_errors if e["language"] != "English"
    ]

    eval_row = AIEvaluationResult(
        ai_mode=ai_engine.get_active_mode_label(),
        dataset_size=len(eval_petitions),
        department_accuracy=round(dept_acc, 4),
        urgency_accuracy=round(urg_acc, 4),
        precision_macro=round(float(prec), 4),
        recall_macro=round(float(rec), 4),
        f1_macro=round(float(f1), 4),
        duplicate_precision=round(float(dup_prec), 4),
        duplicate_recall=round(float(dup_rec), 4),
        metrics_json={
            "language_breakdown": lang_breakdown,
            "duplicate_counts": {"tp": dup_tp, "fp": dup_fp, "fn": dup_fn},
        },
        error_analysis_json={
            "department_errors": dept_errors[:15],
            "urgency_errors": urg_errors[:15],
            "missed_duplicates": missed_duplicates[:15],
            "false_duplicates": false_duplicates[:15],
            "language_failures": language_failures[:15],
        },
    )
    db.add(eval_row)
    db.commit()
    db.refresh(eval_row)
    return eval_row
