import React, { useEffect, useState } from 'react';
import {
  Search,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  ChevronRight as ChevronRightIcon,
  Eye,
  MapPin,
  Layers,
} from 'lucide-react';
import { api } from '../api';
import type { Department, PetitionListItem } from '../types';
import { UrgencyBadge, StatusBadge } from './Badge';

interface Props {
  departments: Department[];
  onSelectPetition: (id: number) => void;
}

export default function PetitionManagement({ departments, onSelectPetition }: Props) {
  const [items, setItems] = useState<PetitionListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const limit = 15;

  const [search, setSearch] = useState('');
  const [department, setDepartment] = useState('All');
  const [urgency, setUrgency] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');
  const [language, setLanguage] = useState('All');
  const [dateFrom, setDateFrom] = useState('');
  const [loading, setLoading] = useState(true);
  const [expandedIds, setExpandedIds] = useState<Record<number, boolean>>({});

  const toggleExpand = (id: number, e: React.MouseEvent) => {
    e.stopPropagation();
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const load = async (targetPage = page) => {
    setLoading(true);
    try {
      const res = await api.listPetitions({
        search,
        department,
        urgency,
        status: statusFilter,
        language,
        date_from: dateFrom || undefined,
        page: targetPage,
        limit,
      });
      setItems(res.items);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(1);
    setPage(1);
  }, [department, urgency, statusFilter, language, dateFrom]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    load(1);
  };

  const totalPages = Math.max(1, Math.ceil(total / limit));

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h2 className="text-xl font-bold text-[#143D2B]">Petition Management</h2>
          <p className="text-sm text-[#4F6358]">
            Master tickets grouped by GPS proximity (&le;100m) and issue similarity ({total} master tickets).
          </p>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="bg-white rounded-xl border border-[#E2E8E4] p-4 shadow-xs space-y-3">
        <form onSubmit={handleSearchSubmit} className="flex flex-col sm:flex-row gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-[#5A6E63] absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by petition ID (e.g. PET-2026-0012), keywords, or location..."
              className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-[#D7E2DC] focus:outline-none focus:ring-2 focus:ring-[#1B4D3E]/30"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-[#143D2B] text-white text-sm font-medium hover:bg-[#1B4D3E]"
          >
            Search
          </button>
        </form>

        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 pt-1">
          <select
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            className="rounded-lg border border-[#D7E2DC] px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="All">All Departments</option>
            {departments.map((d) => (
              <option key={d.id} value={d.name}>
                {d.name}
              </option>
            ))}
          </select>

          <select
            value={urgency}
            onChange={(e) => setUrgency(e.target.value)}
            className="rounded-lg border border-[#D7E2DC] px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="All">All Urgencies</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-[#D7E2DC] px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="All">All Statuses</option>
            <option value="Submitted">Submitted</option>
            <option value="Under Review">Under Review</option>
            <option value="Assigned">Assigned</option>
            <option value="In Progress">In Progress</option>
            <option value="Resolved">Resolved</option>
            <option value="Rejected">Rejected</option>
          </select>

          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="rounded-lg border border-[#D7E2DC] px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="All">All Languages</option>
            <option value="English">English</option>
            <option value="Tamil">Tamil</option>
            <option value="Hindi">Hindi</option>
            <option value="Telugu">Telugu</option>
          </select>

          <input
            type="date"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
            className="rounded-lg border border-[#D7E2DC] px-2.5 py-1.5 text-xs bg-white"
            title="Filter from date"
          />
        </div>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-[#E2E8E4] shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-[#F7F6F2] border-b border-[#E2E8E4] text-xs uppercase text-[#5A6E63]">
              <tr>
                <th className="py-3 px-4">Master Ticket</th>
                <th className="py-3 px-4">Summary & Coordinates</th>
                <th className="py-3 px-4">Department</th>
                <th className="py-3 px-4">Urgency</th>
                <th className="py-3 px-4">Cluster / Count</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F2F5F3]">
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-10 text-center text-sm text-[#5A6E63]">
                    Loading petitions...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-10 text-center text-sm text-[#5A6E63]">
                    No petitions match the selected filters.
                  </td>
                </tr>
              ) : (
                items.map((p) => {
                  const isCluster = (p.total_count || 1) > 1;
                  const isExpanded = !!expandedIds[p.id];
                  const grouped = p.grouped_petitions || [];

                  return (
                    <React.Fragment key={p.id}>
                      <tr
                        onClick={() => onSelectPetition(p.id)}
                        className={`cursor-pointer transition-colors ${
                          isCluster
                            ? 'bg-purple-50/30 hover:bg-purple-50/60 border-l-4 border-l-purple-600'
                            : 'hover:bg-[#F7F6F2]'
                        }`}
                      >
                        <td className="py-3 px-4 font-mono text-xs font-bold text-[#143D2B] whitespace-nowrap">
                          <div className="flex items-center gap-1.5">
                            {isCluster && grouped.length > 0 ? (
                              <button
                                onClick={(e) => toggleExpand(p.id, e)}
                                className="p-0.5 rounded hover:bg-[#E8F1EC] text-[#143D2B]"
                                title="Expand grouped duplicate petitions"
                              >
                                {isExpanded ? (
                                  <ChevronDown className="w-4 h-4" />
                                ) : (
                                  <ChevronRightIcon className="w-4 h-4" />
                                )}
                              </button>
                            ) : (
                              <span className="w-5 inline-block" />
                            )}
                            <span>{p.petition_code}</span>
                          </div>
                          <div className="font-sans font-normal text-[11px] text-[#5A6E63] pl-6">
                            {new Date(p.submitted_at).toLocaleDateString()} • {p.original_language}
                          </div>
                        </td>
                        <td className="py-3 px-4 max-w-xs">
                          <div className="font-medium text-[#14231C] truncate">{p.title}</div>
                          <div className="text-xs text-[#5A6E63] truncate">
                            {p.summary || p.description}
                          </div>
                          <div className="flex flex-wrap items-center gap-2 mt-0.5 text-[11px]">
                            {p.location && (
                              <span className="text-[#1B4D3E] font-medium">{p.location}</span>
                            )}
                            {p.latitude != null && p.longitude != null && (
                              <span className="inline-flex items-center gap-0.5 font-mono text-[#5A6E63] bg-[#F7F6F2] px-1.5 py-0.5 rounded border border-[#E2E8E4]">
                                <MapPin className="w-3 h-3 text-[#C8A24B]" />
                                {p.latitude.toFixed(4)}, {p.longitude.toFixed(4)}
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="py-3 px-4 text-xs font-medium text-[#14231C]">
                          {p.assigned_department_name || 'Unassigned'}
                        </td>
                        <td className="py-3 px-4">
                          <UrgencyBadge level={p.urgency_level} />
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          {isCluster ? (
                            <button
                              onClick={(e) => toggleExpand(p.id, e)}
                              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold bg-purple-100 text-purple-900 border border-purple-300 hover:bg-purple-200 transition-colors"
                            >
                              <Layers className="w-3.5 h-3.5" />
                              Local Cluster • Total: {p.total_count}
                            </button>
                          ) : (
                            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-[#E8F1EC] text-[#143D2B] border border-[#C5DDD0]">
                              Unique • Total: 1
                            </span>
                          )}
                        </td>
                        <td className="py-3 px-4">
                          <StatusBadge status={p.status} />
                        </td>
                        <td className="py-3 px-4 text-right">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              onSelectPetition(p.id);
                            }}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-[#E8F1EC] text-[#143D2B] text-xs font-semibold hover:bg-[#D5E7DD]"
                          >
                            <Eye className="w-3.5 h-3.5" /> Inspect
                          </button>
                        </td>
                      </tr>

                      {/* Expandable Grouped Duplicate Petitions */}
                      {isCluster && isExpanded && grouped.length > 0 && (
                        <tr className="bg-[#F7F6F2]/90">
                          <td colSpan={7} className="px-6 py-3">
                            <div className="rounded-lg border border-purple-200 bg-white p-3 space-y-2">
                              <div className="text-xs font-bold text-purple-900 flex items-center justify-between">
                                <span>
                                  Grouped Duplicate Petitions at Same Location ({grouped.length} linked + 1 master = {p.total_count} total)
                                </span>
                              </div>
                              <div className="divide-y divide-[#F2F5F3]">
                                {grouped.map((g) => (
                                  <div
                                    key={g.id}
                                    onClick={() => onSelectPetition(g.id)}
                                    className="py-2 flex flex-col sm:flex-row sm:items-center justify-between gap-2 hover:bg-[#F3F8F5] px-2 rounded cursor-pointer text-xs"
                                  >
                                    <div className="space-y-0.5">
                                      <div className="flex items-center gap-2">
                                        <span className="font-mono font-bold text-[#143D2B]">
                                          {g.petition_code}
                                        </span>
                                        <span className="text-[#5A6E63]">({g.original_language})</span>
                                        {g.distance_meters != null && (
                                          <span className="px-1.5 py-0.5 rounded bg-purple-50 text-purple-800 font-semibold text-[11px]">
                                            {g.distance_meters}m from master
                                          </span>
                                        )}
                                      </div>
                                      <div className="font-medium text-[#14231C]">{g.title}</div>
                                    </div>
                                    <div className="flex items-center gap-3 text-[11px] text-[#5A6E63] shrink-0">
                                      {g.latitude != null && g.longitude != null && (
                                        <span className="font-mono">
                                          {g.latitude.toFixed(4)}, {g.longitude.toFixed(4)}
                                        </span>
                                      )}
                                      <span>{new Date(g.submitted_at).toLocaleDateString()}</span>
                                      <StatusBadge status={g.status} />
                                    </div>
                                  </div>
                                ))}
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex items-center justify-between px-4 py-3 border-t border-[#EDF2EF] bg-[#F7F6F2] text-xs text-[#4F6358]">
          <span>
            Showing page {page} of {totalPages} ({total} master tickets)
          </span>
          <div className="flex items-center gap-2">
            <button
              disabled={page <= 1}
              onClick={() => {
                const next = page - 1;
                setPage(next);
                load(next);
              }}
              className="p-1.5 rounded border border-[#D7E2DC] bg-white disabled:opacity-40"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              disabled={page >= totalPages}
              onClick={() => {
                const next = page + 1;
                setPage(next);
                load(next);
              }}
              className="p-1.5 rounded border border-[#D7E2DC] bg-white disabled:opacity-40"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
