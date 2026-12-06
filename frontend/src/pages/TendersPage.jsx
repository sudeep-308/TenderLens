import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Eye, FileText, RefreshCw, Sparkles, Trash2, UploadCloud } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function TendersPage() {
  const { canWrite, canDelete } = useAuth();
  const [tenders, setTenders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState("");
  const [refNo, setRefNo] = useState("");
  const [org, setOrg] = useState("");
  const navigate = useNavigate();

  const loadTenders = async () => {
    setLoading(true);
    try {
      const res = await api.listTenders();
      setTenders(res.items || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTenders();
  }, []);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a PDF tender file.");
      return;
    }
    setUploading(true);
    setError("");
    try {
      const fd = new FormData();
      fd.append("file", file);
      if (title.trim()) fd.append("title", title.trim());
      if (refNo.trim()) fd.append("reference_number", refNo.trim());
      if (org.trim()) fd.append("issuing_organization", org.trim());

      const created = await api.uploadTender(fd);
      setFile(null);
      setTitle("");
      setRefNo("");
      setOrg("");
      await loadTenders();
      navigate(`/tenders/${created.id}`);
    } catch (err) {
      setError(err.message || "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Tenders & RFP Ingestion</h2>
        <p className="text-sm text-slate-500">
          Upload procurement PDFs to extract page-level text and categorize financial, technical, and eligibility clauses.
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">
          {error}
        </div>
      )}

      {canWrite && (
        <form
          onSubmit={handleUpload}
          className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4"
        >
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <UploadCloud className="w-5 h-5 text-indigo-600" />
            Upload New RFP / Tender PDF
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Tender Title (optional, auto-detected from PDF)"
              className="px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
            <input
              value={refNo}
              onChange={(e) => setRefNo(e.target.value)}
              placeholder="Reference Number (e.g. RFP-2026-04)"
              className="px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
            <input
              value={org}
              onChange={(e) => setOrg(e.target.value)}
              placeholder="Issuing Organization"
              className="px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 pt-1">
            <label className="flex items-center gap-3 px-4 py-3 border-2 border-dashed border-slate-300 rounded-xl cursor-pointer hover:border-indigo-400 bg-slate-50 flex-1 min-w-[260px]">
              <FileText className="w-5 h-5 text-indigo-600 shrink-0" />
              <span className="text-sm text-slate-600 truncate">
                {file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : "Choose a .pdf tender document (max 25 MB)"}
              </span>
              <input
                type="file"
                accept=".pdf,application/pdf"
                className="hidden"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </label>
            <button
              type="submit"
              disabled={uploading || !file}
              className="px-5 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-semibold shadow-sm"
            >
              {uploading ? "Extracting Requirements..." : "Ingest & Extract PDF"}
            </button>
          </div>
        </form>
      )}

      {/* Tender List */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900">
            Ingested Tenders ({tenders.length})
          </h3>
        </div>
        {loading ? (
          <p className="p-8 text-center text-sm text-slate-400">Loading tenders...</p>
        ) : tenders.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-400">
            No tenders uploaded yet. Upload your first RFP PDF above.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3">Tender Title</th>
                  <th className="px-5 py-3">Issuing Org</th>
                  <th className="px-5 py-3">Pages</th>
                  <th className="px-5 py-3">Extracted Clauses</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {tenders.map((t) => (
                  <tr key={t.id} className="hover:bg-slate-50">
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-slate-900">{t.title}</p>
                      <p className="text-xs text-slate-400">
                        {t.reference_number || t.filename}
                      </p>
                    </td>
                    <td className="px-5 py-3.5 text-slate-600 text-xs">
                      {t.issuing_organization || "—"}
                    </td>
                    <td className="px-5 py-3.5 text-slate-600 text-xs">{t.total_pages}</td>
                    <td className="px-5 py-3.5">
                      <div className="flex flex-wrap gap-1.5 text-[11px] font-medium">
                        <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                          {t.requirement_summary.total} total
                        </span>
                        <span className="px-2 py-0.5 rounded bg-indigo-50 text-indigo-700">
                          {t.requirement_summary.financial} fin
                        </span>
                        <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-700">
                          {t.requirement_summary.technical} tech
                        </span>
                        <span className="px-2 py-0.5 rounded bg-amber-50 text-amber-700">
                          {t.requirement_summary.eligibility} elig
                        </span>
                      </div>
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          onClick={() => navigate(`/tenders/${t.id}`)}
                          className="p-2 rounded-lg text-slate-600 hover:bg-slate-100"
                          title="Inspect Requirements"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => navigate(`/analysis?tenderId=${t.id}`)}
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-indigo-50 text-indigo-700 hover:bg-indigo-100 text-xs font-semibold"
                        >
                          <Sparkles className="w-3.5 h-3.5" />
                          Analyze
                        </button>
                        {canWrite && (
                          <button
                            onClick={async () => {
                              await api.reprocessTender(t.id);
                              await loadTenders();
                            }}
                            className="p-2 rounded-lg text-slate-500 hover:bg-slate-100"
                            title="Reprocess PDF"
                          >
                            <RefreshCw className="w-4 h-4" />
                          </button>
                        )}
                        {canDelete && (
                          <button
                            onClick={async () => {
                              await api.deleteTender(t.id);
                              await loadTenders();
                            }}
                            className="p-2 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50"
                            title="Delete Tender"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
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
