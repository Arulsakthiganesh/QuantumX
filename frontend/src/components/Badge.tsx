import React from 'react';

export function UrgencyBadge({ level }: { level: string }) {
  const styles: Record<string, string> = {
    HIGH: 'bg-red-50 text-red-800 border-red-200',
    MEDIUM: 'bg-[#F9F2DF] text-[#8A691B] border-[#E7D39C]',
    LOW: 'bg-[#E8F1EC] text-[#143D2B] border-[#C5DDD0]',
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
        styles[level] || styles.MEDIUM
      }`}
    >
      {level}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    Submitted: 'bg-slate-100 text-slate-700 border-slate-200',
    'Under Review': 'bg-amber-50 text-amber-800 border-amber-200',
    Assigned: 'bg-sky-50 text-sky-800 border-sky-200',
    'In Progress': 'bg-[#F9F2DF] text-[#8A691B] border-[#E7D39C]',
    Resolved: 'bg-[#E8F1EC] text-[#143D2B] border-[#B7D6C5]',
    Rejected: 'bg-rose-50 text-rose-800 border-rose-200',
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
        styles[status] || styles.Submitted
      }`}
    >
      {status}
    </span>
  );
}

export function DuplicateBadge({ status }: { status: string }) {
  if (status === 'Unique') {
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium bg-emerald-50/60 text-emerald-800 border border-emerald-200/70">
        Unique
      </span>
    );
  }
  const styles: Record<string, string> = {
    'Potential Duplicate': 'bg-amber-50 text-amber-900 border-amber-200',
    'Confirmed Duplicate': 'bg-orange-50 text-orange-900 border-orange-200',
    'Recurring Issue': 'bg-purple-50 text-purple-900 border-purple-200',
  };
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold border ${
        styles[status] || 'bg-amber-50 text-amber-900 border-amber-200'
      }`}
    >
      {status}
    </span>
  );
}
