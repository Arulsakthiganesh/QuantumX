export interface User {
  id: number;
  username: string;
  full_name: string;
  email: string;
  role: 'admin' | 'clerk';
}

export interface Department {
  id: number;
  name: string;
  code: string;
  description?: string;
  sla_hours: number;
}

export interface DuplicateMatch {
  id: number;
  petition_id: number;
  matched_petition_id: number;
  matched_petition_code?: string;
  matched_petition_title?: string;
  matched_petition_location?: string;
  matched_petition_summary?: string;
  similarity_score: number;
  match_type: string;
  reason: string;
  status: 'pending_review' | 'confirmed' | 'rejected';
  reviewed_at?: string;
}

export interface Classification {
  detected_language: string;
  language_confidence: number;
  normalized_text?: string;
  translated_text?: string;
  predicted_department: string;
  department_confidence: number;
  predicted_urgency: 'HIGH' | 'MEDIUM' | 'LOW';
  urgency_confidence: number;
  urgency_explanation: string;
  summary: string;
  recommended_action: string;
  ai_mode: string;
  model_details?: Record<string, unknown>;
}

export interface StatusHistoryItem {
  id: number;
  old_status?: string;
  new_status: string;
  changed_by_user_id?: number;
  reason?: string;
  changed_at: string;
}

export interface ClerkRemark {
  id: number;
  user_id?: number;
  username?: string;
  action_type: string;
  remark: string;
  created_at: string;
}

export interface GroupedPetitionItem {
  id: number;
  petition_code: string;
  title: string;
  citizen_name?: string;
  original_language: string;
  location?: string;
  latitude?: number;
  longitude?: number;
  distance_meters?: number;
  submitted_at: string;
  status: string;
  urgency_level: 'HIGH' | 'MEDIUM' | 'LOW';
}

export interface PetitionListItem {
  id: number;
  petition_code: string;
  title: string;
  citizen_name?: string;
  description: string;
  original_language: string;
  translated_text?: string;
  location?: string;
  latitude?: number;
  longitude?: number;
  master_ticket_id?: number;
  total_count: number;
  submitted_at: string;
  status: string;
  urgency_level: 'HIGH' | 'MEDIUM' | 'LOW';
  duplicate_status: string;
  assigned_department_id?: number;
  assigned_department_name?: string;
  summary?: string;
  department_confidence?: number;
  ai_mode?: string;
  duplicate_count: number;
  grouped_petitions?: GroupedPetitionItem[];
}

export interface PetitionDetail extends PetitionListItem {
  source_filename?: string;
  is_synthetic: boolean;
  dataset_split: string;
  classification?: Classification;
  duplicate_matches: DuplicateMatch[];
  status_history: StatusHistoryItem[];
  remarks: ClerkRemark[];
}

export interface DashboardStats {
  kpis: {
    total_petitions: number;
    pending_petitions: number;
    resolved_petitions: number;
    high_priority_petitions: number;
    duplicates_detected: number;
  };
  department_distribution: { name: string; count: number }[];
  urgency_distribution: { name: string; count: number }[];
  daily_trends: { date: string; count: number }[];
  weekly_trends: { week: string; count: number }[];
  recent_activity: {
    id: number;
    petition_code: string;
    title: string;
    department: string;
    urgency: string;
    status: string;
    language: string;
    duplicate_status: string;
    submitted_at: string;
  }[];
  ai_status: {
    active_mode: string;
    is_fallback: boolean;
    embedding_backend: string;
    translation_backend: string;
    classifier_backend: string;
    is_trained: boolean;
    similarity_threshold: number;
  };
}

export interface EvaluationResult {
  id: number;
  run_at: string;
  ai_mode: string;
  dataset_size: number;
  department_accuracy: number;
  urgency_accuracy: number;
  precision_macro: number;
  recall_macro: number;
  f1_macro: number;
  duplicate_precision: number;
  duplicate_recall: number;
  metrics: {
    language_breakdown: {
      language: string;
      total: number;
      department_accuracy: number;
      urgency_accuracy: number;
    }[];
    duplicate_counts: { tp: number; fp: number; fn: number };
  };
  error_analysis: {
    department_errors: {
      petition_code: string;
      language: string;
      title: string;
      expected: string;
      predicted: string;
      confidence: number;
    }[];
    urgency_errors: {
      petition_code: string;
      language: string;
      title: string;
      expected: string;
      predicted: string;
      explanation: string;
    }[];
    missed_duplicates: {
      petition_code: string;
      language: string;
      title: string;
      location?: string;
      expected_group: string;
    }[];
    false_duplicates: {
      petition_code: string;
      language: string;
      title: string;
      matched_count: number;
      top_score: number;
    }[];
    language_failures: {
      petition_code: string;
      language: string;
      title: string;
      expected: string;
      predicted: string;
    }[];
  };
}
