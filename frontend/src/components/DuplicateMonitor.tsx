import React, { useEffect, useState } from 'react';
import { Copy, MapPin, Check, X, RefreshCw, AlertTriangle } from 'lucide-react';
import { api } from '../api';
import type { User } from '../types';

interface Props {
  user: User | null;
  onSelectPetition: (id: number) => void;
  onRequireLogin: () => void;
}

export default function DuplicateMonitor({ user, onSelectPetition, onRequireLogin }: Props) {
  const [data, setData] = useState<Awaited<ReturnType<typeof api.getDuplicates>> | null>(null);
  const [minSim, setMinSim] = useState(0.5);
  const [statusFilter, setStatusFilter] = useState('All');
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.getDuplicates(minSim, statusFilter);
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [minSim, statusFilter]);

  const handleReview = async (matchId: number, status: 'confirmed' | 'rejected') => {
    if (!user) {
      onRequireLogin();
      return;
    }
    try {
      await api.reviewDuplicate(matchId, status);
      setActionMsg(`Match #${matchId} marked as ${status}.`);
      load();
    } catch (e: unknown) {
      setActionMsg(e instanceof Error ? e.message : 'Action failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-[#143D2B]">Duplicate & Recurring Complaint Monitor</h2>
          <p className="text-sm text-[#4F6358]">
            Multilingual semantic similarity clusters. All citizen complaints remain preserved and accessible.
          </p>
        </div>
        <button
          onClick={load}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-white border border-[#D7E2DC] text-sm font-medium text-[#143D2B] hover:bg-[#E8F1EC] self-start"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {actionMsg && (
        <div className="p-3 rounded-lg bg-[#E8F1EC] border border-[#B7D6C5] text-xs font-medium text-[#143D2B]">
          {actionMsg}
        </div>
      )}

      {/* Controls */}
      <div className="bg-white rounded-xl border border-[#E2E8E4] p-4 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4 flex-1">
          <label className="text-xs font-semibold text-[#344A3E] whitespace-nowrap">
            Min Similarity Threshold: {(minSim * 100).toFixed(0)}%
          </label>
          <input
            type="range"
            min={0.4}
            max={0.95}
            step={0.05}
            value={minSim}
            onChange={(e) => setMinSim(parseFloat(e.target.value))}
            className="w-48 accent-[#143D2B]"
          />
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-[#344A3E]">Review Status:</span>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-[#D7E2DC] px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="All">All</option>
            <option value="pending_review">Pending Review</option>
            <option value="confirmed">Confirmed</option>
            <option value="rejected">Rejected</option>
          </select>
        </div>
      </div>

      {/* Recurring Issue Clusters */}
      {data && data.recurring_groups.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-sm font-bold uppercase tracking-wider text-[#5A6E63]">
            Widespread & Recurring Location Clusters
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {data.recurring_groups.slice(0, 6).map((g) => (
              <div
                key={g.cluster_key}
                className="bg-white rounded-xl border border-[#E2E8E4] p-4 shadow-xs space-y-2"
              >
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#143D2B]">
                    <MapPin className="w-3.5 h-3.5 text-[#C8A24B]" /> {g.location}
                  </span>
                  <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-purple-50 text-purple-900 border border-purple-200">
                    {g.complaint_count} complaints
                  </span>
                </div>
                <div className="text-xs font-medium text-[#4F6358]">{g.department}</div>
                <p className="text-xs text-[#14231C] line-clamp-2">{g.common_summary}</p>
                <div className="flex flex-wrap gap-1 pt-1">
                  {g.petition_codes.slice(0, 5).map((code) => (
                    <span
                      key={code}
                      className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-[#F7F6F2] border border-[#E2E8E4] text-[#344A3E]"
                    >
                      {code}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Duplicate Pairs Table */}
      <div className="bg-white rounded-xl border border-[#E2E8E4] shadow-xs overflow-hidden">
        <div className="px-5 py-3.5 border-b border-[#EDF2EF] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Copy className="w-4 h-4 text-[#143D2B]" />
            <h3 className="text-sm font-semibold text-[#143D2B]">
              Detected Duplicate & Similar Pairs ({data?.total_matches ?? 0})
            </h3>
          </div>
          {!user && (
            <span className="text-xs text-[#8A691B] flex items-center gap-1">
              <AlertTriangle className="w-3.5 h-3.5" /> Sign in as Clerk/Admin to confirm or reject
            </span>
          )}
        </div>

        <div className="divide-y divide-[#F2F5F3]">
          {!data || data.matches.length === 0 ? (
            <div className="p-8 text-center text-sm text-[#5A6E63]">
              No duplicate matches found at the selected similarity threshold.
            </div>
          ) : (
            data.matches.slice(0, 30).map((m) => (
              <div key={m.match_id} className="p-4 hover:bg-[#F7F6F2]/70 transition-colors">
                <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                  <div className="space-y-1.5 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="px-2 py-0.5 rounded bg-[#143D2B] text-white text-xs font-bold">
                        {(m.similarity_score * 100).toFixed(1)}% match
                      </span>
                      <span className="px-2 py-0.5 rounded bg-[#F9F2DF] text-[#8A691B] text-xs font-semibold uppercase">
                        {m.match_type.replace('_', ' ')}
                      </span>
                      <span className="text-xs text-[#5A6E63]">{m.department}</span>
                      <span className="text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                        {m.status.replace('_', ' ')}
                      </span>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
                      <button
                        onClick={() => onSelectPetition(m.petition_id)}
                        className="text-left p-2.5 rounded-lg bg-[#F7F6F2] border border-[#E2E8E4] hover:border-[#1B4D3E]"
                      >
                        <div className="font-mono text-[11px] font-bold text-[#143D2B]">
                          {m.petition_code} ({m.petition_language})
                        </div>
                        <div className="text-xs font-medium text-[#14231C] truncate">
                          {m.petition_title}
                        </div>
                      </button>

                      <button
                        onClick={() => onSelectPetition(m.matched_petition_id)}
                        className="text-left p-2.5 rounded-lg bg-[#F7F6F2] border border-[#E2E8E4] hover:border-[#1B4D3E]"
                      >
                        <div className="font-mono text-[11px] font-bold text-[#143D2B]">
                          Matches: {m.matched_petition_code}
                        </div>
                        <div className="text-xs font-medium text-[#14231C] truncate">
                          {m.matched_petition_title}
                        </div>
                      </button>
                    </div>
                    <div className="text-xs text-[#4F6358]">{m.reason}</div>
                  </div>

                  {user?.role === 'admin' && (
                    <div className="flex items-center gap-2 shrink-0">
                      <button
                        onClick={() => handleReview(m.match_id, 'confirmed')}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#143D2B] text-white text-xs font-semibold hover:bg-[#1B4D3E]"
                      >
                        <Check className="w-3.5 h-3.5" /> Confirm
                      </button>
                      <button
                        onClick={() => handleReview(m.match_id, 'rejected')}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-white border border-rose-200 text-rose-800 text-xs font-semibold hover:bg-rose-50"
                      >
                        <X className="w-3.5 h-3.5" /> Reject
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
