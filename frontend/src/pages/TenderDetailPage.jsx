import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, FileText, Search, Sparkles } from "lucide-react";
import { api } from "../api/client";

export default function TenderDetailPage() {
  const { tenderId } = useParams();
  const navigate = useNavigate();
  const [tender, setTender] = useState(null);
  const [category, setCategory] = useState("all");
  const [mandatoryOnly, setMandatoryOnly] = useState(false);
  const [query, setQuery] = useState("");
  const [showText, setShowText] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .getTender(tenderId)
      .then(setTender)
      .catch((err) => setError(err.message));
  }, [tenderId]);

  if (error) {
    return (
      <div className="p-4 rounded-lg bg-rose-50 border border-rose-200 text-sm text-rose-700">
        {error}
      </div>
    );
  }
  if (!tender) {
    return <p className="text-sm text-slate-500">Loading tender details...</p>;
  }

  const filteredReqs = (tender.requirements || []).filter((req) => {
    if (category !== "all" && req.category !== category) return false;
    if (mandatoryOnly && !req.mandatory) return false;
    if (query.trim()) {
      const q = query.toLowerCase();
      return (
        req.title.toLowerCase().includes(q) ||
        req.description.toLowerCase().includes(q)
      );
    }
    return true;
  });

  const catBadge = {
    financial: "bg-indigo-50 text-indigo-700 border-indigo-200",
    technical: "bg-emerald-50 text-emerald-700 border-emerald-200",
    eligibility: "bg-amber-50 text-amber-700 border-amber-200",
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate("/tenders")}
            className="p-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <h2 className="text-xl font-bold text-slate-900">{tender.title}</h2>
            <p className="text-xs text-slate-500">
              {tender.reference_number || tender.filename} · {tender.total_pages} pages ·{" "}
              {tender.requirement_summary.total} extracted requirements
            </p>
          </div>
        </div>

        <button
          onClick={() => navigate(`/analysis?tenderId=${tender.id}`)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold shadow-sm"
        >
          <Sparkles className="w-4 h-4" />
          Open in Decision Studio
        </button>
      </div>

      {/* Category KPI strip */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {[
          { label: "Total Clauses", val: tender.requirement_summary.total },
          { label: "Financial", val: tender.requirement_summary.financial },
          { label: "Technical", val: tender.requirement_summary.technical },
          { label: "Eligibility", val: tender.requirement_summary.eligibility },
          { label: "Mandatory", val: tender.requirement_summary.mandatory },
        ].map((item) => (
          <div key={item.label} className="bg-white border border-slate-200 rounded-xl p-4">
            <p className="text-xs text-slate-500">{item.label}</p>
            <p className="text-xl font-bold text-slate-900 mt-1">{item.val}</p>
          </div>
        ))}
      </div>

      {/* Filter Bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap gap-2">
          {["all", "financial", "technical", "eligibility"].map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize transition-colors ${
                category === cat
                  ? "bg-indigo-600 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {cat}
            </button>
          ))}
          <label className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-700 ml-2">
            <input
              type="checkbox"
              checked={mandatoryOnly}
              onChange={(e) => setMandatoryOnly(e.target.checked)}
            />
            Mandatory only
          </label>
        </div>

        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter clauses..."
              className="pl-8 pr-3 py-1.5 text-xs border border-slate-300 rounded-lg"
            />
          </div>
          <button
            onClick={() => setShowText((s) => !s)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <FileText className="w-3.5 h-3.5" />
            {showText ? "Hide Raw Text" : "View Extracted Text"}
          </button>
        </div>
      </div>

      {showText && (
        <div className="bg-slate-900 text-slate-200 rounded-xl p-5 text-xs font-mono whitespace-pre-wrap max-h-80 overflow-y-auto">
          {tender.extracted_text || "No extracted text stored."}
        </div>
      )}

      {/* Requirement Cards */}
      <div className="space-y-3">
        {filteredReqs.length === 0 ? (
          <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-400">
            No requirements match the selected filters.
          </div>
        ) : (
          filteredReqs.map((req) => (
            <div
              key={req.id}
              className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-2"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold uppercase border ${
                      catBadge[req.category] || "bg-slate-100 text-slate-700"
                    }`}
                  >
                    {req.category}
                  </span>
                  {req.mandatory && (
                    <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-rose-50 text-rose-700 border border-rose-200">
                      Mandatory
                    </span>
                  )}
                  <h4 className="text-sm font-bold text-slate-900">{req.title}</h4>
                </div>
                <div className="flex items-center gap-3 text-xs text-slate-500">
                  <span>Page {req.page_number ?? "?"}</span>
                  <span>Confidence: {Math.round((req.confidence_score || 0) * 100)}%</span>
                </div>
              </div>
              <p className="text-sm text-slate-700 leading-relaxed">{req.description}</p>
              {req.keywords_matched?.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {req.keywords_matched.map((kw) => (
                    <span
                      key={kw}
                      className="px-2 py-0.5 rounded bg-slate-100 text-slate-600 text-[11px]"
                    >
                      #{kw}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
