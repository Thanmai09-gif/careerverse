import { useEffect, useState } from "react";
import { Award, ListChecks, Map, Sparkles } from "lucide-react";
import {
  fetchAptitudeQuestions,
  fetchAssessments,
  fetchCareerRoleDetail,
  fetchCareerRoles,
  fetchLatestAptitude,
  fetchRecommendations,
  generateRecommendations,
  submitAptitude,
  submitAssessment,
} from "../api/engines";
import { extractErrorMessage } from "../api/client";
import { AppLayout } from "../components/Layout";

type Tab = "recs" | "roles" | "aptitude" | "assessments";

export function CareerHubPage() {
  const [tab, setTab] = useState<Tab>("recs");
  const [roles, setRoles] = useState<any[]>([]);
  const [selectedRole, setSelectedRole] = useState<any | null>(null);
  const [aptQuestions, setAptQuestions] = useState<any[]>([]);
  const [aptAnswers, setAptAnswers] = useState<Record<string, number>>({});
  const [latestApt, setLatestApt] = useState<any | null>(null);
  const [recs, setRecs] = useState<any[]>([]);
  const [assessments, setAssessments] = useState<any[]>([]);
  const [activeAssess, setActiveAssess] = useState<any | null>(null);
  const [assessAnswers, setAssessAnswers] = useState<Record<string, number>>({});
  const [assessResult, setAssessResult] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      fetchCareerRoles(),
      fetchAptitudeQuestions(),
      fetchLatestAptitude(),
      fetchRecommendations(),
      fetchAssessments(),
    ])
      .then(([r, aq, la, rc, as]) => {
        setRoles(r);
        setAptQuestions(aq);
        setLatestApt(la);
        setRecs(rc);
        setAssessments(as);
      })
      .catch((e) => setErr(extractErrorMessage(e)));
  }, []);

  const handleGenerateRecs = async () => {
    setErr(null);
    setMsg(null);
    setLoading(true);
    try {
      const res = await generateRecommendations(6);
      setRecs(res.recommendations);
      setMsg(`Updated your top ${res.recommendations.length} recommended career paths.`);
    } catch (e) {
      setErr(extractErrorMessage(e));
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitAptitude = async () => {
    setErr(null);
    setMsg(null);
    setLoading(true);
    try {
      const res = await submitAptitude(aptAnswers);
      setLatestApt(res);
      setMsg(`Assessment completed — overall score: ${res.overall_score}%.`);
    } catch (e) {
      setErr(extractErrorMessage(e));
    } finally {
      setLoading(false);
    }
  };

  const handleOpenRole = async (id: string) => {
    try {
      const detail = await fetchCareerRoleDetail(id);
      setSelectedRole(detail);
    } catch (e) {
      setErr(extractErrorMessage(e));
    }
  };

  const handleSubmitAssessment = async () => {
    if (!activeAssess) return;
    setErr(null);
    setLoading(true);
    try {
      const res = await submitAssessment(activeAssess.id, assessAnswers);
      setAssessResult(res);
      setMsg(`You scored ${res.score_pct}% on ${res.title}. Your ${res.skill_domain} skill is now verified.`);
    } catch (e) {
      setErr(extractErrorMessage(e));
    } finally {
      setLoading(false);
    }
  };

  const tabs: Array<{ id: Tab; label: string; icon: any }> = [
    { id: "recs", label: "Recommended Paths", icon: Sparkles },
    { id: "roles", label: "Explore Roles", icon: Map },
    { id: "aptitude", label: "Aptitude Assessment", icon: ListChecks },
    { id: "assessments", label: "Skill Quizzes", icon: Award },
  ];

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">Career Intelligence</h1>
            <p className="mt-1 text-sm text-zinc-400">
              Discover roles tailored to your skills and aptitude, with clear step-by-step roadmaps.
            </p>
          </div>
          <button
            onClick={handleGenerateRecs}
            disabled={loading}
            className="rc-btn-primary text-sm"
          >
            <Sparkles className="h-4 w-4" />
            {loading ? "Updating…" : "Find Best Matches"}
          </button>
        </div>

        <div className="flex flex-wrap gap-2 border-b border-white/[0.08] pb-2">
          {tabs.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setTab(id)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                tab === id
                  ? "bg-[#ff6363]/15 text-[#ff8585]"
                  : "text-zinc-400 hover:bg-white/[0.06] hover:text-white"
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

        {tab === "recs" && (
          <div className="space-y-4">
            {recs.length === 0 ? (
              <div className="rc-card rounded-xl p-8 text-center text-sm text-zinc-400">
                Click <strong className="text-white">Find Best Matches</strong> to see which career
                paths fit your profile best.
              </div>
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {recs.map((rec) => (
                  <div key={rec.id} className="rc-card rounded-xl p-5">
                    <div className="flex items-start justify-between">
                      <div>
                        <span className="text-xs font-medium text-[#ff7e7e]">
                          {rec.domain_category}
                        </span>
                        <h3 className="text-lg font-bold text-white">{rec.career_title}</h3>
                      </div>
                      <span className="rounded-full bg-[#ff6363]/15 px-3 py-1 text-sm font-bold text-[#ff8585]">
                        {rec.suitability_score}% fit
                      </span>
                    </div>
                    <p className="mt-2 text-xs leading-relaxed text-zinc-400">
                      {rec.explanation?.summary}
                    </p>
                    <div className="mt-3 grid grid-cols-2 gap-2 rounded-lg bg-white/[0.04] p-2.5 text-center text-xs">
                      <div>
                        <span className="block text-zinc-400">Skill Match</span>
                        <strong className="text-white">{rec.score_breakdown?.skill_match_pct}%</strong>
                      </div>
                      <div>
                        <span className="block text-zinc-400">Aptitude Fit</span>
                        <strong className="text-white">{rec.score_breakdown?.aptitude_fit_pct}%</strong>
                      </div>
                    </div>
                    {rec.explanation?.missing_competencies?.length > 0 && (
                      <div className="mt-3 text-xs">
                        <span className="font-semibold text-zinc-200">Focus next: </span>
                        <span className="text-zinc-400">
                          {rec.explanation.missing_competencies.slice(0, 4).join(", ")}
                        </span>
                      </div>
                    )}
                    <button
                      onClick={() => {
                        setTab("roles");
                        void handleOpenRole(rec.career_role_id);
                      }}
                      className="mt-3 text-xs font-semibold text-[#ff8585] hover:underline"
                    >
                      View Career Roadmap →
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {tab === "roles" && (
          <div className="grid gap-4 lg:grid-cols-3">
            <div className="space-y-2 lg:col-span-1">
              {roles.map((r) => (
                <button
                  key={r.id}
                  onClick={() => handleOpenRole(r.id)}
                  className={`w-full rounded-lg border p-3 text-left transition ${
                    selectedRole?.id === r.id
                      ? "border-[#ff6363]/60 bg-[#ff6363]/15"
                      : "border-white/[0.08] bg-white/[0.03] hover:bg-white/[0.07]"
                  }`}
                >
                  <div className="text-sm font-semibold text-white">{r.title}</div>
                  <div className="text-xs text-zinc-400">
                    {r.domain_category} · {r.competency_count} skills
                  </div>
                </button>
              ))}
            </div>
            <div className="lg:col-span-2">
              {selectedRole ? (
                <div className="rc-card space-y-5 rounded-xl p-6">
                  <div>
                    <span className="text-xs font-medium text-[#ff7e7e]">
                      {selectedRole.domain_category} · {selectedRole.experience_band}
                    </span>
                    <h2 className="mt-1 text-xl font-bold text-white">{selectedRole.title}</h2>
                    <p className="mt-1 text-sm text-zinc-400">{selectedRole.description}</p>
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-white">Learning Roadmap</h3>
                    <div className="mt-2 space-y-2">
                      {selectedRole.roadmap_stages?.map((st: any) => (
                        <div key={st.stage} className="rounded-lg bg-white/[0.04] p-3 text-sm">
                          <div className="font-semibold text-white">
                            Stage {st.stage}: {st.title}
                          </div>
                          <div className="mt-1 text-xs text-[#ff8585]">
                            Skills: {(st.skills || []).join(", ")}
                          </div>
                          <div className="mt-1 text-xs text-zinc-400">
                            Goal: {st.milestone}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-white">Key Skills</h3>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {selectedRole.competencies?.map((c: any) => (
                        <span
                          key={c.skill_id}
                          className="rounded-full border border-white/[0.08] bg-white/[0.04] px-2.5 py-1 text-xs text-zinc-300"
                        >
                          {c.skill_name} (Level {c.required_proficiency}/5)
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="rc-card rounded-xl p-8 text-center text-sm text-zinc-400">
                  Select any role on the left to inspect its required skills and learning roadmap.
                </div>
              )}
            </div>
          </div>
        )}

        {tab === "aptitude" && (
          <div className="space-y-4">
            {latestApt && (
              <div className="rc-card rounded-xl p-4">
                <div className="text-sm font-semibold text-white">
                  Latest Score: {latestApt.overall_score}%
                </div>
                <div className="mt-2 flex flex-wrap gap-2 text-xs text-zinc-300">
                  {Object.entries(latestApt.dimension_scores || {}).map(([k, v]) => (
                    <span key={k} className="rounded-full bg-white/[0.07] px-3 py-1 capitalize">
                      {k.replace("_", " ")}: <strong className="text-white">{String(v)}%</strong>
                    </span>
                  ))}
                </div>
              </div>
            )}
            <div className="rc-card space-y-4 rounded-xl p-6">
              <p className="text-xs text-zinc-400">
                Answer the questions below to personalize your career recommendations.
              </p>
              {aptQuestions.slice(0, 15).map((q, idx) => (
                <div key={q.id} className="border-b border-white/[0.06] pb-3">
                  <div className="text-sm font-medium text-white">
                    {idx + 1}.{" "}
                    <span className="text-xs capitalize text-zinc-400">
                      [{q.dimension.replace("_", " ")}]
                    </span>{" "}
                    {q.question_text}
                  </div>
                  <div className="mt-2 grid gap-2 sm:grid-cols-2">
                    {q.options.map((opt: string, oIdx: number) => (
                      <label
                        key={oIdx}
                        className="flex cursor-pointer items-center gap-2 rounded-lg border border-white/[0.08] px-3 py-2 text-xs text-zinc-300 transition hover:bg-white/[0.06]"
                      >
                        <input
                          type="radio"
                          name={q.id}
                          checked={aptAnswers[q.id] === oIdx}
                          onChange={() => setAptAnswers((p) => ({ ...p, [q.id]: oIdx }))}
                        />
                        {opt}
                      </label>
                    ))}
                  </div>
                </div>
              ))}
              <button
                onClick={handleSubmitAptitude}
                disabled={loading || Object.keys(aptAnswers).length === 0}
                className="rc-btn-primary text-sm"
              >
                Submit Assessment ({Object.keys(aptAnswers).length} answered)
              </button>
            </div>
          </div>
        )}

        {tab === "assessments" && (
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {assessments.map((a) => (
                <div key={a.id} className="rc-card rounded-xl p-4">
                  <div className="text-xs font-medium text-[#ff7e7e]">{a.skill_domain}</div>
                  <div className="mt-1 text-sm font-bold text-white">{a.title}</div>
                  <div className="mt-1 text-xs capitalize text-zinc-400">
                    {a.question_count} questions · {a.difficulty}
                  </div>
                  <button
                    onClick={() => {
                      setActiveAssess(a);
                      setAssessAnswers({});
                      setAssessResult(null);
                    }}
                    className="rc-btn-ghost mt-3 !py-1.5 text-xs"
                  >
                    Start Quiz
                  </button>
                </div>
              ))}
            </div>

            {activeAssess && (
              <div className="rc-card space-y-4 rounded-xl p-6">
                <h3 className="text-base font-bold text-white">{activeAssess.title}</h3>
                {activeAssess.questions.map((q: any) => (
                  <div key={q.idx} className="border-b border-white/[0.06] pb-3">
                    <div className="text-sm font-medium text-white">
                      {q.idx + 1}. {q.q}
                    </div>
                    <div className="mt-2 grid gap-2 sm:grid-cols-2">
                      {q.options.map((opt: string, oi: number) => (
                        <label
                          key={oi}
                          className="flex cursor-pointer items-center gap-2 rounded-lg border border-white/[0.08] px-3 py-2 text-xs text-zinc-300 hover:bg-white/[0.06]"
                        >
                          <input
                            type="radio"
                            name={`tq-${q.idx}`}
                            checked={assessAnswers[String(q.idx)] === oi}
                            onChange={() =>
                              setAssessAnswers((p) => ({ ...p, [String(q.idx)]: oi }))
                            }
                          />
                          {opt}
                        </label>
                      ))}
                    </div>
                  </div>
                ))}
                <button
                  onClick={handleSubmitAssessment}
                  disabled={loading}
                  className="rc-btn-primary text-sm"
                >
                  Submit Quiz
                </button>
                {assessResult?.skill_update && (
                  <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
                    <strong>Skill Verified:</strong> {assessResult.skill_update.skill_name} updated
                    from {assessResult.skill_update.previous_proficiency} to{" "}
                    <strong>{assessResult.skill_update.new_proficiency}/5</strong>.
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
