import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Lock, Mail, Shield, Sparkles, User } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const [mode, setMode] = useState("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("bid_manager");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const { login, register, refreshCompanies } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register({ full_name: fullName, email, password, role });
      }
      navigate("/");
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleQuickDemo = async () => {
    setError("");
    setBusy(true);
    const demoEmail = "demo@tenderlens.ai";
    const demoPass = "TenderLens2026!";
    try {
      try {
        await login(demoEmail, demoPass);
      } catch {
        await register({
          full_name: "Alex Rivera (Bid Director)",
          email: demoEmail,
          password: demoPass,
          role: "admin",
        });
      }

      const existing = await api.listCompanies();
      if (!existing?.items?.length) {
        await api.createCompany({
          name: "Apex Cloud & GovTech Pvt Ltd",
          registration_number: "CIN-DEMO-2026-01",
          industry: "Enterprise Software & Smart Infrastructure",
          legal_structure: "Private Limited",
          incorporation_year: 2016,
          tax_id: "29AABCA1234F1Z5",
          headquarters_location: "Bengaluru, India",
          annual_turnover: 280000000,
          turnover_currency: "INR",
          net_worth: 95000000,
          liquid_assets: 35000000,
          credit_limit: 60000000,
          max_emd_capacity: 15000000,
          profitability_margin_pct: 14.5,
          audited_financials_available: true,
          years_of_experience: 10,
          certifications: ["ISO 9001", "ISO 27001", "CMMI Level 3"],
          capabilities:
            "Enterprise cloud software architecture, REST API integration, information security, cybersecurity, analytics, and SLA-backed managed services.",
          technical_domains: ["Cloud Infrastructure", "Cybersecurity", "REST APIs", "E-Governance"],
          tech_stack: ["Python", "FastAPI", "React", "PostgreSQL", "Docker", "Kubernetes"],
          service_offerings: ["System Integration", "Cloud Migration", "24x7 Managed Operations"],
          max_concurrent_projects: 6,
          operating_regions: ["India", "Karnataka", "Maharashtra", "Delhi NCR"],
          delivery_locations: ["Bengaluru", "Pune", "New Delhi"],
          supports_onsite: true,
          supports_remote: true,
          past_tenders_participated: 12,
          past_tenders_won: 8,
          projects: [
            {
              title: "State Citizen Services Portal Modernization",
              client_name: "Department of E-Governance",
              client_sector: "government",
              domain: "Cloud & Citizen Portals",
              contract_value: 52000000,
              currency: "INR",
              status: "completed",
              location: "Bengaluru",
              completion_certificate_available: true,
              technologies_used: ["Python", "React", "PostgreSQL"],
            },
          ],
          resources: [
            {
              resource_type: "human",
              role_or_name: "Cloud & Full-Stack Engineers",
              count: 24,
              skill_tags: ["Python", "React", "Cloud", "API"],
              avg_experience_years: 6.0,
              availability_pct: 82.0,
              location: "Bengaluru",
            },
          ],
        });
        await refreshCompanies();
      }
      navigate("/");
    } catch (err) {
      setError(err.message || "Demo bootstrap failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950 flex items-center justify-center p-4">
      <div className="max-w-4xl w-full grid md:grid-cols-2 bg-white rounded-2xl shadow-2xl overflow-hidden">
        {/* Left Brand Panel */}
        <div className="bg-slate-900 text-white p-8 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-indigo-600 flex items-center justify-center font-bold text-lg">
                TL
              </div>
              <div>
                <h1 className="text-xl font-bold tracking-tight">TenderLens</h1>
                <p className="text-xs text-indigo-300">Enterprise Bid Decision Intelligence</p>
              </div>
            </div>
            <h2 className="mt-8 text-2xl font-bold leading-snug">
              Turn complex RFP documents into evidence-backed Bid / No-Bid decisions.
            </h2>
            <p className="mt-3 text-sm text-slate-300 leading-relaxed">
              Model your Company Digital Twin, extract mandatory requirements, assess contractual & financial risks, score competitiveness, and export executive PDF reports.
            </p>
          </div>

          <div className="mt-8 space-y-3 text-xs text-slate-300">
            <div className="flex items-center gap-2.5">
              <Sparkles className="w-4 h-4 text-indigo-400 shrink-0" />
              <span>Deterministic Eligibility + 6-Pillar Competitiveness Scoring</span>
            </div>
            <div className="flex items-center gap-2.5">
              <Shield className="w-4 h-4 text-emerald-400 shrink-0" />
              <span>Role-Based Access Control (Admin, Bid Manager, Analyst, Viewer)</span>
            </div>
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="p-8">
          <div className="flex border-b border-slate-200 mb-6">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError("");
              }}
              className={`pb-3 px-4 text-sm font-semibold border-b-2 transition-colors ${
                mode === "login"
                  ? "border-indigo-600 text-indigo-600"
                  : "border-transparent text-slate-500 hover:text-slate-700"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError("");
              }}
              className={`pb-3 px-4 text-sm font-semibold border-b-2 transition-colors ${
                mode === "register"
                  ? "border-indigo-600 text-indigo-600"
                  : "border-transparent text-slate-500 hover:text-slate-700"
              }`}
            >
              Create Account
            </button>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Full Name
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Priya Sharma"
                    className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Work Email
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
              </div>
            </div>

            {mode === "register" && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Role
                </label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  <option value="bid_manager">Bid Manager (Full Tender & Company Access)</option>
                  <option value="analyst">Analyst (Upload, Analyze & Reports)</option>
                  <option value="viewer">Viewer (Read-Only Dashboard & Reports)</option>
                  <option value="admin">Admin (Full Access + User Management)</option>
                </select>
              </div>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full py-2.5 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white text-sm font-semibold rounded-lg transition-colors shadow-sm"
            >
              {busy
                ? "Please wait..."
                : mode === "login"
                ? "Sign In to TenderLens"
                : "Create Enterprise Account"}
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-slate-200">
            <button
              type="button"
              onClick={handleQuickDemo}
              disabled={busy}
              className="w-full py-2.5 px-4 bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold rounded-lg transition-colors"
            >
              Launch Instant Demo Workspace (Auto-Seed Company Twin)
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
