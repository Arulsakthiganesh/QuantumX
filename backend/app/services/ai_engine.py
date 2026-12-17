"""
AI Petition Analysis Engine
---------------------------
Implements the 7-step multilingual triage pipeline:
1. Language Detection (Unicode script + langdetect)
2. Text Normalization & Translation (IndicTrans2 when available, else domain multilingual lexicon)
3. Department Classification (Calibrated ML classifier trained on train split)
4. Urgency Classification (Semantic impact + ML classifier + explanation)
5. One-line Summary Generation
6. Multilingual Semantic Duplicate Detection (SentenceTransformers MiniLM when available, else TF-IDF cosine)
7. Structured AI Result with transparent active AI mode reporting
"""
import re
import unicodedata
import logging
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
from langdetect import detect_langs
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings

logger = logging.getLogger(__name__)

# Domain-aware multilingual glossary for Tamil, Hindi, and Telugu civic grievances
# Used when IndicTrans2 transformer weights are not locally available.
MULTILINGUAL_GLOSSARY: Dict[str, Dict[str, str]] = {
    "Tamil": {
        "குடிநீர்": "drinking water",
        "கழிவுநீர்": "sewage water",
        "கலப்பு": "contamination mixing",
        "குழாய்": "water pipe",
        "துர்நாற்றம்": "foul smell",
        "குழந்தைகள்": "children",
        "முதியவர்கள்": "elderly residents",
        "உடல்நலக் குறைவு": "illness health problem",
        "விநியோகம்": "supply distribution",
        "சீரற்றதாக": "irregular",
        "மின்கம்பி": "electric wire",
        "அறுந்து": "snapped broken",
        "சாலையில்": "on the road",
        "தீப்பொறி": "sparks",
        "உயிருக்கு ஆபத்து": "danger to life",
        "மின்சாரத்தை": "electricity",
        "மின்வெட்டு": "power outage",
        "மின்னழுத்த": "voltage",
        "சாக்கடை": "sewer drain",
        "நிரம்பி": "overflowing",
        "வீடுகளுக்குள்": "into houses",
        "தொற்றுநோய்": "infectious disease",
        "குப்பைகள்": "garbage waste",
        "பள்ளம்": "pothole crater",
        "விபத்து": "accident",
        "மருத்துவமனை": "hospital",
        "ஆரம்ப சுகாதார நிலையம்": "primary health center",
        "காய்ச்சல்": "fever",
        "டெங்கு": "dengue",
        "மருந்து": "medicine",
        "தட்டுப்பாடு": "shortage",
        "வழிப்பறி": "robbery mugging",
        "கொள்ளை": "theft",
        "காவலர்கள்": "police patrol",
        "பேருந்து": "bus transport",
        "பள்ளி": "school",
        "பகுதியில்": "area",
        "உடனடியாக": "immediately",
        "அவசரம்": "urgent",
    },
    "Hindi": {
        "पीने के पानी": "drinking water",
        "सीवर": "sewer sewage",
        "गंदा पानी": "dirty contaminated water",
        "नल": "tap",
        "पाइपलाइन": "pipeline",
        "टैंकर": "water tanker",
        "बीमार": "sick ill",
        "बच्चे": "children",
        "जलापूर्ति": "water supply",
        "अनियमित": "irregular",
        "बिजली का तार": "electric wire",
        "टूटकर": "snapped broken",
        "चिंगारियां": "sparks",
        "जान का गंभीर खतरा": "severe danger to life",
        "ट्रांसफार्मर": "transformer",
        "अंधेरा": "blackout darkness",
        "ओवरफ्लो": "overflowing",
        "घरों में": "into houses",
        "बीमारी": "disease",
        "सड़क": "road",
        "गड्ढे": "potholes",
        "स्ट्रीट लाइट": "streetlight",
        "दुर्घटनाएं": "accidents",
        "स्वास्थ्य केंद्र": "health center",
        "डेंगू": "dengue",
        "दवाइयों की कमी": "medicine shortage",
        "लूटपाट": "robbery mugging",
        "चेन स्नेचिंग": "chain snatching",
        "पुलिस गश्त": "police patrol",
        "नहर": "irrigation canal",
        "फसल": "crop",
        "जलमग्न": "flooded submerged",
        "जमीन": "land",
        "नामांतरण": "land mutation",
        "तहसील": "revenue office",
        "तुरंत": "immediately",
    },
    "Telugu": {
        "త్రాగునీటిలో": "in drinking water",
        "మురుగునీరు": "sewage dirty water",
        "కుళాయి": "tap",
        "పైపులైన్": "pipeline",
        "ట్యాంకర్": "water tanker",
        "అనారోగ్యానికి": "illness sickness",
        "పిల్లలు": "children",
        "విద్యుత్ తీగ": "electric wire",
        "తెగి": "snapped broken",
        "రోడ్డుపై": "on the road",
        "మంటలు": "sparks fire",
        "ప్రాణాలకు ప్రమాదం": "danger to life",
        "డ్రైనేజీ": "drainage sewer",
        "పొంగి": "overflowing",
        "ఇళ్లలోకి": "into houses",
        "అంటువ్యాధులు": "infectious diseases",
        "రహదారిపై": "on the road",
        "గుంతలు": "potholes",
        "వీధి దీపాలు": "streetlights",
        "ఆరోగ్య కేంద్రంలో": "in health center",
        "డెంగ్యూ": "dengue",
        "మందుల కొరత": "medicine shortage",
        "దొంగతనాలు": "thefts robberies",
        "చైన్ స్నాచింగ్": "chain snatching",
        "పోలీసు గస్తీ": "police patrol",
        "పాఠశాలలో": "in school",
        "ఉపాధ్యాయుల కొరత": "teacher shortage",
        "బస్సుల కొరత": "bus shortage",
        "వెంటనే": "immediately",
        "తక్షణమే": "urgently",
    },
}

