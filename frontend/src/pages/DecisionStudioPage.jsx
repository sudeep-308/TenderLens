import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Download,
  Play,
  ShieldAlert,
  TrendingUp,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { VerdictBadge } from "../components/ScoreBadge";
import { useAuth } from "../context/AuthContext";

export default function DecisionStudioPage() {
  const [searchParams] = useSearchParams();
  const { companies, activeCompanyId, canWrite } = useAuth();

  const [tenders, setTenders] = useState([]);
  const [selectedTenderId, setSelectedTenderId] = useState(
    searchParams.get("tenderId") || ""
  );
  const [selectedCompanyId, setSelectedCompanyId] = useState(
    activeCompanyId ? String(activeCompanyId) : ""
  );
  const [report, setReport] = useState(null);
  const [activeTab, setActiveTab] = useState("overview");
  const [running, setRunning] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (activeCompanyId && !selectedCompanyId) {
      setSelectedCompanyId(String(activeCompanyId));
    }
  }, [activeCompanyId, selectedCompanyId]);

  useEffect(() => {
    api
      .listTenders()
      .then((res) => {
        const list = res?.items || [];
        setTenders(list);
        if (!selectedTenderId && list.length > 0) {
          setSelectedTenderId(String(list[0].id));
        }
      })
      .catch((err) => setError(err.message));

    const analysisId = searchParams.get("analysisId");
    if (analysisId) {
      api
        .getHistoryDetail(analysisId)
        .then((res) => {
          setReport(res);
          setSelectedTenderId(String(res.decision.tender_id));
          setSelectedCompanyId(String(res.decision.company_id));
        })
        .catch((err) => setError(err.message));
    }
  }, [searchParams]);

  const handleRunAnalysis = async () => {
    if (!selectedTenderId || !selectedCompanyId) {
      setError("Select both a Tender and a Company Digital Twin.");
      return;
    }
    setRunning(true);
    setError("");
    try {
      const res = await api.runDecision(selectedTenderId, selectedCompanyId);
      setReport(res);
    } catch (err) {
      setError(err.message || "Decision intelligence failed.");
    } finally {
      setRunning(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!report?.analysis_id) return;
    setDownloading(true);
    try {
      await api.downloadReportPdf(
        report.analysis_id,
        `TenderLens_Decision_Report_${report.analysis_id}.pdf`
      );
    } catch (err) {
      setError(err.message || "Failed to download PDF report.");
    } finally {
      setDownloading(false);
    }
  };

  const radarData = (report?.competitiveness?.dimension_breakdown || []).map((d) => ({
    subject: d.label.replace(" & ", " ").slice(0, 18),
    score: d.score,
  }));

  const riskChartData = report?.risks?.category_breakdown
    ? Object.entries(report.risks.category_breakdown).map(([cat, val]) => ({
        category: cat.toUpperCase(),
        maxScore: val.max_score,
        avgScore: val.avg_score,
        count: val.count,
      }))
    : [];

  return (
    <div className="space-y-6">
      {/* Control Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-wrap items-end justify-between gap-4">
        <div className="flex flex-wrap items-end gap-4 flex-1">
          <div className="min-w-[240px] flex-1">
            <label className="block text-xs font-semibold text-slate-600 mb-1">
              Target Tender / RFP
            </label>
            <select
              value={selectedTenderId}
              onChange={(e) => setSelectedTenderId(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            >
              <option value="">-- Select Tender --</option>
              {tenders.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.title} ({t.requirement_summary.total} clauses)
                </option>
              ))}
            </select>
          </div>
          <div className="min-w-[240px] flex-1">
            <label className="block text-xs font-semibold text-slate-600 mb-1">
              Company Digital Twin
            </label>
            <select
              value={selectedCompanyId}
              onChange={(e) => setSelectedCompanyId(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            >
              <option value="">-- Select Company --</option>
              {companies.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.completeness_score}% ready)
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {canWrite && (
            <button
              onClick={handleRunAnalysis}
              disabled={running}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white text-sm font-semibold shadow-sm"
            >
              <Play className="w-4 h-4" />
              {running ? "Analyzing..." : "Run Decision Intelligence"}
            </button>
          )}
          {report && (
            <button
              onClick={handleDownloadPdf}
              disabled={downloading}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold shadow-sm"
            >
              <Download className="w-4 h-4" />
              {downloading ? "Exporting..." : "Download PDF Report"}
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">
          {error}
        </div>
      )}

      {!report ? (
        <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-slate-500 text-sm">
          Select a tender and a Company Digital Twin above, then click{" "}
          <strong>Run Decision Intelligence</strong> to compute Eligibility, Risk,
          Competitiveness, Bid/No-Bid Recommendation, AI Rationale, and a downloadable PDF Report.
        </div>
      ) : (
        <>
          {/* Bid / No-Bid Hero Banner */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-3">
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                    Final Recommendation
                  </span>
                  <VerdictBadge value={report.decision.recommendation} />
                </div>
                <h3 className="mt-2 text-2xl font-bold text-slate-900">
                  {report.decision.tender_title}
                </h3>
                <p className="text-sm text-slate-500">
                  Evaluated for <strong>{report.decision.company_name}</strong> · Confidence{" "}
                  <strong>{report.decision.confidence_score}%</strong> · Composite Bid Index{" "}
                  <strong>{report.decision.composite_bid_index}/100</strong>
                </p>
              </div>

              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="px-4 py-3 rounded-xl bg-indigo-50 border border-indigo-100">
                  <p className="text-[11px] font-semibold text-indigo-700">Eligibility</p>
                  <p className="text-lg font-bold text-indigo-950">
                    {report.eligibility.eligibility_score}/100
                  </p>
                  <p className="text-[11px] font-medium text-indigo-600">
                    {report.eligibility.eligibility_status}
                  </p>
                </div>
                <div className="px-4 py-3 rounded-xl bg-amber-50 border border-amber-100">
                  <p className="text-[11px] font-semibold text-amber-700">Risk Exposure</p>
                  <p className="text-lg font-bold text-amber-950">
                    {report.risks.overall_risk_score}/100
                  </p>
                  <p className="text-[11px] font-medium text-amber-700 uppercase">
                    {report.risks.overall_risk_level}
                  </p>
                </div>
                <div className="px-4 py-3 rounded-xl bg-emerald-50 border border-emerald-100">
                  <p className="text-[11px] font-semibold text-emerald-700">Competitiveness</p>
                  <p className="text-lg font-bold text-emerald-950">
                    {report.competitiveness.competitiveness_score}/100
                  </p>
                  <p className="text-[11px] font-medium text-emerald-700">
                    Win ~{report.competitiveness.win_probability_pct}%
                  </p>
                </div>
              </div>
            </div>

            <div className="mt-5 p-4 rounded-xl bg-slate-50 border border-slate-200 text-sm text-slate-700 leading-relaxed">
              {report.explanation.executive_narrative}
            </div>
          </div>

          {/* Sub-navigation Tabs */}
          <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
            {[
              { id: "overview", label: "Charts & Rationale" },
              { id: "eligibility", label: `Eligibility (${report.eligibility.requirement_assessments.length})` },
              { id: "risks", label: `Risk Register (${report.risks.total_risks})` },
              { id: "competitiveness", label: "Competitiveness & Pricing" },
              { id: "ai", label: "AI Explanation & Evidence" },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-4 py-2 rounded-lg text-xs font-semibold transition-colors ${
                  activeTab === tab.id
                    ? "bg-indigo-600 text-white"
                    : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-50"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Tab Panels */}
          {activeTab === "overview" && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                  <h4 className="text-sm font-bold text-slate-900 mb-3">
                    Competitiveness Radar (6 Pillars)
                  </h4>
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <RadarChart data={radarData}>
                        <PolarGrid />
                        <PolarAngleAxis dataKey="subject" tick={{ fontSize: 10 }} />
                        <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                        <Radar
                          name="Score"
                          dataKey="score"
                          stroke="#4f46e5"
                          fill="#6366f1"
                          fillOpacity={0.35}
                        />
                        <Tooltip />
                      </RadarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                  <h4 className="text-sm font-bold text-slate-900 mb-3">
                    Risk Exposure by Category
                  </h4>
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={riskChartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="category" tick={{ fontSize: 10 }} />
                        <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                        <Tooltip />
                        <Bar dataKey="maxScore" name="Peak Risk" fill="#e11d48" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="avgScore" name="Avg Risk" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
                  <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    Key Decision Drivers
                  </h4>
                  <ul className="space-y-2 text-xs text-slate-700 list-disc pl-4">
                    {report.decision.key_reasons.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
                <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
                  <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                    <TrendingUp className="w-4 h-4 text-indigo-600" />
                    Action Plan & Conditions to Win
                  </h4>
                  <ul className="space-y-2 text-xs text-slate-700 list-disc pl-4">
                    {report.decision.conditions_to_win.map((c, i) => (
                      <li key={i}>{c}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          )}

          {activeTab === "eligibility" && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
              <div className="p-4 border-b border-slate-200 bg-slate-50 text-xs text-slate-700">
                {report.eligibility.executive_summary}
              </div>
              <div className="divide-y divide-slate-100">
                {report.eligibility.requirement_assessments.map((item) => (
                  <div key={item.requirement_id} className="p-4 space-y-1.5">
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex items-center gap-2">
                        <VerdictBadge value={item.status} />
                        <span className="text-sm font-semibold text-slate-900">
                          {item.title}
                        </span>
                        <span className="text-[11px] text-slate-400">
                          Page {item.page_number ?? "?"} · {item.category}
                        </span>
                      </div>
                      <span className="text-[11px] font-mono text-slate-400">
                        {item.rule_matched}
                      </span>
                    </div>
                    <p className="text-xs text-slate-600">{item.explanation}</p>
                    {item.company_evidence && (
                      <p className="text-xs text-emerald-700 bg-emerald-50 inline-block px-2 py-0.5 rounded">
                        Evidence: {item.company_evidence}
                      </p>
                    )}
                    {item.missing_evidence?.length > 0 && (
                      <p className="text-xs text-amber-700 bg-amber-50 inline-block px-2 py-0.5 rounded ml-2">
                        Missing: {item.missing_evidence.join(", ")}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === "risks" && (
            <div className="space-y-3">
              {report.risks.risk_register.map((risk, idx) => (
                <div
                  key={idx}
                  className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-2"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <ShieldAlert className="w-4 h-4 text-rose-600" />
                      <span className="text-sm font-bold text-slate-900">{risk.title}</span>
                      <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-600 text-[11px] uppercase font-semibold">
                        {risk.category}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-slate-600">
                        Score: {risk.risk_score}/100
                      </span>
                      <VerdictBadge value={risk.severity} />
                    </div>
                  </div>
                  <p className="text-xs text-slate-700">{risk.description}</p>
                  <p className="text-xs text-indigo-700 bg-indigo-50 px-3 py-2 rounded-lg">
                    <strong>Mitigation:</strong> {risk.mitigation}
                  </p>
                  <p className="text-[11px] text-slate-400">
                    Evidence Ref: {risk.evidence_reference}
                  </p>
                </div>
              ))}
            </div>
          )}

          {activeTab === "competitiveness" && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
                <h4 className="text-sm font-bold text-slate-900">Pricing & Margin Guidance</h4>
                <div className="space-y-2 text-xs">
                  <div className="flex justify-between py-1.5 border-b border-slate-100">
                    <span className="text-slate-500">Competitive Tier</span>
                    <span className="font-bold text-slate-900">
                      {report.competitiveness.competitive_tier}
                    </span>
                  </div>
                  <div className="flex justify-between py-1.5 border-b border-slate-100">
                    <span className="text-slate-500">Estimated Contract Value</span>
                    <span className="font-bold text-slate-900">
                      {report.competitiveness.pricing_intelligence.estimated_contract_value
                        ? `${report.competitiveness.pricing_intelligence.currency} ${report.competitiveness.pricing_intelligence.estimated_contract_value.toLocaleString()}`
                        : "Not detected"}
                    </span>
                  </div>
                  <div className="flex justify-between py-1.5 border-b border-slate-100">
                    <span className="text-slate-500">Recommended Margin</span>
                    <span className="font-bold text-emerald-700">
                      {report.competitiveness.pricing_intelligence.recommended_margin_pct}%
                    </span>
                  </div>
                  <div className="flex justify-between py-1.5">
                    <span className="text-slate-500">Pricing Posture</span>
                    <span className="font-semibold text-indigo-700">
                      {report.competitiveness.pricing_intelligence.pricing_posture}
                    </span>
                  </div>
                </div>
                <p className="text-[11px] text-slate-500 bg-slate-50 p-3 rounded-lg">
                  {report.decision.historical_calibration.calibration_note}
                </p>
              </div>

              <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm lg:col-span-2">
                <h4 className="text-sm font-bold text-slate-900 mb-3">
                  Weighted Dimension Breakdown
                </h4>
                <div className="space-y-3">
                  {report.competitiveness.dimension_breakdown.map((dim) => (
                    <div key={dim.dimension} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span className="font-medium text-slate-700">
                          {dim.label} ({Math.round(dim.weight * 100)}% weight)
                        </span>
                        <span className="font-bold text-slate-900">{dim.score}/100</span>
                      </div>
                      <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-indigo-600 rounded-full"
                          style={{ width: `${dim.score}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === "ai" && (
            <div className="space-y-6">
              <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                    <Bot className="w-4 h-4 text-indigo-600" />
                    AI-Generated Reasoning & Synthesis
                  </h4>
                  <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-indigo-50 text-indigo-700">
                    Mode: {report.explanation.generation_mode}
                  </span>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs text-slate-700">
                  <div className="p-4 rounded-lg bg-slate-50">
                    <p className="font-bold text-slate-900 mb-1">Eligibility Reasoning</p>
                    <p>{report.explanation.eligibility_explanation}</p>
                  </div>
                  <div className="p-4 rounded-lg bg-slate-50">
                    <p className="font-bold text-slate-900 mb-1">Risk Reasoning</p>
                    <p>{report.explanation.risk_explanation}</p>
                  </div>
                  <div className="p-4 rounded-lg bg-slate-50">
                    <p className="font-bold text-slate-900 mb-1">Competitiveness Reasoning</p>
                    <p>{report.explanation.competitiveness_explanation}</p>
                  </div>
                  <div className="p-4 rounded-lg bg-slate-50">
                    <p className="font-bold text-slate-900 mb-1">Final Verdict Rationale</p>
                    <p>{report.explanation.recommendation_rationale}</p>
                  </div>
                </div>
              </div>

              <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
                <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-600" />
                  <h4 className="text-sm font-bold text-slate-900">
                    Traceable Evidence Citations
                  </h4>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                      <tr>
                        <th className="px-4 py-3">Pillar</th>
                        <th className="px-4 py-3">Topic</th>
                        <th className="px-4 py-3">Source Reference</th>
                        <th className="px-4 py-3">Evidence / Metric</th>
                        <th className="px-4 py-3">Impact</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {report.explanation.evidence_citations.map((c, idx) => (
                        <tr key={idx}>
                          <td className="px-4 py-3 uppercase font-semibold text-slate-500">
                            {c.pillar}
                          </td>
                          <td className="px-4 py-3 font-medium text-slate-900">{c.topic}</td>
                          <td className="px-4 py-3 text-slate-600">{c.reference}</td>
                          <td className="px-4 py-3 text-slate-700">{c.quote_or_metric}</td>
                          <td className="px-4 py-3">
                            <VerdictBadge value={c.impact} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
