import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  MessageSquarePlus,
  History,
  Sparkles,
  Check,
  X,
  Lock,
} from 'lucide-react';
import { api } from '../api';
import type { Department, PetitionDetail, PetitionListItem, User } from '../types';
import { UrgencyBadge, StatusBadge, DuplicateBadge } from './Badge';

interface Props {
  departments: Department[];
  selectedPetitionId: number | null;
  onSelectPetition: (id: number) => void;
  user: User | null;
  onRequireLogin: () => void;
}

const STATUSES = ['Submitted', 'Under Review', 'Assigned', 'In Progress', 'Resolved', 'Rejected'];

export default function ClerkReviewPanel({
  departments,
  selectedPetitionId,
  onSelectPetition,
  user,
  onRequireLogin,
}: Props) {
  const [queue, setQueue] = useState<PetitionListItem[]>([]);
  const [detail, setDetail] = useState<PetitionDetail | null>(null);
  const [loadingQueue, setLoadingQueue] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const [deptId, setDeptId] = useState<number | ''>('');
  const [urgency, setUrgency] = useState<string>('MEDIUM');
  const [statusVal, setStatusVal] = useState<string>('Submitted');
  const [remarkText, setRemarkText] = useState('');
  const [feedback, setFeedback] = useState<{ type: 'ok' | 'err'; msg: string } | null>(null);

  const loadQueue = async () => {
    setLoadingQueue(true);
    try {
      const res = await api.listPetitions({ page: 1, limit: 30 });
      setQueue(res.items);
      if (!selectedPetitionId && res.items.length > 0) {
        onSelectPetition(res.items[0].id);
      }
    } finally {
      setLoadingQueue(false);
    }
  };

  const loadDetail = async (id: number) => {
    setLoadingDetail(true);
    setFeedback(null);
    try {
      const p = await api.getPetition(id);
      setDetail(p);
      setDeptId(p.assigned_department_id || '');
      setUrgency(p.urgency_level);
      setStatusVal(p.status);
    } finally {
      setLoadingDetail(false);
    }
  };

  useEffect(() => {
    loadQueue();
  }, []);

  useEffect(() => {
    if (selectedPetitionId) {
      loadDetail(selectedPetitionId);
    }
  }, [selectedPetitionId]);

  const guardAuth = () => {
    if (!user) {
      onRequireLogin();
      return false;
    }
    return true;
  };

  const handleSaveDepartment = async () => {
    if (!detail || !deptId || !guardAuth()) return;
    try {
      const updated = await api.updateDepartment(detail.id, Number(deptId), 'Clerk review routing');
      setDetail(updated);
      setFeedback({ type: 'ok', msg: 'Department assignment updated & logged.' });
      loadQueue();
    } catch (e: unknown) {
      setFeedback({ type: 'err', msg: e instanceof Error ? e.message : 'Update failed' });
    }
  };

  const handleSaveUrgency = async () => {
    if (!detail || !guardAuth()) return;
    try {
      const updated = await api.updateUrgency(detail.id, urgency, 'Manual clerk review override');
      setDetail(updated);
      setFeedback({ type: 'ok', msg: 'Urgency level updated & logged.' });
      loadQueue();
    } catch (e: unknown) {
      setFeedback({ type: 'err', msg: e instanceof Error ? e.message : 'Update failed' });
    }
  };

  const handleSaveStatus = async () => {
    if (!detail || !guardAuth()) return;
    try {
      const updated = await api.updateStatus(detail.id, statusVal, 'Clerk review workflow update');
      setDetail(updated);
      setFeedback({ type: 'ok', msg: `Status updated to ${statusVal}.` });
      loadQueue();
    } catch (e: unknown) {
      setFeedback({ type: 'err', msg: e instanceof Error ? e.message : 'Update failed' });
    }
  };

  const handleAddRemark = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail || !remarkText.trim() || !guardAuth()) return;
    try {
      const updated = await api.addRemark(detail.id, remarkText);
      setDetail(updated);
      setRemarkText('');
      setFeedback({ type: 'ok', msg: 'Internal remark saved to audit log.' });
    } catch (err: unknown) {
      setFeedback({ type: 'err', msg: err instanceof Error ? err.message : 'Failed to add remark' });
    }
  };

  const handleDuplicateDecision = async (matchId: number, decision: 'confirmed' | 'rejected') => {
    if (!detail || !guardAuth()) return;
    try {
      await api.reviewDuplicate(matchId, decision);
      await loadDetail(detail.id);
      setFeedback({ type: 'ok', msg: `Duplicate match ${decision}.` });
    } catch (err: unknown) {
      setFeedback({ type: 'err', msg: err instanceof Error ? err.message : 'Failed to review duplicate' });
    }
  };

  const handleReanalyze = async () => {
    if (!detail) return;
    try {
      const updated = await api.reanalyzePetition(detail.id);
      setDetail(updated);
      setDeptId(updated.assigned_department_id || '');
      setUrgency(updated.urgency_level);
      setFeedback({ type: 'ok', msg: 'AI pipeline re-executed.' });
    } catch (err: unknown) {
      setFeedback({ type: 'err', msg: err instanceof Error ? err.message : 'Re-analysis failed' });
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Left Queue */}
      <div className="lg:col-span-4 bg-white rounded-xl border border-[#E2E8E4] shadow-xs overflow-hidden flex flex-col max-h-[780px]">
        <div className="p-4 border-b border-[#EDF2EF] bg-[#F7F6F2]">
          <h3 className="text-sm font-bold text-[#143D2B]">Clerk Review Queue</h3>
          <p className="text-xs text-[#5A6E63]">Select a petition to verify AI triage & route</p>
        </div>
        <div className="divide-y divide-[#F2F5F3] overflow-y-auto flex-1">
          {loadingQueue ? (
            <div className="p-6 text-center text-xs text-[#5A6E63]">Loading queue...</div>
          ) : (
            queue.map((p) => {
              const active = detail?.id === p.id;
              return (
                <button
                  key={p.id}
                  onClick={() => onSelectPetition(p.id)}
                  className={`w-full text-left p-3.5 transition-colors ${
                    active ? 'bg-[#E8F1EC] border-l-4 border-[#143D2B]' : 'hover:bg-[#F7F6F2]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-bold text-[#143D2B]">
                      {p.petition_code}
                    </span>
                    <UrgencyBadge level={p.urgency_level} />
                  </div>
                  <div className="mt-1 text-xs font-semibold text-[#14231C] line-clamp-1">
                    {p.title}
                  </div>
                  <div className="mt-1 flex items-center justify-between text-[11px] text-[#5A6E63]">
                    <span>{p.assigned_department_name}</span>
                    <span>{p.status}</span>
                  </div>
                </button>
              );
            })
          )}
        </div>
      </div>

      {/* Right Detail & Controls */}
      <div className="lg:col-span-8 space-y-5">
        {!detail || loadingDetail ? (
          <div className="bg-white rounded-xl border border-[#E2E8E4] p-10 text-center text-sm text-[#5A6E63]">
            {loadingDetail ? 'Loading petition details...' : 'Select a petition from the queue.'}
          </div>
        ) : (
          <>
            {!user && (
              <div className="p-3.5 rounded-xl bg-[#F9F2DF] border border-[#E7D39C] flex items-center justify-between gap-3">
                <div className="flex items-center gap-2 text-xs text-[#6B5416] font-medium">
                  <Lock className="w-4 h-4 shrink-0" />
                  Read-only preview. Sign in as Clerk or Admin to override departments, urgency, or status.
                </div>
                <button
                  onClick={onRequireLogin}
                  className="px-3 py-1.5 rounded-lg bg-[#143D2B] text-white text-xs font-semibold shrink-0"
                >
                  Sign In
                </button>
              </div>
            )}

            {feedback && (
              <div
                className={`p-3 rounded-lg text-xs font-medium border ${
                  feedback.type === 'ok'
                    ? 'bg-[#E8F1EC] border-[#B7D6C5] text-[#143D2B]'
                    : 'bg-red-50 border-red-200 text-red-800'
                }`}
              >
                {feedback.msg}
              </div>
            )}

            {/* Petition Header & Original Text */}
            <div className="bg-white rounded-xl border border-[#E2E8E4] p-5 shadow-xs space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#EDF2EF] pb-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-[#E8F1EC] text-[#143D2B]">
                      {detail.petition_code}
                    </span>
                    <StatusBadge status={detail.status} />
                    <UrgencyBadge level={detail.urgency_level} />
                    <DuplicateBadge status={detail.duplicate_status} />
                  </div>
                  <h2 className="text-lg font-bold text-[#14231C] mt-2">{detail.title}</h2>
                  <div className="text-xs text-[#5A6E63] mt-0.5">
                    Language: <strong>{detail.original_language}</strong>
                    {detail.location && <> • Location: <strong>{detail.location}</strong></>}
                    {detail.citizen_name && <> • Citizen: <strong>{detail.citizen_name}</strong></>}
                  </div>
                </div>
                {user?.role === 'admin' && (
                  <button
                    onClick={handleReanalyze}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#D7E2DC] text-xs font-semibold text-[#143D2B] hover:bg-[#E8F1EC]"
                    title="Admin: Re-run AI pipeline to fix classification errors"
                  >
                    <Sparkles className="w-3.5 h-3.5" /> Re-run AI
                  </button>
                )}
              </div>

              <div>
                <div className="text-xs font-semibold uppercase text-[#5A6E63] mb-1">
                  Original Petition Text
                </div>
                <p className="text-sm text-[#14231C] bg-[#F7F6F2] p-3.5 rounded-lg border border-[#E2E8E4] whitespace-pre-wrap">
                  {detail.description}
                </p>
              </div>

              {detail.translated_text && (
                <div>
                  <div className="text-xs font-semibold uppercase text-[#5A6E63] mb-1">
                    Normalized English Translation
                  </div>
                  <p className="text-xs text-[#344A3E] bg-[#F3F8F5] p-3 rounded-lg border border-[#D4E4DC]">
                    {detail.translated_text}
                  </p>
                </div>
              )}

              {detail.classification && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
                  <div className="p-3 rounded-lg bg-[#F7F6F2] border border-[#E2E8E4]">
                    <div className="text-[11px] font-semibold uppercase text-[#5A6E63]">
                      AI One-Line Summary
                    </div>
                    <div className="text-xs font-medium text-[#14231C] mt-1">
                      {detail.classification.summary}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-[#F7F6F2] border border-[#E2E8E4]">
                    <div className="text-[11px] font-semibold uppercase text-[#5A6E63]">
                      AI Urgency Explanation ({(detail.classification.urgency_confidence * 100).toFixed(0)}%)
                    </div>
                    <div className="text-xs text-[#344A3E] mt-1">
                      {detail.classification.urgency_explanation}
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Clerk Override & Routing Controls */}
            <div className="bg-white rounded-xl border border-[#E2E8E4] p-5 shadow-xs space-y-4">
              <h3 className="text-sm font-bold text-[#143D2B]">
                Clerk Review & Departmental Routing
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-[#344A3E] mb-1">
                    Assigned Department
                  </label>
                  <div className="rounded-lg border border-[#E2E8E4] bg-[#F7F6F2] px-3 py-2 text-xs font-medium text-[#14231C]">
                    {detail.assigned_department_name || 'Unassigned'}
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-[#344A3E] mb-1">
                    Urgency Level
                  </label>
                  <div className="rounded-lg border border-[#E2E8E4] bg-[#F7F6F2] px-3 py-2 text-xs font-medium text-[#14231C]">
                    <UrgencyBadge level={detail.urgency_level} />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-[#344A3E] mb-1">
                    Workflow Status
                  </label>
                  {user?.role === 'clerk' ? (
                    <div className="flex gap-1.5">
                      <select
                        value={statusVal}
                        onChange={(e) => setStatusVal(e.target.value)}
                        className="flex-1 rounded-lg border border-[#D7E2DC] px-2.5 py-2 text-xs bg-white"
                      >
                        {STATUSES.map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>
                      <button
                        onClick={handleSaveStatus}
                        className="px-3 py-2 rounded-lg bg-[#143D2B] text-white text-xs font-semibold hover:bg-[#1B4D3E]"
                      >
                        Update
                      </button>
                    </div>
                  ) : (
                    <div className="rounded-lg border border-[#E2E8E4] bg-[#F7F6F2] px-3 py-2 text-xs flex items-center justify-between gap-2">
                      <StatusBadge status={detail.status} />
                      <span className="text-[11px] text-[#5A6E63]">Clerk-only action</span>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Duplicate Matches Review */}
            {detail.duplicate_matches.length > 0 && (
              <div className="bg-white rounded-xl border border-[#E2E8E4] p-5 shadow-xs space-y-3">
                <h3 className="text-sm font-bold text-[#143D2B]">
                  Duplicate Matches Requiring Human Review
                </h3>
                <div className="space-y-2">
                  {detail.duplicate_matches.map((m) => (
                    <div
                      key={m.id}
                      className="p-3 rounded-lg bg-[#F7F6F2] border border-[#E2E8E4] flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs"
                    >
                      <div>
                        <div className="font-semibold text-[#14231C]">
                          <span className="font-mono text-[#143D2B]">
                            {m.matched_petition_code}
                          </span>{' '}
                          — {m.matched_petition_title}
                        </div>
                        <div className="text-[#5A6E63] mt-0.5">
                          {(m.similarity_score * 100).toFixed(1)}% • {m.reason} •{' '}
                          <strong className="uppercase">{m.status.replace('_', ' ')}</strong>
                        </div>
                      </div>
                      {user?.role === 'admin' && (
                        <div className="flex items-center gap-1.5 shrink-0">
                          <button
                            onClick={() => handleDuplicateDecision(m.id, 'confirmed')}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-[#143D2B] text-white font-semibold"
                          >
                            <Check className="w-3 h-3" /> Confirm
                          </button>
                          <button
                            onClick={() => handleDuplicateDecision(m.id, 'rejected')}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-rose-200 bg-white text-rose-800 font-semibold"
                          >
                            <X className="w-3 h-3" /> Reject
                          </button>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Internal Remarks & Audit History */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="bg-white rounded-xl border border-[#E2E8E4] p-5 shadow-xs space-y-3">
                <div className="flex items-center gap-2">
                  <MessageSquarePlus className="w-4 h-4 text-[#143D2B]" />
                  <h3 className="text-sm font-bold text-[#143D2B]">Internal Remarks & Audit Log</h3>
                </div>
                <form onSubmit={handleAddRemark} className="flex gap-2">
                  <input
                    type="text"
                    value={remarkText}
                    onChange={(e) => setRemarkText(e.target.value)}
                    placeholder="Add verification note or field instruction..."
                    className="flex-1 rounded-lg border border-[#D7E2DC] px-3 py-1.5 text-xs"
                  />
                  <button
                    type="submit"
                    className="px-3 py-1.5 rounded-lg bg-[#143D2B] text-white text-xs font-semibold"
                  >
                    Add
                  </button>
                </form>
                <div className="space-y-2 max-h-48 overflow-y-auto">
                  {detail.remarks.length === 0 ? (
                    <div className="text-xs text-[#5A6E63]">No manual remarks recorded yet.</div>
                  ) : (
                    detail.remarks.map((r) => (
                      <div key={r.id} className="p-2.5 rounded-lg bg-[#F7F6F2] text-xs">
                        <div className="flex justify-between text-[11px] text-[#5A6E63]">
                          <span className="font-semibold text-[#143D2B]">{r.username || 'Clerk'}</span>
                          <span>{new Date(r.created_at).toLocaleString()}</span>
                        </div>
                        <div className="mt-1 text-[#14231C]">{r.remark}</div>
                      </div>
                    ))
                  )}
                </div>
              </div>

              <div className="bg-white rounded-xl border border-[#E2E8E4] p-5 shadow-xs space-y-3">
                <div className="flex items-center gap-2">
                  <History className="w-4 h-4 text-[#143D2B]" />
                  <h3 className="text-sm font-bold text-[#143D2B]">Status History</h3>
                </div>
                <div className="space-y-2 max-h-60 overflow-y-auto">
                  {detail.status_history.map((h) => (
                    <div key={h.id} className="p-2.5 rounded-lg bg-[#F7F6F2] text-xs flex items-start gap-2">
                      <CheckCircle2 className="w-3.5 h-3.5 text-[#1B4D3E] mt-0.5 shrink-0" />
                      <div>
                        <div className="font-semibold text-[#14231C]">
                          {h.old_status ? `${h.old_status} → ${h.new_status}` : h.new_status}
                        </div>
                        {h.reason && <div className="text-[#5A6E63]">{h.reason}</div>}
                        <div className="text-[10px] text-[#5A6E63] mt-0.5">
                          {new Date(h.changed_at).toLocaleString()}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
