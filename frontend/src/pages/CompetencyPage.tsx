import { useEffect, useState } from "react";
import { BarChart3, FileSearch, Layers, ShieldCheck } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  createGapReport,
  extractSkillsText,
  fetchCareerRoles,
  fetchCompetencyHeatmap,
  fetchLatestGapReport,
  fetchMySkills,
  fetchSkillsTaxonomy,
  updateMySkills,
} from "../api/engines";
import { extractErrorMessage } from "../api/client";
import { AppLayout } from "../components/Layout";

type Tab = "gaps" | "extract" | "skills" | "heatmap";

export function CompetencyPage() {
  const [tab, setTab] = useState<Tab>("gaps");
  const [roles, setRoles] = useState<any[]>([]);
  const [selectedRoleId, setSelectedRoleId] = useState("");
  const [gapReport, setGapReport] = useState<any | null>(null);
  const [taxonomy, setTaxonomy] = useState<any[]>([]);
  const [mySkills, setMySkills] = useState<any[]>([]);
  const [heatmap, setHeatmap] = useState<any[]>([]);
  const [extractText, setExtractText] = useState(
    "Built a full-stack ML dashboard using Python, FastAPI, SQL, PostgreSQL, Pandas, Scikit-learn, React, TypeScript, and Docker."
  );
  const [saveEvidence, setSaveEvidence] = useState(true);
  const [extracted, setExtracted] = useState<any[] | null>(null);
  const [pickSkillId, setPickSkillId] = useState("");
  const [pickLevel, setPickLevel] = useState(3);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const loadAll = async () => {
    const [r, t, ms, gr, hm] = await Promise.all([
      fetchCareerRoles(),
      fetchSkillsTaxonomy(),
      fetchMySkills(),
      fetchLatestGapReport(),
      fetchCompetencyHeatmap(),
    ]);
    setRoles(r);
    if (r.length && !selectedRoleId) setSelectedRoleId(r[0].id);
    setTaxonomy(t);
    if (t.length && !pickSkillId) setPickSkillId(t[0].id);
    setMySkills(ms);
    setGapReport(gr);
    setHeatmap(hm);
  };

  useEffect(() => {
    void loadAll().catch((e) => setErr(extractErrorMessage(e)));
  }, []);

  const handleRunGap = async () => {
    if (!selectedRoleId) return;
    setErr(null);
    setMsg(null);
    try {
      const rep = await createGapReport(selectedRoleId);
      setGapReport(rep);
      setMsg(`Skill gap report computed (${rep.readiness_pct}% readiness).`);
    } catch (e) {
      setErr(extractErrorMessage(e));
    }
  };

  const handleExtract = async () => {
    setErr(null);
    setMsg(null);
    try {
      const res = await extractSkillsText(extractText, saveEvidence);
      setExtracted(res.skills);
      if (saveEvidence) {
        await loadAll();
        setMsg(`Found ${res.count} skills (${res.saved_as_evidence_count} added to your profile).`);
      } else {
        setMsg(`Found ${res.count} matching skills.`);
      }
    } catch (e) {
      setErr(extractErrorMessage(e));
    }
  };

  const handleSaveSkill = async () => {
    if (!pickSkillId) return;
    setErr(null);
    try {
      const updated = await updateMySkills([
        { skill_id: pickSkillId, reported_proficiency: pickLevel },
      ]);
      setMySkills(updated);
      setMsg("Skill saved. Complete a quiz anytime to verify it.");
    } catch (e) {
      setErr(extractErrorMessage(e));
    }
  };

  const radarData = (gapReport?.gap_items || []).slice(0, 8).map((item: any) => ({
    skill: item.skill_name.length > 14 ? `${item.skill_name.slice(0, 12)}…` : item.skill_name,
    Required: item.required_proficiency,
    Current: item.effective_proficiency,
  }));

  const barData = (gapReport?.gap_items || []).slice(0, 8).map((item: any) => ({
    skill: item.skill_name.length > 14 ? `${item.skill_name.slice(0, 12)}…` : item.skill_name,
    Gap: item.gap,
    Priority: item.priority_score,
  }));

  const tabs: Array<{ id: Tab; label: string; icon: any }> = [
    { id: "gaps", label: "Gap Dashboard", icon: BarChart3 },
    { id: "extract", label: "Resume & Text Scanner", icon: FileSearch },
    { id: "skills", label: "My Skills", icon: ShieldCheck },
    { id: "heatmap", label: "Role Comparison", icon: Layers },
  ];

  const statusLabel = (s: string) => {
    if (s === "verified") return "Verified";
    if (s === "evidenced") return "From Resume";
    if (s === "unverified") return "Self-rated";
    return "Not started";
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Skill Gap Analysis</h1>
          <p className="mt-1 text-sm text-zinc-400">
            Compare your current level against any target role and see which skills to focus on next.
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

        {tab === "gaps" && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center gap-3 rounded-xl border border-white/[0.08] bg-white/[0.04] p-4">
              <select
                value={selectedRoleId}
                onChange={(e) => setSelectedRoleId(e.target.value)}
                className="rounded-lg border border-white/15 px-3 py-2 text-sm"
              >
                {roles.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title}
                  </option>
                ))}
              </select>
              <button
                onClick={handleRunGap}
                className="rounded-lg bg-[#ff6363] px-4 py-2 text-sm font-semibold text-white hover:bg-[#f05050]"
              >
                Analyze Skill Gaps
              </button>
              {gapReport && (
                <span className="ml-auto rounded-full bg-[#ff6363]/15 px-3 py-1 text-sm font-bold text-[#ff8585]">
                  Readiness: {gapReport.readiness_pct}%
                </span>
              )}
            </div>

            {gapReport ? (
              <>
                <div className="grid gap-4 lg:grid-cols-2">
                  <div className="rounded-xl border border-white/[0.08] bg-white/[0.04] p-4">
                    <h3 className="mb-2 text-sm font-semibold text-white">
                      Current vs Required Proficiency (1–5)
                    </h3>
                    <div className="h-72">
                      <ResponsiveContainer width="100%" height="100%">
                        <RadarChart data={radarData}>
                          <PolarGrid />
                          <PolarAngleAxis dataKey="skill" tick={{ fontSize: 11 }} />
                          <Radar name="Required" dataKey="Required" stroke="#ff6363" fill="#ff6363" fillOpacity={0.2} />
                          <Radar name="Current" dataKey="Current" stroke="#34d399" fill="#34d399" fillOpacity={0.35} />
                          <Legend />
                          <Tooltip />
                        </RadarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                  <div className="rounded-xl border border-white/[0.08] bg-white/[0.04] p-4">
                    <h3 className="mb-2 text-sm font-semibold text-white">
                      Top Skill Gaps & Priority Score
                    </h3>
                    <div className="h-72">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={barData}>
                          <CartesianGrid strokeDasharray="3 3" />
                          <XAxis dataKey="skill" tick={{ fontSize: 10 }} />
                          <YAxis />
                          <Tooltip />
                          <Legend />
                          <Bar dataKey="Gap" fill="#fbbf24" />
                          <Bar dataKey="Priority" fill="#ff6363" />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </div>

                <div className="overflow-x-auto rounded-xl border border-white/[0.08] bg-white/[0.04]">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-white/[0.03] text-zinc-400">
                      <tr>
                        <th className="px-4 py-3">Skill</th>
                        <th className="px-4 py-3">Verification</th>
                        <th className="px-4 py-3">Your Level</th>
                        <th className="px-4 py-3">Target Level</th>
                        <th className="px-4 py-3">Gap</th>
                        <th className="px-4 py-3">Priority</th>
                        <th className="px-4 py-3">Suggested Next Step</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/[0.06]">
                      {gapReport.gap_items.map((item: any) => (
                        <tr key={item.skill_id}>
                          <td className="px-4 py-2.5 font-medium text-white">{item.skill_name}</td>
                          <td className="px-4 py-2.5">
                            <span
                              className={`rounded-full px-2 py-0.5 font-medium ${
                                item.verification_status === "verified"
                                  ? "bg-emerald-500/10 text-emerald-300"
                                  : item.verification_status === "evidenced"
                                    ? "bg-sky-500/10 text-sky-300"
                                    : "bg-amber-500/10 text-amber-300"
                              }`}
                            >
                              {statusLabel(item.verification_status)}
                            </span>
                          </td>
                          <td className="px-4 py-2.5">{item.effective_proficiency}</td>
                          <td className="px-4 py-2.5">{item.required_proficiency}</td>
                          <td className="px-4 py-2.5 font-semibold text-amber-300">{item.gap}</td>
                          <td className="px-4 py-2.5 font-semibold text-[#ff8585]">{item.priority_score}</td>
                          <td className="px-4 py-2.5 text-zinc-400">{item.recommended_intervention}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            ) : (
              <div className="rounded-xl border border-white/[0.08] bg-white/[0.04] p-8 text-center text-sm text-zinc-400">
                Select a target role and click <strong>Analyze Skill Gaps</strong>.
              </div>
            )}
          </div>
        )}

        {tab === "extract" && (
          <div className="space-y-4 rounded-xl border border-white/[0.08] bg-white/[0.04] p-6">
            <h2 className="text-base font-semibold text-white">
              Resume &amp; Project Skill Scanner
            </h2>
            <p className="text-xs text-zinc-400">
              Paste your resume summary, coursework, or project description to detect matching
              career skills automatically.
            </p>
            <textarea
              rows={5}
              value={extractText}
              onChange={(e) => setExtractText(e.target.value)}
              className="w-full rounded-lg border border-white/15 p-3 text-sm"
            />
            <label className="flex items-center gap-2 text-xs text-zinc-300">
              <input
                type="checkbox"
                checked={saveEvidence}
                onChange={(e) => setSaveEvidence(e.target.checked)}
              />
              Add detected skills to my skill profile automatically
            </label>
            <button onClick={handleExtract} className="rc-btn-primary text-sm">
              Scan Skills
            </button>
            {extracted && (
              <div className="flex flex-wrap gap-2 pt-2">
                {extracted.map((m) => (
                  <span
                    key={m.skill_name}
                    className="rounded-full border border-[#ff6363]/30 bg-[#ff6363]/15 px-3 py-1 text-xs font-medium text-[#ffb3b3]"
                  >
                    {m.skill_name}
                  </span>
                ))}
              </div>
            )}
          </div>
        )}

        {tab === "skills" && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-3 rounded-xl border border-white/[0.08] bg-white/[0.04] p-4">
              <select
                value={pickSkillId}
                onChange={(e) => setPickSkillId(e.target.value)}
                className="rounded-lg border border-white/15 px-3 py-2 text-sm"
              >
                {taxonomy.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} ({s.category})
                  </option>
                ))}
              </select>
              <label className="text-xs text-zinc-400">
                Self-rating: <strong>{pickLevel}/5</strong>
                <input
                  type="range"
                  min="1"
                  max="5"
                  step="0.5"
                  value={pickLevel}
                  onChange={(e) => setPickLevel(Number(e.target.value))}
                  className="ml-2 accent-[#ff6363]"
                />
              </label>
              <button
                onClick={handleSaveSkill}
                className="rounded-lg bg-[#ff6363] px-4 py-2 text-sm font-semibold text-white hover:bg-[#f05050]"
              >
                Add Self-Report
              </button>
            </div>
            <div className="overflow-x-auto rounded-xl border border-white/[0.08] bg-white/[0.04]">
              <table className="w-full text-left text-xs">
                <thead className="bg-white/[0.03] text-zinc-400">
                  <tr>
                    <th className="px-4 py-3">Skill</th>
                    <th className="px-4 py-3">Self-rated</th>
                    <th className="px-4 py-3">Quiz Score</th>
                    <th className="px-4 py-3">Active Level</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.06]">
                  {mySkills.map((s) => (
                    <tr key={s.skill_id}>
                      <td className="px-4 py-2.5 font-medium text-white">{s.skill_name}</td>
                      <td className="px-4 py-2.5">{s.reported_proficiency ?? "—"}</td>
                      <td className="px-4 py-2.5">{s.assessed_proficiency ?? "—"}</td>
                      <td className="px-4 py-2.5 font-semibold">{s.effective_proficiency}</td>
                      <td className="px-4 py-2.5">{statusLabel(s.verification_status)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {tab === "heatmap" && (
          <div className="space-y-3 rounded-xl border border-white/[0.08] bg-white/[0.04] p-6">
            <h2 className="text-base font-semibold text-white">
              Cross-Role Readiness Heatmap
            </h2>
            {heatmap.map((row) => (
              <div key={row.role_id} className="space-y-1">
                <div className="flex justify-between text-sm">
                  <span className="font-medium text-zinc-100">{row.role_title}</span>
                  <span className="font-bold text-[#ff8585]">{row.readiness_pct}%</span>
                </div>
                <div className="h-3 w-full overflow-hidden rounded-full bg-white/[0.07]">
                  <div
                    className="h-full rounded-full bg-[#ff6363] transition-all"
                    style={{ width: `${row.readiness_pct}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
