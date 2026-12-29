import { useEffect, useState } from "react";
import { ArrowLeft } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { fetchJobDetail, upsertApplication } from "../api/engines";
import { extractErrorMessage } from "../api/client";
import { AppLayout } from "../components/Layout";

export function JobDetailPage() {
  const { jobId } = useParams();
  const [job, setJob] = useState<any | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!jobId) return;
    fetchJobDetail(jobId)
      .then(setJob)
      .catch((e) => setErr(extractErrorMessage(e)));
  }, [jobId]);

  const handleTrack = async () => {
    if (!jobId) return;
    try {
      await upsertApplication({ job_id: jobId, status: "applied" });
      setMsg("Added to your internal application tracker.");
    } catch (e) {
      setErr(extractErrorMessage(e));
    }
  };

  return (
    <AppLayout>
      <div className="space-y-5">
        <Link to="/industry" className="inline-flex items-center gap-1 text-sm text-[#ff8585]">
          <ArrowLeft className="h-4 w-4" /> Back to Opportunity Hub
        </Link>
        {err && <div className="rounded-lg bg-red-500/10 p-3 text-sm text-red-300">{err}</div>}
        {msg && <div className="rounded-lg bg-emerald-500/10 p-3 text-sm text-emerald-300">{msg}</div>}
        {job && (
          <div className="rc-card space-y-4 rounded-xl p-6">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h1 className="text-2xl font-bold text-white">{job.job_title}</h1>
                <p className="text-sm text-zinc-400">
                  {job.company_name} · {job.location} · {job.opportunity_type.replace("_", " ")}
                </p>
              </div>
              <button onClick={() => void handleTrack()} className="rc-btn-primary text-sm">
                Save to Tracker
              </button>
            </div>
            <p className="text-sm leading-relaxed text-zinc-300">{job.raw_description}</p>
            <div>
              <h2 className="text-sm font-semibold text-white">Key Skills</h2>
              <div className="mt-2 flex flex-wrap gap-2">
                {job.skills.map((s: any) => (
                  <span
                    key={s.skill_id}
                    className={`rounded-full px-3 py-1 text-xs font-medium ${
                      s.requirement_type === "required"
                        ? "bg-[#ff6363]/15 text-[#ffb3b3]"
                        : "bg-white/[0.07] text-zinc-300"
                    }`}
                  >
                    {s.skill_name} · {s.requirement_type === "required" ? "Required" : "Preferred"}
                  </span>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
}
