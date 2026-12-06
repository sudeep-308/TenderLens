import {
  Building2,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  ShieldCheck,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Layout() {
  const {
    user,
    logout,
    companies,
    activeCompanyId,
    selectCompany,
    canWrite,
    isAdmin,
  } = useAuth();
  const navigate = useNavigate();

  const navItems = [
    { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
    { to: "/tenders", label: "Tenders & RFPs", icon: FileText },
    { to: "/analysis", label: "Decision Studio", icon: Sparkles },
    { to: "/company", label: "Company Digital Twin", icon: Building2 },
    { to: "/history", label: "Decision History", icon: History },
  ];

  if (isAdmin) {
    navItems.push({ to: "/admin", label: "Access Control", icon: ShieldCheck });
  }

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-900 text-slate-100 flex flex-col shrink-0">
        <div className="px-6 py-5 border-b border-slate-800 flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-indigo-600 flex items-center justify-center font-bold text-white shadow-sm">
            TL
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-white">TenderLens</h1>
            <p className="text-[11px] text-slate-400">Decision Intelligence SaaS</p>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-indigo-600 text-white shadow-sm"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 space-y-3">
          <div className="bg-slate-800/80 rounded-lg p-3">
            <p className="text-xs font-medium text-white truncate">{user?.full_name}</p>
            <p className="text-[11px] text-slate-400 truncate">{user?.email}</p>
            <span className="mt-1.5 inline-block px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide rounded bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
              {user?.role?.replace("_", " ")}
            </span>
          </div>
          <button
            onClick={() => {
              logout();
              navigate("/login");
            }}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-medium text-slate-300 hover:bg-slate-800 hover:text-white transition-colors"
          >
            <LogOut className="w-3.5 h-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between gap-4 sticky top-0 z-10">
          <div className="flex items-center gap-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Active Company Twin:
            </span>
            {companies.length > 0 ? (
              <select
                value={activeCompanyId || ""}
                onChange={(e) => selectCompany(e.target.value)}
                className="text-sm font-medium text-slate-800 bg-slate-50 border border-slate-200 rounded-lg px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                {companies.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.completeness_score}% ready)
                  </option>
                ))}
              </select>
            ) : (
              <button
                onClick={() => navigate("/company")}
                className="text-xs font-medium text-indigo-600 hover:underline"
              >
                + Create Company Profile
              </button>
            )}
          </div>

          {canWrite && (
            <button
              onClick={() => navigate("/tenders")}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 transition-colors shadow-sm"
            >
              <UploadCloud className="w-4 h-4" />
              Upload Tender PDF
            </button>
          )}
        </header>

        <main className="flex-1 p-6 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
