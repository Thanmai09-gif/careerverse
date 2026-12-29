import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { createJob, fetchAdminAnalytics } from "../api/engines";
import { extractErrorMessage } from "../api/client";
import { AppLayout } from "../components/Layout";

export function AdminPage() {
  const [stats, setStats] = useState<any | null>(null);
  const [company, setCompany] = useState("");
  const [title, setTitle] = useState("");
  const [location, setLocation] = useState("Hyderabad");
  const [type, setType] = useState("internship");
  const [desc, setDesc] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    fetchAdminAnalytics()
      .then(setStats)
      .catch((e) => setErr(extractErrorMessage(e)));
  }, []);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      const res = await createJob({
        company_name: company,
        job_title: title,
        location,
        opportunity_type: type,
        raw_description: desc,
      });
      setMsg(
        `Created "${res.job_title}". NLP extracted ${res.parsed_meta.technical_skills.length} tech skills.`
      );
      setCompany("");
      setTitle("");
      setDesc("");
      setStats(await fetchAdminAnalytics());
    } catch (e) {
      setErr(extractErrorMessage(e));
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Placement Admin</h1>
          <p className="mt-1 text-sm text-zinc-400">
            Platform overview and new opportunity publishing.
          </p>
        </div>
        {msg && <div className="rounded-lg bg-emerald-500/10 p-3 text-sm text-emerald-300">{msg}</div>}
        {err && <div className="rounded-lg bg-red-500/10 p-3 text-sm text-red-300">{err}</div>}
        {stats && (
          <div className="grid gap-3 sm:grid-cols-4">
            {Object.entries(stats).map(([k, v]) => (
              <div key={k} className="rounded-xl border border-white/[0.08] bg-white/[0.04] p-4">
                <div className="text-xs uppercase text-zinc-400">{k.replace(/_/g, " ")}</div>
                <div className="mt-1 text-2xl font-bold text-white">{String(v)}</div>
              </div>
            ))}
          </div>
        )}
        <form onSubmit={handleSubmit} className="space-y-3 rounded-xl border border-white/[0.08] bg-white/[0.04] p-6">
          <h2 className="text-base font-semibold text-white">Add Job / Internship Description</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              required
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              placeholder="Company name"
              className="rounded-lg border border-white/15 px-3 py-2 text-sm"
            />
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Job title"
              className="rounded-lg border border-white/15 px-3 py-2 text-sm"
            />
            <input
              required
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="Location"
              className="rounded-lg border border-white/15 px-3 py-2 text-sm"
            />
            <select
              value={type}
              onChange={(e) => setType(e.target.value)}
              className="rounded-lg border border-white/15 px-3 py-2 text-sm"
            >
              <option value="internship">Internship</option>
              <option value="full_time">Full-time</option>
              <option value="research">Research</option>
            </select>
          </div>
          <textarea
            required
            rows={4}
            minLength={20}
            value={desc}
            onChange={(e) => setDesc(e.target.value)}
            placeholder="Paste job description. Include 'Required skills:' and 'Preferred skills:' for best NLP tagging."
            className="w-full rounded-lg border border-white/15 p-3 text-sm"
          />
          <button
            type="submit"
            className="rounded-lg bg-[#ff6363] px-4 py-2 text-sm font-semibold text-white hover:bg-[#f05050]"
          >
            Add & Auto-Parse JD
          </button>
        </form>
      </div>
    </AppLayout>
  );
}
