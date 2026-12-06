import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  FileText,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { KpiCard, VerdictBadge } from "../components/ScoreBadge";

const PIE_COLORS = ["#059669", "#d97706", "#e11d48"];

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    let active = true;
    api
      .dashboardOverview()
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err.message || "Failed to load dashboard.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-sm text-slate-500">
        Loading executive dashboard...
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-700">
        {error}
      </div>
    );
  }

  const kpis = data?.kpis || {};
  const recentChartData = (data?.recent_analyses || []).slice(0, 6).map((a) => ({
    name: a.tender_title.length > 16 ? `${a.tender_title.slice(0, 16)}…` : a.tender_title,
    Eligibility: a.eligibility_score,
    Competitiveness: a.competitiveness_score,
    Risk: a.overall_risk_score,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Executive Bid Intelligence</h2>
          <p className="text-sm text-slate-500">
            Real-time overview of tender pipeline, Company Digital Twin readiness, and Bid/No-Bid metrics.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => navigate("/company")}
            className="px-3.5 py-2 rounded-lg border border-slate-300 bg-white text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Manage Company Twin
          </button>
          <button
            onClick={() => navigate("/analysis")}
            className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700"
          >
            Run New Analysis
          </button>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          title="Tenders Ingested"
          value={kpis.total_tenders ?? 0}
          subtitle={`${kpis.total_companies ?? 0} Company Digital Twin(s)`}
          icon={FileText}
          accent="indigo"
        />
        <KpiCard
          title="Bid Decisions"
          value={kpis.bid_count ?? 0}
          subtitle={`${kpis.review_required_count ?? 0} Review · ${kpis.no_bid_count ?? 0} No-Bid`}
          icon={CheckCircle2}
          accent="emerald"
        />
        <KpiCard
          title="Avg Competitiveness"
          value={`${kpis.avg_competitiveness_score ?? 0}/100`}
          subtitle={`Avg Eligibility: ${kpis.avg_eligibility_score ?? 0}/100`}
          icon={TrendingUp}
          accent="indigo"
        />
        <KpiCard
          title="Avg Risk Exposure"
          value={`${kpis.avg_risk_score ?? 0}/100`}
          subtitle={`${kpis.total_analyses ?? 0} total evaluation(s)`}
          icon={AlertTriangle}
          accent="amber"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900 mb-4">
            Bid / No-Bid Recommendation Mix
          </h3>
          {kpis.total_analyses > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.recommendation_distribution}
                    dataKey="count"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={84}
                    paddingAngle={4}
                  >
                    {data.recommendation_distribution.map((entry, idx) => (
                      <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex flex-col items-center justify-center text-center text-xs text-slate-400">
              <Sparkles className="w-8 h-8 mb-2 text-slate-300" />
              Run a Decision Intelligence analysis to populate recommendation distribution.
            </div>
          )}
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm lg:col-span-2">
          <h3 className="text-sm font-bold text-slate-900 mb-4">
            Recent Tender Decision Scores (Eligibility vs Competitiveness vs Risk)
          </h3>
          {recentChartData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={recentChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="Eligibility" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Competitiveness" fill="#059669" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Risk" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex flex-col items-center justify-center text-center text-xs text-slate-400">
              <Building2 className="w-8 h-8 mb-2 text-slate-300" />
              Upload a tender PDF and run an evaluation to view comparative scorecards.
            </div>
          )}
        </div>
      </div>

      {/* Bottom Tables */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Analyses */}
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">Recent Bid Decisions</h3>
            <button
              onClick={() => navigate("/history")}
              className="text-xs font-semibold text-indigo-600 hover:underline"
            >
              View All
            </button>
          </div>
          <div className="divide-y divide-slate-100">
            {(data?.recent_analyses || []).length === 0 ? (
              <p className="p-6 text-xs text-slate-400 text-center">No evaluations recorded yet.</p>
            ) : (
              data.recent_analyses.map((item) => (
                <div
                  key={item.analysis_id}
                  onClick={() => navigate(`/analysis?analysisId=${item.analysis_id}`)}
                  className="px-5 py-3.5 hover:bg-slate-50 cursor-pointer flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-800 truncate">
                      {item.tender_title}
                    </p>
                    <p className="text-xs text-slate-500 truncate">
                      {item.company_name} · Comp {item.competitiveness_score}/100 · Risk {item.overall_risk_score}/100
                    </p>
                  </div>
                  <VerdictBadge value={item.recommendation} />
                </div>
              ))
            )}
          </div>
        </div>

        {/* Company Twins + Requirement Categories */}
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">Company Digital Twin Readiness</h3>
            <button
              onClick={() => navigate("/company")}
              className="text-xs font-semibold text-indigo-600 hover:underline"
            >
              Configure
            </button>
          </div>
          <div className="divide-y divide-slate-100">
            {(data?.companies || []).length === 0 ? (
              <p className="p-6 text-xs text-slate-400 text-center">
                No Company Digital Twin configured yet.
              </p>
            ) : (
              data.companies.map((comp) => (
                <div key={comp.id} className="px-5 py-3.5 flex items-center justify-between gap-4">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-800 truncate">{comp.name}</p>
                    <p className="text-xs text-slate-500 truncate">
                      {comp.industry || "General"} ·{" "}
                      {comp.win_rate_pct !== null ? `Win rate ${comp.win_rate_pct}%` : "No past outcomes"}
                    </p>
                  </div>
                  <div className="flex items-center gap-2.5 shrink-0">
                    <span className="text-xs font-bold text-slate-700">
                      {comp.completeness_score}%
                    </span>
                    <VerdictBadge value={comp.readiness_status} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
