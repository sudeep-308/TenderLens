import { useEffect, useState } from "react";
import { Award, Briefcase, Building2, Plus, Trash2, Users } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { VerdictBadge } from "../components/ScoreBadge";
import { useAuth } from "../context/AuthContext";

const INITIAL_FORM = {
  name: "",
  registration_number: "",
  industry: "",
  legal_structure: "Private Limited",
  incorporation_year: 2018,
  tax_id: "",
  headquarters_location: "",
  annual_turnover: "",
  turnover_currency: "INR",
  net_worth: "",
  liquid_assets: "",
  credit_limit: "",
  max_emd_capacity: "",
  profitability_margin_pct: 12,
  audited_financials_available: true,
  years_of_experience: 5,
  certifications: "ISO 9001, ISO 27001",
  capabilities: "",
  technical_domains: "Cloud Infrastructure, Cybersecurity, REST APIs",
  tech_stack: "Python, FastAPI, React, PostgreSQL",
  operating_regions: "India",
  delivery_locations: "Bengaluru, Mumbai",
  supports_onsite: true,
  supports_remote: true,
  is_blacklisted: false,
  past_tenders_participated: 0,
  past_tenders_won: 0,
};

export default function CompanyProfilePage() {
  const { activeCompanyId, selectCompany, refreshCompanies, canWrite } = useAuth();
  const [company, setCompany] = useState(null);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState(INITIAL_FORM);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  // Quick sub-resource inputs
  const [certName, setCertName] = useState("");
  const [projForm, setProjForm] = useState({ title: "", contract_value: "", status: "completed", completion_certificate_available: true });
  const [resForm, setResForm] = useState({ role_or_name: "", count: 5, availability_pct: 85 });

  const loadCompany = async (id) => {
    if (!id) {
      setCompany(null);
      setCreating(true);
      return;
    }
    try {
      const detail = await api.getCompany(id);
      setCompany(detail);
      setCreating(false);
      setForm({
        name: detail.name || "",
        registration_number: detail.registration_number || "",
        industry: detail.industry || "",
        legal_structure: detail.legal_structure || "",
        incorporation_year: detail.incorporation_year || "",
        tax_id: detail.tax_id || "",
        headquarters_location: detail.headquarters_location || "",
        annual_turnover: detail.annual_turnover ?? "",
        turnover_currency: detail.turnover_currency || "INR",
        net_worth: detail.net_worth ?? "",
        liquid_assets: detail.liquid_assets ?? "",
        credit_limit: detail.credit_limit ?? "",
        max_emd_capacity: detail.max_emd_capacity ?? "",
        profitability_margin_pct: detail.profitability_margin_pct ?? "",
        audited_financials_available: Boolean(detail.audited_financials_available),
        years_of_experience: detail.years_of_experience ?? "",
        certifications: (detail.certifications || []).join(", "),
        capabilities: detail.capabilities || "",
        technical_domains: (detail.technical_domains || []).join(", "),
        tech_stack: (detail.tech_stack || []).join(", "),
        operating_regions: (detail.operating_regions || []).join(", "),
        delivery_locations: (detail.delivery_locations || []).join(", "),
        supports_onsite: Boolean(detail.supports_onsite),
        supports_remote: Boolean(detail.supports_remote),
        is_blacklisted: Boolean(detail.is_blacklisted),
        past_tenders_participated: detail.past_tenders_participated ?? 0,
        past_tenders_won: detail.past_tenders_won ?? 0,
      });
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadCompany(activeCompanyId);
  }, [activeCompanyId]);

  const toList = (str) =>
    String(str || "")
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  const toNum = (val) => (val === "" || val === null ? null : Number(val));

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMessage("");
    setError("");
    const payload = {
      name: form.name,
      registration_number: form.registration_number || null,
      industry: form.industry || null,
      legal_structure: form.legal_structure || null,
      incorporation_year: toNum(form.incorporation_year),
      tax_id: form.tax_id || null,
      headquarters_location: form.headquarters_location || null,
      annual_turnover: toNum(form.annual_turnover),
      turnover_currency: form.turnover_currency || "INR",
      net_worth: toNum(form.net_worth),
      liquid_assets: toNum(form.liquid_assets),
      credit_limit: toNum(form.credit_limit),
      max_emd_capacity: toNum(form.max_emd_capacity),
      profitability_margin_pct: toNum(form.profitability_margin_pct),
      audited_financials_available: form.audited_financials_available,
      years_of_experience: toNum(form.years_of_experience),
      certifications: toList(form.certifications),
      capabilities: form.capabilities || null,
      technical_domains: toList(form.technical_domains),
      tech_stack: toList(form.tech_stack),
      operating_regions: toList(form.operating_regions),
      delivery_locations: toList(form.delivery_locations),
      supports_onsite: form.supports_onsite,
      supports_remote: form.supports_remote,
      is_blacklisted: form.is_blacklisted,
      past_tenders_participated: Number(form.past_tenders_participated || 0),
      past_tenders_won: Number(form.past_tenders_won || 0),
    };

    try {
      if (creating || !company) {
        const created = await api.createCompany(payload);
        await refreshCompanies();
        selectCompany(created.id);
        setMessage("Company Digital Twin created successfully.");
      } else {
        const updated = await api.updateCompany(company.id, payload);
        setCompany(updated);
        await refreshCompanies();
        setMessage("Company Digital Twin updated.");
      }
    } catch (err) {
      setError(err.message || "Failed to save company profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleAddCert = async (e) => {
    e.preventDefault();
    if (!certName.trim() || !company) return;
    try {
      await api.addCertification(company.id, { name: certName.trim(), is_active: true });
      setCertName("");
      await loadCompany(company.id);
      await refreshCompanies();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddProject = async (e) => {
    e.preventDefault();
    if (!projForm.title.trim() || !company) return;
    try {
      await api.addProject(company.id, {
        title: projForm.title.trim(),
        contract_value: projForm.contract_value ? Number(projForm.contract_value) : null,
        currency: company.turnover_currency || "INR",
        status: projForm.status,
        completion_certificate_available: projForm.completion_certificate_available,
      });
      setProjForm({ title: "", contract_value: "", status: "completed", completion_certificate_available: true });
      await loadCompany(company.id);
      await refreshCompanies();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddResource = async (e) => {
    e.preventDefault();
    if (!resForm.role_or_name.trim() || !company) return;
    try {
      await api.addResource(company.id, {
        resource_type: "human",
        role_or_name: resForm.role_or_name.trim(),
        count: Number(resForm.count || 1),
        availability_pct: Number(resForm.availability_pct || 100),
      });
      setResForm({ role_or_name: "", count: 5, availability_pct: 85 });
      await loadCompany(company.id);
      await refreshCompanies();
    } catch (err) {
      setError(err.message);
    }
  };

  const dimensionChart = company?.twin_summary?.dimension_scores
    ? Object.entries(company.twin_summary.dimension_scores).map(([k, v]) => ({
        dimension: k.replace(/_/g, " "),
        score: v,
      }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Company Digital Twin</h2>
          <p className="text-sm text-slate-500">
            Structured organizational capabilities, financial capacity, certifications, and delivery track record.
          </p>
        </div>
        {canWrite && (
          <button
            onClick={() => {
              setCreating(true);
              setCompany(null);
              setForm(INITIAL_FORM);
              setMessage("");
            }}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-900 text-white text-sm font-medium hover:bg-slate-800"
          >
            <Plus className="w-4 h-4" />
            New Company Profile
          </button>
        )}
      </div>

      {message && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs font-medium text-emerald-700">
          {message}
        </div>
      )}
      {error && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {!creating && company && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase text-slate-500">
                  Digital Twin Readiness
                </span>
                <VerdictBadge value={company.twin_summary.readiness_status} />
              </div>
              <p className="mt-2 text-4xl font-bold text-slate-900">
                {company.twin_summary.completeness_score}%
              </p>
              <div className="mt-4 grid grid-cols-2 gap-3 text-xs">
                <div className="p-2.5 bg-slate-50 rounded-lg">
                  <p className="text-slate-500">Active Certs</p>
                  <p className="font-bold text-slate-800 text-sm">
                    {company.twin_summary.active_certifications_count}
                  </p>
                </div>
                <div className="p-2.5 bg-slate-50 rounded-lg">
                  <p className="text-slate-500">Projects</p>
                  <p className="font-bold text-slate-800 text-sm">
                    {company.twin_summary.completed_projects_count} completed
                  </p>
                </div>
                <div className="p-2.5 bg-slate-50 rounded-lg">
                  <p className="text-slate-500">Workforce</p>
                  <p className="font-bold text-slate-800 text-sm">
                    {company.twin_summary.total_resource_headcount} staff
                  </p>
                </div>
                <div className="p-2.5 bg-slate-50 rounded-lg">
                  <p className="text-slate-500">Win Rate</p>
                  <p className="font-bold text-slate-800 text-sm">
                    {company.twin_summary.win_rate_pct !== null
                      ? `${company.twin_summary.win_rate_pct}%`
                      : "N/A"}
                  </p>
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm lg:col-span-2">
            <h3 className="text-sm font-bold text-slate-900 mb-3">
              Dimension Completeness Breakdown
            </h3>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dimensionChart} layout="vertical" margin={{ left: 30 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <YAxis dataKey="dimension" type="category" width={140} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="score" fill="#4f46e5" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Core Form */}
      <form onSubmit={handleSave} className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-6">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <Building2 className="w-5 h-5 text-indigo-600" />
          <h3 className="text-base font-bold text-slate-900">
            {creating ? "Create New Company Digital Twin" : `Edit Profile: ${company?.name}`}
          </h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Company Name *</label>
            <input
              required
              disabled={!canWrite}
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Registration / CIN</label>
            <input
              disabled={!canWrite}
              value={form.registration_number}
              onChange={(e) => setForm({ ...form, registration_number: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Industry</label>
            <input
              disabled={!canWrite}
              value={form.industry}
              onChange={(e) => setForm({ ...form, industry: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Annual Turnover</label>
            <input
              type="number"
              disabled={!canWrite}
              value={form.annual_turnover}
              onChange={(e) => setForm({ ...form, annual_turnover: e.target.value })}
              placeholder="250000000"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Currency</label>
            <select
              disabled={!canWrite}
              value={form.turnover_currency}
              onChange={(e) => setForm({ ...form, turnover_currency: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            >
              <option value="INR">INR</option>
              <option value="USD">USD</option>
              <option value="EUR">EUR</option>
              <option value="GBP">GBP</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Max EMD / BG Capacity</label>
            <input
              type="number"
              disabled={!canWrite}
              value={form.max_emd_capacity}
              onChange={(e) => setForm({ ...form, max_emd_capacity: e.target.value })}
              placeholder="15000000"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Net Worth</label>
            <input
              type="number"
              disabled={!canWrite}
              value={form.net_worth}
              onChange={(e) => setForm({ ...form, net_worth: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Years of Experience</label>
            <input
              type="number"
              disabled={!canWrite}
              value={form.years_of_experience}
              onChange={(e) => setForm({ ...form, years_of_experience: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Tax ID (GST / PAN / VAT)</label>
            <input
              disabled={!canWrite}
              value={form.tax_id}
              onChange={(e) => setForm({ ...form, tax_id: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div className="md:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Technical Domains (comma-separated)
            </label>
            <input
              disabled={!canWrite}
              value={form.technical_domains}
              onChange={(e) => setForm({ ...form, technical_domains: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Certifications (comma-separated)
            </label>
            <input
              disabled={!canWrite}
              value={form.certifications}
              onChange={(e) => setForm({ ...form, certifications: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div className="md:col-span-3">
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Core Capabilities Statement
            </label>
            <textarea
              rows={2}
              disabled={!canWrite}
              value={form.capabilities}
              onChange={(e) => setForm({ ...form, capabilities: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
        </div>

        <div className="flex flex-wrap gap-6 text-xs font-medium text-slate-700">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              disabled={!canWrite}
              checked={form.audited_financials_available}
              onChange={(e) =>
                setForm({ ...form, audited_financials_available: e.target.checked })
              }
            />
            Audited Financials Available
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              disabled={!canWrite}
              checked={form.supports_onsite}
              onChange={(e) => setForm({ ...form, supports_onsite: e.target.checked })}
            />
            Supports Onsite Delivery
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              disabled={!canWrite}
              checked={form.is_blacklisted}
              onChange={(e) => setForm({ ...form, is_blacklisted: e.target.checked })}
            />
            Blacklisted / Debarred Flag
          </label>
        </div>

        {canWrite && (
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold rounded-lg"
            >
              {saving ? "Saving..." : creating ? "Create Company Twin" : "Save Profile Changes"}
            </button>
          </div>
        )}
      </form>

      {/* Sub-resource Panels */}
      {!creating && company && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Certifications */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
            <div className="flex items-center gap-2 font-bold text-sm text-slate-900">
              <Award className="w-4 h-4 text-indigo-600" />
              Structured Certifications
            </div>
            <div className="space-y-2">
              {company.certification_records.map((c) => (
                <div key={c.id} className="flex items-center justify-between p-2.5 bg-slate-50 rounded-lg text-xs">
                  <span className="font-medium text-slate-800">{c.name}</span>
                  {canWrite && (
                    <button
                      onClick={async () => {
                        await api.deleteCertification(company.id, c.id);
                        await loadCompany(company.id);
                      }}
                      className="text-slate-400 hover:text-rose-600"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              ))}
            </div>
            {canWrite && (
              <form onSubmit={handleAddCert} className="flex gap-2 pt-2">
                <input
                  value={certName}
                  onChange={(e) => setCertName(e.target.value)}
                  placeholder="e.g. SOC 2 Type II"
                  className="flex-1 px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg"
                />
                <button className="px-3 py-1.5 bg-indigo-600 text-white text-xs font-semibold rounded-lg">
                  Add
                </button>
              </form>
            )}
          </div>

          {/* Projects */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
            <div className="flex items-center gap-2 font-bold text-sm text-slate-900">
              <Briefcase className="w-4 h-4 text-emerald-600" />
              Project Track Record
            </div>
            <div className="space-y-2">
              {company.projects.map((p) => (
                <div key={p.id} className="flex items-center justify-between p-2.5 bg-slate-50 rounded-lg text-xs">
                  <div className="min-w-0">
                    <p className="font-semibold text-slate-800 truncate">{p.title}</p>
                    <p className="text-slate-500">
                      {p.status} · {p.contract_value ? `${p.currency} ${p.contract_value.toLocaleString()}` : "Value N/A"}
                    </p>
                  </div>
                  {canWrite && (
                    <button
                      onClick={async () => {
                        await api.deleteProject(company.id, p.id);
                        await loadCompany(company.id);
                      }}
                      className="text-slate-400 hover:text-rose-600"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              ))}
            </div>
            {canWrite && (
              <form onSubmit={handleAddProject} className="space-y-2 pt-2">
                <input
                  value={projForm.title}
                  onChange={(e) => setProjForm({ ...projForm, title: e.target.value })}
                  placeholder="Project title"
                  className="w-full px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg"
                />
                <div className="flex gap-2">
                  <input
                    type="number"
                    value={projForm.contract_value}
                    onChange={(e) => setProjForm({ ...projForm, contract_value: e.target.value })}
                    placeholder="Contract value"
                    className="flex-1 px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg"
                  />
                  <button className="px-3 py-1.5 bg-emerald-600 text-white text-xs font-semibold rounded-lg">
                    Add
                  </button>
                </div>
              </form>
            )}
          </div>

          {/* Resources */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
            <div className="flex items-center gap-2 font-bold text-sm text-slate-900">
              <Users className="w-4 h-4 text-amber-600" />
              Delivery Workforce & Resources
            </div>
            <div className="space-y-2">
              {company.resources.map((r) => (
                <div key={r.id} className="flex items-center justify-between p-2.5 bg-slate-50 rounded-lg text-xs">
                  <div>
                    <p className="font-semibold text-slate-800">{r.role_or_name}</p>
                    <p className="text-slate-500">
                      Count: {r.count} · {r.availability_pct}% available
                    </p>
                  </div>
                  {canWrite && (
                    <button
                      onClick={async () => {
                        await api.deleteResource(company.id, r.id);
                        await loadCompany(company.id);
                      }}
                      className="text-slate-400 hover:text-rose-600"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              ))}
            </div>
            {canWrite && (
              <form onSubmit={handleAddResource} className="space-y-2 pt-2">
                <input
                  value={resForm.role_or_name}
                  onChange={(e) => setResForm({ ...resForm, role_or_name: e.target.value })}
                  placeholder="Role (e.g. Cloud Security Engineers)"
                  className="w-full px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg"
                />
                <div className="flex gap-2">
                  <input
                    type="number"
                    min="1"
                    value={resForm.count}
                    onChange={(e) => setResForm({ ...resForm, count: e.target.value })}
                    className="w-20 px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg"
                  />
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={resForm.availability_pct}
                    onChange={(e) => setResForm({ ...resForm, availability_pct: e.target.value })}
                    className="flex-1 px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg"
                  />
                  <button className="px-3 py-1.5 bg-amber-600 text-white text-xs font-semibold rounded-lg">
                    Add
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