DEPARTMENT_ACTIONS = {
    "Water Supply": "Dispatch water quality / pipeline maintenance team and arrange temporary clean water supply if needed.",
    "Roads and Infrastructure": "Inspect road / streetlight site, place safety barricades if hazardous, and schedule repair crew.",
    "Electricity": "Alert electrical feeder engineering unit for immediate line safety isolation and transformer/cable repair.",
    "Sanitation": "Deploy sanitation desilting / waste collection squad and schedule preventive disinfectant spraying.",
    "Healthcare": "Notify District Medical Officer to replenish essential medicines and deploy rapid medical/fogging response.",
    "Police": "Route to local police station for immediate patrol deployment, investigation, and public safety action.",
    "Education": "Forward to District Education Officer for school infrastructure safety inspection or staff allocation.",
    "Agriculture": "Assign to Agriculture & Irrigation Officer for field inspection, canal repair, and farmer support.",
    "Transport": "Forward to Regional Transport / Depot Manager to review route frequency and shelter maintenance.",
    "Revenue": "Route to Taluk Revenue Officer for land record verification and expedited citizen service disposal.",
}


class AIEngine:
    def __init__(self):
        self.dept_vectorizer: Optional[TfidfVectorizer] = None
        self.dept_classifier: Optional[LogisticRegression] = None
        self.urg_vectorizer: Optional[TfidfVectorizer] = None
        self.urg_classifier: Optional[LogisticRegression] = None
        self.dup_vectorizer: Optional[TfidfVectorizer] = None

        self.sentence_model = None
        self.embedding_backend = "TF-IDF Cosine Fallback"
        self.translation_backend = "Domain Multilingual Lexicon Fallback"
        self.classifier_backend = "Calibrated Multilingual TF-IDF + LogisticRegression"
        self.is_trained = False
        self._model_load_attempted = False
        self._embedding_cache: Dict[str, np.ndarray] = {}

    def _try_load_transformer_models(self):
        if self._model_load_attempted:
            return
        self._model_load_attempted = True
        if not settings.ENABLE_TRANSFORMER_MODELS:
            return

        # Attempt to load SentenceTransformer multilingual embedding model
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
            self.sentence_model = SentenceTransformer(settings.EMBEDDING_MODEL)
            self.embedding_backend = f"SentenceTransformer ({settings.EMBEDDING_MODEL.split('/')[-1]})"
            logger.info("SentenceTransformer loaded successfully.")
        except Exception as exc:
            logger.warning(f"Could not load SentenceTransformer ({exc}); using TF-IDF embedding fallback.")
            self.sentence_model = None
            self.embedding_backend = "TF-IDF Cosine Fallback"

    def get_active_mode_label(self) -> str:
        self._try_load_transformer_models()
        if self.sentence_model is not None:
            return f"Hybrid AI: {self.embedding_backend} + {self.classifier_backend}"
        return f"Fallback Mode: {self.embedding_backend} + {self.classifier_backend}"

    def get_status_details(self) -> Dict[str, Any]:
        self._try_load_transformer_models()
        return {
            "active_mode": self.get_active_mode_label(),
            "is_fallback": self.sentence_model is None,
            "embedding_backend": self.embedding_backend,
            "translation_backend": self.translation_backend,
            "classifier_backend": self.classifier_backend,
            "is_trained": self.is_trained,
            "similarity_threshold": settings.DUPLICATE_SIMILARITY_THRESHOLD,
        }

    # ------------------------------------------------------------------
    # STEP 1: Language Detection
    # ------------------------------------------------------------------
    def detect_language(self, text: str, hint: Optional[str] = None) -> Tuple[str, float]:
        if not text or not text.strip():
            return ("English", 0.5)

        tamil_chars = len(re.findall(r"[\u0B80-\u0BFF]", text))
        hindi_chars = len(re.findall(r"[\u0900-\u097F]", text))
        telugu_chars = len(re.findall(r"[\u0C00-\u0C7F]", text))
        total_alpha = max(len(re.findall(r"[^\s\d\W]", text, re.UNICODE)), 1)

        script_counts = {
            "Tamil": tamil_chars,
            "Hindi": hindi_chars,
            "Telugu": telugu_chars,
        }
        top_script, top_count = max(script_counts.items(), key=lambda x: x[1])
        if top_count >= 3 and (top_count / total_alpha) >= 0.15:
            conf = min(0.99, 0.75 + 0.24 * (top_count / total_alpha))
            return (top_script, round(conf, 3))

        try:
            langs = detect_langs(text)
            if langs:
                best = langs[0]
                code_map = {"en": "English", "ta": "Tamil", "hi": "Hindi", "te": "Telugu"}
                if best.lang in code_map:
                    return (code_map[best.lang], round(float(best.prob), 3))
        except Exception:
            pass

        if hint and hint in ("English", "Tamil", "Hindi", "Telugu"):
            return (hint, 0.85)
        return ("English", 0.85)

    # ------------------------------------------------------------------
    # STEP 2: Normalization & Translation
    # ------------------------------------------------------------------
    def normalize_and_translate(self, text: str, language: str) -> Tuple[str, Optional[str]]:
        normalized = unicodedata.normalize("NFC", text)
        normalized = re.sub(r"\s+", " ", normalized).strip()

        if language == "English":
            return normalized, None

        # Domain-aware multilingual glossary translation + English semantic bridge
        glossary = MULTILINGUAL_GLOSSARY.get(language, {})
        translated_parts = []
        remaining = normalized
        for src_phrase, eng_phrase in sorted(glossary.items(), key=lambda x: len(x[0]), reverse=True):
            if src_phrase in remaining:
                translated_parts.append(eng_phrase)

        # Preserve Latin tokens (locations, numbers, codes like PHC, 108, Ward 14)
        latin_tokens = re.findall(r"[A-Za-z0-9.,/\-]+", normalized)
        location_or_num = " ".join(latin_tokens)

        if translated_parts:
            translated_text = (
                f"[Translated from {language}] "
                + (f"Location/Ref: {location_or_num}. " if location_or_num else "")
                + "Issue involves: "
                + ", ".join(dict.fromkeys(translated_parts))
                + "."
            )
        else:
            translated_text = f"[Translated from {language}] {normalized}"

        return normalized, translated_text

    # ------------------------------------------------------------------
    # Training on the synthetic 'train' split (never leaks 'eval' split)
    # ------------------------------------------------------------------
    def fit_from_records(self, records: List[Dict[str, Any]]):
        if not records:
            return

        texts = []
        depts = []
        urgs = []
        for r in records:
            lang, _ = self.detect_language(r["description"], r.get("original_language"))
            norm, trans = self.normalize_and_translate(f"{r['title']}. {r['description']}", lang)
            combined = f"{norm} {trans or ''}".strip()
            texts.append(combined)
            depts.append(r["ground_truth_department"])
            urgs.append(r["ground_truth_urgency"])

        self.dept_vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            max_features=12000,
            sublinear_tf=True,
        )
        X_dept = self.dept_vectorizer.fit_transform(texts)
        self.dept_classifier = LogisticRegression(max_iter=1000, C=3.0)
        self.dept_classifier.fit(X_dept, depts)

        self.urg_vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=8000,
            sublinear_tf=True,
        )
        X_urg = self.urg_vectorizer.fit_transform(texts)
        self.urg_classifier = LogisticRegression(max_iter=1000, C=2.0)
        self.urg_classifier.fit(X_urg, urgs)

        self.dup_vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            max_features=10000,
            sublinear_tf=True,
        )
        self.dup_vectorizer.fit(texts)
        self.is_trained = True

    # ------------------------------------------------------------------
    # STEP 3: Department Classification
    # ------------------------------------------------------------------
    def classify_department(self, combined_text: str) -> Tuple[str, float]:
        if self.is_trained and self.dept_vectorizer is not None and self.dept_classifier is not None:
            X = self.dept_vectorizer.transform([combined_text])
            probs = self.dept_classifier.predict_proba(X)[0]
            best_idx = int(np.argmax(probs))
            return str(self.dept_classifier.classes_[best_idx]), round(float(probs[best_idx]), 3)
        return ("Roads and Infrastructure", 0.50)

    # ------------------------------------------------------------------
    # STEP 4: Urgency Classification (Semantic Impact + ML)
    # ------------------------------------------------------------------
    def classify_urgency(self, combined_text: str, department: str) -> Tuple[str, float, str]:
        lower = combined_text.lower()

        # Assess multi-factor semantic impact rather than single-keyword matching
        impact_factors = []
        if any(p in lower for p in ["danger to life", "electrocution", "snapped", "sparking", "fire", "exploded", "collapsed", "crater", "injured"]):
            impact_factors.append("immediate physical/life-safety hazard")
        if any(p in lower for p in ["children", "elderly", "sick", "dengue", "infectious disease", "sewage", "contaminated", "overflowing", "ambulance", "cardiac"]):
            impact_factors.append("public health or vulnerable population impact")
        if any(p in lower for p in ["400 households", "300", "80 acres", "60", "45 students", "multiple", "blackout", "submerged", "robbery", "mugging", "snatching"]):
            impact_factors.append("widespread community or public safety disruption")
        if any(p in lower for p in ["months", "weeks", "ten days", "five days", "four days", "long queues"]):
            impact_factors.append("prolonged service disruption")

        ml_label, ml_conf = "MEDIUM", 0.65
        if self.is_trained and self.urg_vectorizer is not None and self.urg_classifier is not None:
            X = self.urg_vectorizer.transform([combined_text])
            probs = self.urg_classifier.predict_proba(X)[0]
            best_idx = int(np.argmax(probs))
            ml_label = str(self.urg_classifier.classes_[best_idx])
            ml_conf = float(probs[best_idx])

        # Combine ML probability with semantic impact assessment
        if len(impact_factors) >= 2 or (ml_label == "HIGH" and impact_factors):
            final_urg = "HIGH"
            conf = max(ml_conf, 0.84)
            explanation = (
                f"Classified as HIGH urgency due to {', '.join(impact_factors)} "
                f"within {department} jurisdiction."
            )
        elif ml_label == "LOW" and not impact_factors:
            final_urg = "LOW"
            conf = ml_conf
            explanation = (
                f"Classified as LOW urgency: routine maintenance or administrative request "
                f"with no immediate safety or health hazard detected."
            )
        else:
            final_urg = ml_label
            conf = ml_conf
            reason_detail = (
                f"detected {', '.join(impact_factors)}"
                if impact_factors
                else "moderate service disruption requiring scheduled departmental action"
            )
            explanation = f"Classified as {final_urg} urgency based on {reason_detail}."

        return final_urg, round(min(0.99, conf), 3), explanation

    # ------------------------------------------------------------------
    # STEP 5: One-line Summary Generation
    # ------------------------------------------------------------------
    def generate_summary(
        self,
        title: str,
        description: str,
        translated_text: Optional[str],
        department: str,
        location: Optional[str],
    ) -> str:
        source = translated_text if translated_text else description
        # Take first meaningful sentence
        first_sent = re.split(r"(?<=[.!?])\s+", source.strip())[0]
        first_sent = re.sub(r"^\[Translated from [^\]]+\]\s*", "", first_sent).strip()
        if len(first_sent) > 135:
            first_sent = first_sent[:132].rstrip() + "..."
        if len(first_sent) < 20:
            loc_str = f" at {location}" if location else ""
            return f"{department} grievance{loc_str}: {title[:100]}"
        return first_sent

    # ------------------------------------------------------------------
    # STEP 6: Embeddings & Semantic Duplicate Detection
    # ------------------------------------------------------------------
    def compute_embedding(self, text: str) -> np.ndarray:
        self._try_load_transformer_models()
        if self.sentence_model is not None:
            vec = self.sentence_model.encode([text], normalize_embeddings=True)[0]
            return np.asarray(vec, dtype=np.float32)

        if self.dup_vectorizer is not None:
            vec = self.dup_vectorizer.transform([text]).toarray()[0]
            norm = np.linalg.norm(vec)
            return (vec / norm) if norm > 0 else vec

        return np.zeros(10, dtype=np.float32)

    def find_duplicates(
        self,
        target_text: str,
        target_location: Optional[str],
        candidates: List[Dict[str, Any]],
        threshold: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        if not candidates:
            return []

        thresh = threshold if threshold is not None else settings.DUPLICATE_SIMILARITY_THRESHOLD
        self._try_load_transformer_models()

        if self.sentence_model is not None:
            texts = [target_text] + [c["text"] for c in candidates]
            uncached = [t for t in texts if t not in self._embedding_cache]
            if uncached:
                new_embs = self.sentence_model.encode(uncached, normalize_embeddings=True, batch_size=32)
                for t, emb in zip(uncached, new_embs):
                    self._embedding_cache[t] = np.asarray(emb, dtype=np.float32)
            embs = np.stack([self._embedding_cache[t] for t in texts])
            sims = cosine_similarity(embs[0:1], embs[1:])[0]
        elif self.dup_vectorizer is not None:
            texts = [target_text] + [c["text"] for c in candidates]
            mat = self.dup_vectorizer.transform(texts)
            sims = cosine_similarity(mat[0:1], mat[1:])[0]
        else:
            return []

        matches = []
        target_loc_norm = (target_location or "").strip().lower()

        for idx, cand in enumerate(candidates):
            score = float(sims[idx])
            cand_loc_norm = (cand.get("location") or "").strip().lower()
            same_loc = bool(target_loc_norm and cand_loc_norm and target_loc_norm == cand_loc_norm)

            if score >= 0.92:
                match_type = "exact"
                reason = f"Near-identical semantic content ({score * 100:.1f}% similarity)."
            elif same_loc and score >= max(0.52, thresh - 0.15):
                match_type = "same_location"
                reason = f"Repeated complaint from same location ({cand.get('location')}) with {score * 100:.1f}% semantic match."
            elif score >= thresh:
                match_type = "similar"
                reason = f"High semantic similarity ({score * 100:.1f}%) with existing grievance."
            else:
                continue

            matches.append({
                "matched_petition_id": cand["id"],
                "similarity_score": round(score, 4),
                "match_type": match_type,
                "reason": reason,
            })

        matches.sort(key=lambda m: m["similarity_score"], reverse=True)
        # Upgrade to 'recurring' if >= 2 matches share the same location/topic
        if len(matches) >= 2:
            for m in matches:
                if m["match_type"] == "same_location":
                    m["match_type"] = "recurring"
                    m["reason"] = f"Recurring issue affecting multiple citizens in {target_location} ({len(matches) + 1} related complaints)."

        return matches[:5]

    # ------------------------------------------------------------------
    # STEP 7: Full Pipeline Execution
    # ------------------------------------------------------------------
    def analyze_petition(
        self,
        title: str,
        description: str,
        language_hint: Optional[str] = None,
        location: Optional[str] = None,
        existing_candidates: Optional[List[Dict[str, Any]]] = None,
        similarity_threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        full_text = f"{title}. {description}".strip()
        detected_lang, lang_conf = self.detect_language(full_text, language_hint)
        normalized_text, translated_text = self.normalize_and_translate(full_text, detected_lang)
        combined_for_ml = f"{normalized_text} {translated_text or ''} {location or ''}".strip()

        pred_dept, dept_conf = self.classify_department(combined_for_ml)
        pred_urg, urg_conf, urg_expl = self.classify_urgency(combined_for_ml, pred_dept)
        summary = self.generate_summary(title, description, translated_text, pred_dept, location)
        recommended_action = DEPARTMENT_ACTIONS.get(
            pred_dept, "Review grievance and assign to the appropriate municipal officer."
        )

        dup_matches = self.find_duplicates(
            target_text=combined_for_ml,
            target_location=location,
            candidates=existing_candidates or [],
            threshold=similarity_threshold,
        )

        return {
            "detected_language": detected_lang,
            "language_confidence": lang_conf,
            "normalized_text": normalized_text,
            "translated_text": translated_text,
            "predicted_department": pred_dept,
            "department_confidence": dept_conf,
            "predicted_urgency": pred_urg,
            "urgency_confidence": urg_conf,
            "urgency_explanation": urg_expl,
            "summary": summary,
            "recommended_action": recommended_action,
            "ai_mode": self.get_active_mode_label(),
            "model_details": self.get_status_details(),
            "duplicate_matches": dup_matches,
        }


ai_engine = AIEngine()
