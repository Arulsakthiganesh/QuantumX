import React, { useEffect, useState } from 'react';
import {
  FileText,
  Clock,
  CheckCircle2,
  AlertTriangle,
  Copy,
  RefreshCw,
  ArrowUpRight,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  AreaChart,
  Area,
  CartesianGrid,
} from 'recharts';
import { api } from '../api';
import type { DashboardStats } from '../types';
import { UrgencyBadge, StatusBadge, DuplicateBadge } from './Badge';

const URGENCY_COLORS: Record<string, string> = {
  HIGH: '#B91C1C',
  MEDIUM: '#C8A24B',
  LOW: '#1B4D3E',
};

interface Props {
  onSelectPetition: (id: number) => void;
  onNavigate: (tab: string) => void;
}

export default function AdminDashboard({ onSelectPetition, onNavigate }: Props) {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [trendMode, setTrendMode] = useState<'daily' | 'weekly'>('daily');

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getDashboardStats();
      setStats(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load dashboard');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading && !stats) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-5 gap-4 animate-pulse">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="h-28 bg-white rounded-xl border border-[#E2E8E4]" />
        ))}
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div className="bg-red-50 border border-red-200 text-red-800 rounded-xl p-4 flex items-center justify-between">
        <span>{error || 'Unable to load dashboard statistics.'}</span>
        <button onClick={load} className="px-3 py-1.5 bg-red-800 text-white rounded-lg text-sm">
          Retry
        </button>
      </div>
    );
  }

  const kpiCards = [
    {
      label: 'Total Petitions',
      value: stats.kpis.total_petitions,
      icon: FileText,
      accent: 'bg-[#E8F1EC] text-[#143D2B]',
      sub: 'All citizen grievances',
    },
    {
      label: 'Pending Review',
      value: stats.kpis.pending_petitions,
      icon: Clock,
      accent: 'bg-[#F9F2DF] text-[#8A691B]',
      sub: 'Submitted to In Progress',
    },
    {
      label: 'Resolved',
      value: stats.kpis.resolved_petitions,
      icon: CheckCircle2,
      accent: 'bg-emerald-50 text-emerald-800',
      sub: `${Math.round((stats.kpis.resolved_petitions / Math.max(stats.kpis.total_petitions, 1)) * 100)}% resolution rate`,
    },
    {
      label: 'High Priority',
      value: stats.kpis.high_priority_petitions,
      icon: AlertTriangle,
      accent: 'bg-red-50 text-red-700',
      sub: 'Immediate action required',
    },
    {
      label: 'Duplicates Detected',
      value: stats.kpis.duplicates_detected,
      icon: Copy,
      accent: 'bg-purple-50 text-purple-800',
      sub: 'Linked & recurring issues',
    },
  ];

  const trendData = trendMode === 'daily' ? stats.daily_trends : stats.weekly_trends;
  const trendKey = trendMode === 'daily' ? 'date' : 'week';

  return (
    <div className="space-y-6">
      {/* Header Row */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-[#143D2B]">Administration Overview</h2>
          <p className="text-sm text-[#4F6358]">
            Real-time grievance intake, AI routing, and departmental workload metrics.
          </p>
        </div>
        <button
          onClick={load}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-white border border-[#D7E2DC] text-sm font-medium text-[#143D2B] hover:bg-[#E8F1EC] transition-colors self-start"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh Data
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        {kpiCards.map((c) => {
          const Icon = c.icon;
          return (
            <div
              key={c.label}
              className="bg-white rounded-xl border border-[#E2E8E4] p-4 shadow-xs hover:shadow-sm transition-shadow"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-[#5A6E63]">
                  {c.label}
                </span>
                <div className={`p-2 rounded-lg ${c.accent}`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div className="mt-3 text-2xl font-bold text-[#14231C]">{c.value}</div>
              <div className="mt-1 text-xs text-[#5A6E63]">{c.sub}</div>
            </div>
          );
        })}
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Department Distribution */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-[#E2E8E4] p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-semibold text-[#143D2B]">Department-wise Distribution</h3>
              <p className="text-xs text-[#5A6E63]">Petitions routed across municipal & state departments</p>
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.department_distribution} layout="vertical" margin={{ left: 20, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#EDF2EF" horizontal={false} />
                <XAxis type="number" tick={{ fontSize: 12, fill: '#4F6358' }} />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={150}
                  tick={{ fontSize: 11, fill: '#14231C' }}
                />
                <Tooltip
                  contentStyle={{ borderRadius: 10, borderColor: '#D7E2DC', fontSize: 12 }}
                />
                <Bar dataKey="count" fill="#1B4D3E" radius={[0, 6, 6, 0]} barSize={18} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Urgency Distribution */}
        <div className="bg-white rounded-xl border border-[#E2E8E4] p-5 shadow-xs flex flex-col">
          <h3 className="text-base font-semibold text-[#143D2B]">Urgency Breakdown</h3>
          <p className="text-xs text-[#5A6E63] mb-2">AI-classified priority levels</p>
          <div className="h-56 flex-1">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={stats.urgency_distribution}
                  dataKey="count"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={3}
                >
                  {stats.urgency_distribution.map((entry) => (
                    <Cell
                      key={entry.name}
                      fill={URGENCY_COLORS[entry.name] || '#1B4D3E'}
                    />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-3 gap-2 pt-2 border-t border-[#EDF2EF]">
            {stats.urgency_distribution.map((u) => (
              <div key={u.name} className="text-center">
                <div className="text-xs font-medium text-[#5A6E63]">{u.name}</div>
                <div className="text-base font-bold text-[#14231C]">{u.count}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Trends & Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Daily / Weekly Trends */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-[#E2E8E4] p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-semibold text-[#143D2B]">Petition Intake Trend</h3>
              <p className="text-xs text-[#5A6E63]">Submission volume over time</p>
            </div>
            <div className="inline-flex rounded-lg bg-[#F7F6F2] p-1 border border-[#E2E8E4]">
              <button
                onClick={() => setTrendMode('daily')}
                className={`px-2.5 py-1 text-xs font-medium rounded-md transition-colors ${
                  trendMode === 'daily'
                    ? 'bg-[#143D2B] text-white'
                    : 'text-[#4F6358] hover:text-[#143D2B]'
                }`}
              >
                Daily
              </button>
              <button
                onClick={() => setTrendMode('weekly')}
                className={`px-2.5 py-1 text-xs font-medium rounded-md transition-colors ${
                  trendMode === 'weekly'
                    ? 'bg-[#143D2B] text-white'
                    : 'text-[#4F6358] hover:text-[#143D2B]'
                }`}
              >
                Weekly
              </button>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trendData}>
                <defs>
                  <linearGradient id="forestGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#1B4D3E" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="#1B4D3E" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#EDF2EF" />
                <XAxis dataKey={trendKey} tick={{ fontSize: 10, fill: '#5A6E63' }} />
                <YAxis tick={{ fontSize: 11, fill: '#5A6E63' }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="count"
                  stroke="#143D2B"
                  strokeWidth={2}
                  fill="url(#forestGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Recent Activity */}
        <div className="lg:col-span-3 bg-white rounded-xl border border-[#E2E8E4] p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-semibold text-[#143D2B]">Recent Petition Activity</h3>
              <p className="text-xs text-[#5A6E63]">Latest triaged citizen grievances</p>
            </div>
            <button
              onClick={() => onNavigate('management')}
              className="inline-flex items-center gap-1 text-xs font-semibold text-[#1B4D3E] hover:underline"
            >
              View All <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-[#EDF2EF] text-xs uppercase text-[#5A6E63]">
                  <th className="py-2 pr-3">ID</th>
                  <th className="py-2 pr-3">Grievance</th>
                  <th className="py-2 pr-3">Department</th>
                  <th className="py-2 pr-3">Urgency</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F2F5F3]">
                {stats.recent_activity.map((item) => (
                  <tr
                    key={item.id}
                    onClick={() => onSelectPetition(item.id)}
                    className="hover:bg-[#F7F6F2] cursor-pointer transition-colors"
                  >
                    <td className="py-2.5 pr-3 font-mono text-xs font-semibold text-[#143D2B] whitespace-nowrap">
                      {item.petition_code}
                    </td>
                    <td className="py-2.5 pr-3 max-w-[220px]">
                      <div className="truncate font-medium text-[#14231C]">{item.title}</div>
                      <div className="flex items-center gap-2 mt-0.5">
                        <span className="text-[11px] text-[#5A6E63]">{item.language}</span>
                        <DuplicateBadge status={item.duplicate_status} />
                      </div>
                    </td>
                    <td className="py-2.5 pr-3 text-xs text-[#344A3E] whitespace-nowrap">
                      {item.department}
                    </td>
                    <td className="py-2.5 pr-3">
                      <UrgencyBadge level={item.urgency} />
                    </td>
                    <td className="py-2.5">
                      <StatusBadge status={item.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
