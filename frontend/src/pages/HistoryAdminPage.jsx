import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Download, Eye, ShieldCheck } from "lucide-react";
import { api } from "../api/client";
import { VerdictBadge } from "../components/ScoreBadge";
import { useAuth } from "../context/AuthContext";

export function HistoryPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    api
      .getHistory()
      .then(setItems)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Decision Intelligence History</h2>
        <p className="text-sm text-slate-500">
          Audit trail of saved Bid / No-Bid evaluations and downloadable PDF decision reports.
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">
          {error}
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <p className="p-8 text-center text-sm text-slate-400">Loading history...</p>
        ) : items.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-400">
            No saved analyses yet. Run one in the Decision Studio.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3">Tender & Company</th>
                  <th className="px-5 py-3">Eligibility</th>
                  <th className="px-5 py-3">Risk</th>
                  <th className="px-5 py-3">Competitiveness</th>
                  <th className="px-5 py-3">Recommendation</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((item) => (
                  <tr key={item.analysis_id} className="hover:bg-slate-50">
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-slate-900">{item.tender_title}</p>
                      <p className="text-xs text-slate-500">{item.company_name}</p>
                    </td>
                    <td className="px-5 py-3.5 text-xs">
                      <VerdictBadge value={item.eligibility_status} />{" "}
                      <span className="ml-1 font-semibold">{item.eligibility_score}</span>
                    </td>
                    <td className="px-5 py-3.5 text-xs font-semibold text-slate-700">
                      {item.overall_risk_score}/100 ({item.risk_level})
                    </td>
                    <td className="px-5 py-3.5 text-xs font-semibold text-slate-700">
                      {item.competitiveness_score}/100
                    </td>
                    <td className="px-5 py-3.5">
                      <VerdictBadge value={item.recommendation} />
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <div className="inline-flex gap-1.5">
                        <button
                          onClick={() => navigate(`/analysis?analysisId=${item.analysis_id}`)}
                          className="p-2 rounded-lg text-slate-600 hover:bg-slate-100"
                          title="Open Full Report"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => api.downloadReportPdf(item.analysis_id)}
                          className="p-2 rounded-lg text-indigo-600 hover:bg-indigo-50"
                          title="Download PDF"
                        >
                          <Download className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export function AdminUsersPage() {
  const { isAdmin } = useAuth();
  const [users, setUsers] = useState([]);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const res = await api.listUsers();
      setUsers(res || []);
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    if (isAdmin) load();
  }, [isAdmin]);

  if (!isAdmin) {
    return (
      <div className="p-6 bg-rose-50 border border-rose-200 rounded-xl text-sm text-rose-700">
        Access Denied: Administrator role required.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <ShieldCheck className="w-6 h-6 text-indigo-600" />
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Role-Based Access Control</h2>
          <p className="text-sm text-slate-500">
            Manage platform user roles (`admin`, `bid_manager`, `analyst`, `viewer`) and account status.
          </p>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">
          {error}
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-5 py-3">User</th>
              <th className="px-5 py-3">Email</th>
              <th className="px-5 py-3">Role</th>
              <th className="px-5 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="px-5 py-3 font-semibold text-slate-900">{u.full_name}</td>
                <td className="px-5 py-3 text-xs text-slate-600">{u.email}</td>
                <td className="px-5 py-3">
                  <select
                    value={u.role}
                    onChange={async (e) => {
                      await api.updateUserRole(u.id, { role: e.target.value });
                      await load();
                    }}
                    className="px-2.5 py-1 text-xs border border-slate-300 rounded-lg"
                  >
                    <option value="admin">admin</option>
                    <option value="bid_manager">bid_manager</option>
                    <option value="analyst">analyst</option>
                    <option value="viewer">viewer</option>
                  </select>
                </td>
                <td className="px-5 py-3">
                  <button
                    onClick={async () => {
                      await api.updateUserRole(u.id, { is_active: !u.is_active });
                      await load();
                    }}
                    className={`px-2.5 py-1 rounded-full text-xs font-semibold ${
                      u.is_active
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-rose-50 text-rose-700"
                    }`}
                  >
                    {u.is_active ? "Active" : "Disabled"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
