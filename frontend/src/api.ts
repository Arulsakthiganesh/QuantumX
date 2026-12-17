import type {
  DashboardStats,
  Department,
  EvaluationResult,
  PetitionDetail,
  PetitionListItem,
  User,
} from './types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

function getToken(): string | null {
  return localStorage.getItem('triage_token');
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem('triage_token', token);
  else localStorage.removeItem('triage_token');
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  login: (username: string, password: string) =>
    request<{ access_token: string; user: User }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),

  me: () => request<{ authenticated: boolean; user: User | null }>('/api/auth/me'),

  getDashboardStats: () => request<DashboardStats>('/api/dashboard/stats'),

  getDepartments: () => request<Department[]>('/api/departments'),

  listPetitions: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '' && v !== 'All') {
        qs.set(k, String(v));
      }
    });
    return request<{ total: number; page: number; limit: number; items: PetitionListItem[] }>(
      `/api/petitions?${qs.toString()}`
    );
  },

  getPetition: (id: number) => request<PetitionDetail>(`/api/petitions/${id}`),

  submitPetitionJson: (payload: {
    title: string;
    citizen_name?: string;
    description: string;
    language?: string;
    location?: string;
  }) =>
    request<PetitionDetail>('/api/petitions', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  submitPetitionUpload: (formData: FormData) =>
    request<PetitionDetail>('/api/petitions/upload', {
      method: 'POST',
      body: formData,
    }),

  reanalyzePetition: (id: number, similarity_threshold?: number) =>
    request<PetitionDetail>(`/api/petitions/${id}/analyze`, {
      method: 'POST',
      body: JSON.stringify({ similarity_threshold }),
    }),

  updateStatus: (id: number, status: string, reason?: string) =>
    request<PetitionDetail>(`/api/petitions/${id}/status`, {
      method: 'PUT',
      body: JSON.stringify({ status, reason }),
    }),

  updateDepartment: (id: number, department_id: number, notes?: string) =>
    request<PetitionDetail>(`/api/petitions/${id}/department`, {
      method: 'PUT',
      body: JSON.stringify({ department_id, notes }),
    }),

  updateUrgency: (id: number, urgency_level: string, reason?: string) =>
    request<PetitionDetail>(`/api/petitions/${id}/urgency`, {
      method: 'PUT',
      body: JSON.stringify({ urgency_level, reason }),
    }),

  addRemark: (id: number, remark: string) =>
    request<PetitionDetail>(`/api/petitions/${id}/remarks`, {
      method: 'POST',
      body: JSON.stringify({ remark, action_type: 'remark' }),
    }),

  getDuplicates: (minSimilarity = 0, status = 'All') =>
    request<{
      total_matches: number;
      matches: {
        match_id: number;
        petition_id: number;
        petition_code: string;
        petition_title: string;
        petition_location?: string;
        petition_language: string;
        petition_summary: string;
        matched_petition_id: number;
        matched_petition_code: string;
        matched_petition_title: string;
        matched_petition_location?: string;
        matched_petition_summary: string;
        similarity_score: number;
        match_type: string;
        reason: string;
        status: 'pending_review' | 'confirmed' | 'rejected';
        department: string;
      }[];
      recurring_groups: {
        cluster_key: string;
        location: string;
        department: string;
        complaint_count: number;
        petition_codes: string[];
        common_summary: string;
      }[];
    }>(`/api/duplicates?min_similarity=${minSimilarity}&status=${encodeURIComponent(status)}`),

  reviewDuplicate: (matchId: number, status: 'confirmed' | 'rejected', notes?: string) =>
    request<{ id: number; status: string; petition_duplicate_status?: string }>(
      `/api/duplicates/${matchId}/review`,
      {
        method: 'PUT',
        body: JSON.stringify({ status, notes }),
      }
    ),

  getEvaluation: () => request<EvaluationResult>('/api/evaluation'),

  runEvaluation: () =>
    request<EvaluationResult>('/api/evaluation/run', { method: 'POST' }),
};
