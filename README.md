# Petition Triage Engine for Citizen Grievances

**HackNorth Polar Edition — Problem Statement 1.3**

An AI-powered multilingual citizen grievance intake, classification, duplicate detection, and departmental routing platform built with **React + Vite + TypeScript + Tailwind CSS** and **Python FastAPI + SQLAlchemy + Scikit-Learn / SentenceTransformers**.

## Features & Modules

1. **Admin Dashboard**: Real-time KPIs (total, pending, resolved, high-priority, duplicates), department & urgency distributions, daily/weekly trends, and recent petition activity.
2. **Citizen Petition Submission**: Multilingual form (English, Tamil, Hindi, Telugu), TXT/PDF/DOCX document upload, synthetic demo samples, and instant 7-step AI triage output.
3. **AI Petition Analysis Engine**:
   - Language detection (Unicode script + `langdetect`)
   - Text normalization & English translation bridge
   - Department classification (10 departments including Water Supply, Roads & Infrastructure, Electricity, Sanitation, Healthcare, Police, Education, Agriculture, Transport, Revenue)
   - Semantic impact + ML urgency classification (`HIGH`, `MEDIUM`, `LOW`) with explanation
   - One-line summary generation
   - Multilingual semantic duplicate detection with configurable threshold
   - Transparent active AI mode badge (SentenceTransformer MiniLM when available, or calibrated TF-IDF fallback)
4. **Petition Management**: Search by ID/keyword, filter by department, urgency, status, language, and date.
5. **Duplicate Complaint Monitoring**: Recurring location clusters, similarity scores, and human review (`Confirm` / `Reject`) without discarding any citizen petition.
6. **Clerk Review Panel**: Dedicated triage queue to override department/urgency, update lifecycle status, review duplicates, add internal remarks, and inspect full audit history.
7. **AI Model Evaluation**: Real metrics computed on a held-out synthetic test split (department accuracy, urgency accuracy, macro precision/recall/F1, duplicate precision/recall, language-wise breakdown, and error analysis).

## Demo Credentials (Synthetic)

- **Clerk**: `clerk` / `Clerk@123`
- **Admin**: `admin` / `Admin@123`

## Installation & Running Locally

### 1. Backend (FastAPI + SQLite)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

On first startup, the backend automatically:
- Creates the 9 SQLite tables (`petition_triage.db`)
- Seeds demo users and 10 government departments
- Generates & imports **240 reproducible synthetic petitions** (seed `42`, English/Tamil/Hindi/Telugu)
- Trains the AI classifiers on the `train` split and evaluates on the held-out `eval` split

### 2. Frontend (React + Vite + Tailwind CSS)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

## Environment Variables

See `.env.example` for backend and frontend configuration options, including switching `DATABASE_URL` to PostgreSQL.
