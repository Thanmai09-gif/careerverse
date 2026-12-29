import { useEffect, useState } from "react";
import { Bookmark, Briefcase, ClipboardList, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import {
  fetchApplications,
  fetchJobs,
  matchJobs,
  patchApplication,
  toggleSaveJob,
  upsertApplication,
} from "../api/engines";
import { extractErrorMessage } from "../api/client";
import { AppLayout } from "../components/Layout";

type Tab = "match" | "jobs" | "apps";

const STATUSES = ["saved", "applied", "assessment", "interview", "offer", "rejected", "withdrawn"];

export function IndustryHubPage() {
  const [tab, setTab] = useState<Tab>("match");
  const [matches, setMatches] = useState<any[]>([]);
  const [jobs, setJobs] = useState<any[]>([]);
  const [apps, setApps] = useState<any[]>([]);
  const [oppType, setOppType] = useState("");
  const [wReq, setWReq] = useState(0.55);
  const [wPref, setWPref] = useState(0.15);
  const [wSem, setWSem] = useState(0.3);
  const [semanticEnabled, setSemanticEnabled] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const loadBase = async () => {
    const [j, a] = await Promise.all([fetchJobs(), fetchApplications()]);
    setJobs(j);
    setApps(a);
  };

  useEffect(() => {
    void loadBase().catch((e) => setErr(extractErrorMessage(e)));
  }, []);

  const handleRunMatch = async () => {
    setErr(null);
    setMsg(null);
    setBusy(true);
    try {
      const res = await matchJobs({
        w_req: wReq,
        w_pref: wPref,
        w_sem: wSem,
        opportunity_type: oppType || null,
      });
      setMatches(res.matches);
      setSemanticEnabled(res.semantic_enabled);
      setMsg(`Ranked ${res.total_opportunities} opportunities.`);
    } catch (e) {
      setErr(extractErrorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  const handleToggleSave = async (jobId: string) => {
    try {
      await toggleSaveJob(jobId);
      setMatches((prev) =>
        prev.map((m) => (m.job_id === jobId ? { ...m, is_saved: !m.is_saved } : m))
      );
    } catch (e) {
      setErr(extractErrorMessage(e));
    }
  };

  const handleTrackApplied = async (jobId: string) => {
    try {
      await upsertApplication({ job_id: jobId, status: "applied" });
      await loadBase();
      setMsg("Recorded in your internal Application Tracker (no external submission performed).");
    } catch (e) {
      setErr(extractErrorMessage(e));
    }
  };

  const handleStatusChange = async (appId: string, status: string) => {
    try {
      await patchApplication(appId, { status });
      await loadBase();
    } catch (e) {
      setErr(extractErrorMessage(e));
    }
  };

  const tabs: Array<{ id: Tab; label: string; icon: any }> = [
    { id: "match", label: "Best Matches", icon: Sparkles },
    { id: "jobs", label: "All Opportunities", icon: Briefcase },
    { id: "apps", label: `Applications (${apps.length})`, icon: ClipboardList },
  ];

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Opportunity Hub</h1>
          <p className="mt-1 text-sm text-zinc-400">
            Browse internships and entry-level roles ranked by how well they fit your skills.
          </p>
        </div>

        <div className="flex flex-wrap gap-2 border-b border-white/[0.08] pb-2">
          {tabs.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setTab(id)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium ${
                tab === id ? "bg-[#ff6363]/15 text-[#ff8585]" : "text-zinc-400 hover:bg-white/[0.08]/[0.08]"
              }`}
            >
              <Icon className="h-4 w-4" />
              {label}
            </button>
          ))}
        </div>

        {msg && (
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2 text-sm text-emerald-300">
            {msg}
          </div>
        )}
        {err && (
          <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 text-sm text-red-300">
            {err}
          </div>
        )}

        {tab === "match" && (
          <div className="space-y-4">
            <div className="grid gap-3 rounded-xl border border-white/[0.08] bg-white/[0.04] p-4 sm:grid-cols-5">
              <label className="text-xs text-zinc-400">
                Required Skills ({Math.round(wReq * 100)}%)
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={wReq}
                  onChange={(e) => setWReq(Number(e.target.value))}
                  className="mt-1 w-full accent-[#ff6363]"
                />
              </label>
              <label className="text-xs text-zinc-400">
                Preferred Skills ({Math.round(wPref * 100)}%)
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={wPref}
                  onChange={(e) => setWPref(Number(e.target.value))}
                  className="mt-1 w-full accent-[#ff6363]"
                />
              </label>
              <label className="text-xs text-zinc-400">
                Profile Fit ({Math.round(wSem * 100)}%)
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={wSem}
                  onChange={(e) => setWSem(Number(e.target.value))}
                  className="mt-1 w-full accent-[#ff6363]"
                />
              </label>
              <select
                value={oppType}
                onChange={(e) => setOppType(e.target.value)}
                className="rounded-lg border border-white/15 px-3 py-2 text-xs"
              >
                <option value="">All types</option>
                <option value="internship">Internship</option>
                <option value="full_time">Full-time</option>
                <option value="research">Research</option>
              </select>
              <button
                onClick={() => void handleRunMatch()}
                disabled={busy}
                className="rounded-lg bg-[#ff6363] px-4 py-2 text-sm font-semibold text-white hover:bg-[#f05050] disabled:opacity-50"
              >
                {busy ? "Matching…" : "Rank Opportunities"}
              </button>
            </div>

            {semanticEnabled === false && (
              <div className="rounded-lg bg-amber-500/10 px-3 py-2 text-xs text-amber-300">
                Semantic model unavailable; ranking fell back to explicit skill coverage only.
              </div>
            )}

            <div className="space-y-3">
              {matches.map((m) => (
                <div key={m.job_id} className="rounded-xl border border-white/[0.08] bg-white/[0.04] p-5">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <Link
                        to={`/industry/${m.job_id}`}
                        className="text-base font-bold text-white hover:text-[#ff8585]"
                      >
                        {m.job_title}
                      </Link>
                      <div className="text-xs text-zinc-400">
                        {m.company_name} · {m.location} · {m.opportunity_type} ·{" "}
                        <span className="font-medium capitalize text-zinc-300">
                          {m.eligibility_status}
                        </span>
                      </div>
                    </div>
                    <span className="rounded-full bg-[#ff6363]/15 px-3 py-1 text-sm font-bold text-[#ff8585]">
                      {m.match_score}% Match
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-3 text-xs text-zinc-400">
                    <span>Required: <strong>{m.score_breakdown.required_coverage_pct}%</strong></span>
                    <span>Preferred: <strong>{m.score_breakdown.preferred_coverage_pct}%</strong></span>
                    <span>Profile Fit: <strong>{m.score_breakdown.semantic_similarity_pct}%</strong></span>
                  </div>
                  {m.missing_skills?.length > 0 && (
                    <div className="mt-2 text-xs text-amber-300">
                      Missing: {m.missing_skills.join(", ")}
                    </div>
                  )}
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button
                      onClick={() => void handleToggleSave(m.job_id)}
                      className={`inline-flex items-center gap-1 rounded-lg border px-3 py-1.5 text-xs font-medium ${
                        m.is_saved
                          ? "border-[#ff6363]/60 bg-[#ff6363]/15 text-[#ff8585]"
                          : "border-white/15 text-zinc-300"
                      }`}
                    >
                      <Bookmark className="h-3.5 w-3.5" />
                      {m.is_saved ? "Saved" : "Save"}
                    </button>
                    <button
                      onClick={() => void handleTrackApplied(m.job_id)}
                      className="rounded-lg bg-white/15 px-3 py-1.5 text-xs font-medium text-white hover:bg-white/[0.08]/25"
                    >
                      Track as Applied
                    </button>
                    <Link
                      to={`/industry/${m.job_id}`}
                      className="rounded-lg border border-white/15 px-3 py-1.5 text-xs font-medium text-zinc-300 hover:bg-white/[0.08]/[0.06]"
                    >
                      View Parsed JD →
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "jobs" && (
          <div className="grid gap-3 md:grid-cols-2">
            {jobs.map((j) => (
              <Link
                key={j.id}
                to={`/industry/${j.id}`}
                className="rounded-xl border border-white/[0.08] bg-white/[0.04] p-4 transition hover:border-[#ff6363]/40"
              >
                <div className="text-sm font-bold text-white">{j.job_title}</div>
                <div className="text-xs text-zinc-400">
                  {j.company_name} · {j.location} · {j.opportunity_type}
                </div>
                <div className="mt-2 flex flex-wrap gap-1">
                  {j.required_skills.slice(0, 5).map((s: string) => (
                    <span
                      key={s}
                      className="rounded bg-white/[0.07] px-2 py-0.5 text-xs text-zinc-300"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              </Link>
            ))}
          </div>
        )}

        {tab === "apps" && (
          <div className="space-y-3 rounded-xl border border-white/[0.08] bg-white/[0.04] p-6">
            <p className="text-xs text-zinc-400">
              Internal tracking only — CareerVerse does not automatically submit applications to
              external job portals.
            </p>
            {apps.length === 0 ? (
              <p className="text-sm text-zinc-400">No tracked applications yet.</p>
            ) : (
              apps.map((a) => (
                <div
                  key={a.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white/[0.03] px-4 py-3 text-sm"
                >
                  <div>
                    <div className="font-semibold text-white">{a.job_title}</div>
                    <div className="text-xs text-zinc-400">
                      {a.company_name} · Applied: {a.applied_date ?? "—"}
                    </div>
                  </div>
                  <select
                    value={a.status}
                    onChange={(e) => void handleStatusChange(a.id, e.target.value)}
                    className="rounded-lg border border-white/15 bg-white/[0.04] px-2.5 py-1.5 text-xs font-medium capitalize"
                  >
                    {STATUSES.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
