import React, { useEffect, useState } from 'react';
import {
  LayoutDashboard,
  FolderKanban,
  CopyCheck,
  UserCheck,
  ShieldCheck,
  LogOut,
  Cpu,
  Menu,
  X,
  Lock,
} from 'lucide-react';
import { api, setToken } from './api';
import type { Department, User } from './types';
import AdminDashboard from './components/AdminDashboard';
import PetitionManagement from './components/PetitionManagement';
import DuplicateMonitor from './components/DuplicateMonitor';
import ClerkReviewPanel from './components/ClerkReviewPanel';

type TabKey = 'dashboard' | 'management' | 'duplicates' | 'clerk';

export default function App() {
  const [activeTab, setActiveTab] = useState<TabKey>('dashboard');
  const [user, setUser] = useState<User | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [aiMode, setAiMode] = useState<string>('Initializing AI Engine...');
  const [selectedPetitionId, setSelectedPetitionId] = useState<number | null>(null);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('Admin@123');
  const [loginErr, setLoginErr] = useState<string | null>(null);
  const [loggingIn, setLoggingIn] = useState(false);

  const loadAuthorizedData = () => {
    api.getDepartments().then(setDepartments).catch(() => {});
    api
      .getDashboardStats()
      .then((s) => setAiMode(s.ai_status.active_mode))
      .catch(() => setAiMode('Backend Connecting...'));
  };

  useEffect(() => {
    api
      .me()
      .then((r) => {
        if (r.authenticated && r.user) {
          setUser(r.user);
          loadAuthorizedData();
        } else {
          setToken(null);
          setUser(null);
        }
      })
      .catch(() => {
        setToken(null);
        setUser(null);
      })
      .finally(() => setAuthChecking(false));
  }, []);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginErr(null);
    setLoggingIn(true);
    try {
      const res = await api.login(username, password);
      setToken(res.access_token);
      setUser(res.user);
      loadAuthorizedData();
    } catch (err: unknown) {
      setLoginErr(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setLoggingIn(false);
    }
  };

  const handleLogout = () => {
    setToken(null);
    setUser(null);
    setDepartments([]);
    setSelectedPetitionId(null);
    setActiveTab('dashboard');
  };

  const openPetitionInClerk = (id: number) => {
    setSelectedPetitionId(id);
    setActiveTab('clerk');
  };

  const navItems: { key: TabKey; label: string; icon: React.ElementType }[] = [
    { key: 'dashboard', label: 'Admin Dashboard', icon: LayoutDashboard },
    { key: 'management', label: 'Petition Management', icon: FolderKanban },
    { key: 'clerk', label: 'Clerk Review Panel', icon: UserCheck },
    { key: 'duplicates', label: 'Duplicate Monitor', icon: CopyCheck },
  ];

  if (authChecking) {
    return (
      <div className="min-h-screen bg-[#F7F6F2] flex items-center justify-center">
        <div className="text-sm font-medium text-[#143D2B]">
          Verifying official credentials...
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="min-h-screen bg-[#F7F6F2] flex flex-col items-center justify-center p-4">
        <div className="w-full max-w-md bg-white rounded-2xl border border-[#E2E8E4] shadow-lg overflow-hidden">
          <div className="bg-[#143D2B] text-white p-6 flex items-center gap-3">
            <div className="w-11 h-11 rounded-xl bg-[#C8A24B] text-[#143D2B] flex items-center justify-center shrink-0">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight">Petition Triage Portal</h1>
              <p className="text-xs text-[#B7D6C5]">
                Authorized Government Officials &amp; Administrators Only
              </p>
            </div>
          </div>

          <div className="p-6 space-y-5">
            <div className="flex items-start gap-2.5 p-3 rounded-lg bg-[#F3F8F5] border border-[#D4E4DC] text-xs text-[#143D2B]">
              <Lock className="w-4 h-4 shrink-0 mt-0.5 text-[#1B4D3E]" />
              <span>
                This system is restricted to authorized municipal clerks, department officers, and
                district administrators. Sign in to access grievance routing and analytics.
              </span>
            </div>

            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wider text-[#5A6E63] mb-2">
                Demonstration Official Accounts
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs">
                <button
                  type="button"
                  onClick={() => {
                    setUsername('admin');
                    setPassword('Admin@123');
                  }}
                  className="p-2.5 rounded-lg bg-[#F9F2DF]/70 border border-[#E7D39C] text-left hover:bg-[#F9F2DF] transition-colors"
                >
                  <div className="font-bold text-[#8A691B]">District Admin</div>
                  <div className="text-[#6B5416]">admin / Admin@123</div>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setUsername('clerk');
                    setPassword('Clerk@123');
                  }}
                  className="p-2.5 rounded-lg bg-[#F3F8F5] border border-[#D4E4DC] text-left hover:bg-[#E8F1EC] transition-colors"
                >
                  <div className="font-bold text-[#143D2B]">Gov. Official (Clerk)</div>
                  <div className="text-[#5A6E63]">clerk / Clerk@123</div>
                </button>
              </div>
            </div>

            <form onSubmit={handleLogin} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-[#344A3E] mb-1">
                  Official Username
                </label>
                <input
                  type="text"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="w-full rounded-lg border border-[#D7E2DC] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#1B4D3E]/30"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-[#344A3E] mb-1">
                  Password
                </label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-lg border border-[#D7E2DC] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#1B4D3E]/30"
                />
              </div>
              {loginErr && (
                <div className="p-2.5 rounded-lg bg-red-50 border border-red-200 text-xs text-red-800">
                  {loginErr}
                </div>
              )}
              <button
                type="submit"
                disabled={loggingIn}
                className="w-full py-2.5 rounded-lg bg-[#143D2B] text-white text-sm font-semibold hover:bg-[#1B4D3E] disabled:opacity-60 transition-colors"
              >
                {loggingIn ? 'Signing In...' : 'Sign In to Official Portal'}
              </button>
            </form>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex bg-[#F7F6F2] text-[#14231C]">
      {/* Sidebar (Desktop) */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col bg-[#143D2B] text-white shrink-0">
        <div className="p-5 border-b border-white/10">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-[#C8A24B] text-[#143D2B] flex items-center justify-center font-bold">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight">Petition Triage</div>
              <div className="text-[11px] text-[#B7D6C5]">Officials &amp; Admin Portal</div>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.key;
            return (
              <button
                key={item.key}
                onClick={() => setActiveTab(item.key)}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? 'bg-[#1B4D3E] text-white border-l-4 border-[#C8A24B]'
                    : 'text-[#D4E4DC] hover:bg-white/5 hover:text-white'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-white/10 text-xs text-[#B7D6C5] space-y-2">
          <div className="font-semibold text-white">Authorized Access Only</div>
          <div>Government Grievance Triage (EN • TA • HI • TE)</div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="bg-white border-b border-[#E2E8E4] px-4 sm:px-6 py-3 flex items-center justify-between gap-3 sticky top-0 z-20">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="lg:hidden p-2 rounded-lg border border-[#D7E2DC] text-[#143D2B]"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
            <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-[#F3F8F5] border border-[#D4E4DC] text-xs font-medium text-[#143D2B]">
              <Cpu className="w-3.5 h-3.5 text-[#C8A24B]" />
              <span className="truncate max-w-md">{aiMode}</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="text-right hidden sm:block">
              <div className="text-xs font-semibold text-[#14231C]">{user.full_name}</div>
              <div className="text-[11px] uppercase font-bold text-[#1B4D3E]">{user.role}</div>
            </div>
            <button
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#D7E2DC] text-xs font-semibold text-[#143D2B] hover:bg-[#F7F6F2]"
            >
              <LogOut className="w-3.5 h-3.5" /> Sign Out
            </button>
          </div>
        </header>

        {/* Mobile Nav Drawer */}
        {mobileMenuOpen && (
          <div className="lg:hidden bg-[#143D2B] text-white p-3 space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.key}
                  onClick={() => {
                    setActiveTab(item.key);
                    setMobileMenuOpen(false);
                  }}
                  className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm ${
                    activeTab === item.key ? 'bg-[#1B4D3E] text-white' : 'text-[#D4E4DC]'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {item.label}
                </button>
              );
            })}
          </div>
        )}

        {/* Active Module */}
        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">
          {activeTab === 'dashboard' && (
            <AdminDashboard
              onSelectPetition={openPetitionInClerk}
              onNavigate={(t) => setActiveTab(t as TabKey)}
            />
          )}
          {activeTab === 'management' && (
            <PetitionManagement
              departments={departments}
              onSelectPetition={openPetitionInClerk}
            />
          )}
          {activeTab === 'clerk' && (
            <ClerkReviewPanel
              departments={departments}
              selectedPetitionId={selectedPetitionId}
              onSelectPetition={setSelectedPetitionId}
              user={user}
              onRequireLogin={() => {}}
            />
          )}
          {activeTab === 'duplicates' && (
            <DuplicateMonitor
              user={user}
              onSelectPetition={openPetitionInClerk}
              onRequireLogin={() => {}}
            />
          )}
        </main>
      </div>
    </div>
  );
}
