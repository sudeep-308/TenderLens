export function VerdictBadge({ value }) {
  const normalized = (value || "").toUpperCase();
  const styles = {
    BID: "bg-emerald-50 text-emerald-700 border-emerald-200",
    PASS: "bg-emerald-50 text-emerald-700 border-emerald-200",
    READY: "bg-emerald-50 text-emerald-700 border-emerald-200",
    "NO-BID": "bg-rose-50 text-rose-700 border-rose-200",
    FAIL: "bg-rose-50 text-rose-700 border-rose-200",
    CRITICAL: "bg-rose-50 text-rose-700 border-rose-200",
    HIGH: "bg-orange-50 text-orange-700 border-orange-200",
    REVIEW_REQUIRED: "bg-amber-50 text-amber-700 border-amber-200",
    "REVIEW REQUIRED": "bg-amber-50 text-amber-700 border-amber-200",
    REVIEW: "bg-amber-50 text-amber-700 border-amber-200",
    PARTIAL: "bg-amber-50 text-amber-700 border-amber-200",
    MEDIUM: "bg-amber-50 text-amber-700 border-amber-200",
    LOW: "bg-slate-100 text-slate-700 border-slate-200",
  };

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
        styles[normalized] || "bg-slate-100 text-slate-700 border-slate-200"
      }`}
    >
      {normalized.replace("_", " ")}
    </span>
  );
}

export function KpiCard({ title, value, subtitle, icon: Icon, accent = "indigo" }) {
  const accents = {
    indigo: "bg-indigo-50 text-indigo-600",
    emerald: "bg-emerald-50 text-emerald-600",
    amber: "bg-amber-50 text-amber-600",
    rose: "bg-rose-50 text-rose-600",
    slate: "bg-slate-100 text-slate-700",
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            {title}
          </p>
          <p className="mt-2 text-2xl font-bold text-slate-900">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={`p-2.5 rounded-lg ${accents[accent] || accents.indigo}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
    </div>
  );
}
