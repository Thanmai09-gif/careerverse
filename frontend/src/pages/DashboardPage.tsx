import { useEffect, useState } from "react";
import { ArrowUpRight, BookOpen, Briefcase, Compass, Layers, Sparkles, UserCircle } from "lucide-react";
import { Link } from "react-router-dom";
import { fetchDashboard } from "../api/engines";
import { AppLayout } from "../components/Layout";
import { TiltCard } from "../components/TiltCard";
import { useAuth } from "../context/AuthContext";

export function DashboardPage() {
  const { user, profile } = useAuth();
  const [dash, setDash] = useState<any | null>(null);

  useEffect(() => {
    fetchDashboard().then(setDash).catch(() => setDash(null));
  }, []);

  const completion = dash?.profile_completion_pct ?? profile?.profile_completion_pct ?? 0;

  return (
    <AppLayout>
      <div className="space-y-6 animate-fade-up">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="mb-2 inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#ff8585]">
              <Sparkles className="h-3 w-3" /> Your Workspace
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-white">
              Welcome back, {profile?.full_name ?? user?.email}
            </h1>
            <p className="mt-1 text-sm text-zinc-400">
              Track your progress and jump into any tool. Press <kbd className="rc-kbd">⌘</kbd>{" "}
              <kbd className="rc-kbd">K</kbd> anytime for quick navigation.
            </p>
          </div>
          <Link to="/profile" className="rc-btn-ghost text-xs">
            Profile · <span className="font-mono text-white">{completion}%</span>
          </Link>
        </div>

        <div className="grid gap-4 md:grid-cols-12">
          <Link to="/career" className="group block md:col-span-7">
            <TiltCard className="flex h-full flex-col justify-between p-6">
              <div className="flex items-center justify-between">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#ff6363]/20 text-[#ff8585]">
                  <Compass className="h-5 w-5" />
                </div>
                <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-zinc-500">
                  DISCOVER <ArrowUpRight className="h-3.5 w-3.5 transition group-hover:text-white" />
                </span>
              </div>
              <div className="mt-5">
                <div className="text-xs font-medium text-zinc-400">Career Intelligence</div>
                <div className="mt-1 text-2xl font-semibold tracking-tight text-white">
                  {dash?.engine1?.top_recommendation
                    ? `${dash.engine1.top_recommendation.title} · ${dash.engine1.top_recommendation.score}%`
                    : "Explore recommended careers"}
                </div>
                <div className="mt-1.5 text-xs text-zinc-500">
                  {dash?.engine1?.aptitude_overall_score != null
                    ? `Latest aptitude score: ${dash.engine1.aptitude_overall_score}%`
                    : "Take the aptitude assessment to personalize your matches"}
                </div>
              </div>
            </TiltCard>
          </Link>

          <Link to="/competencies" className="group block md:col-span-5">
            <TiltCard className="flex h-full flex-col justify-between p-6">
              <div className="flex items-center justify-between">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-500/20 text-indigo-300">
                  <Layers className="h-5 w-5" />
                </div>
                <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-zinc-500">
                  EVALUATE <ArrowUpRight className="h-3.5 w-3.5 transition group-hover:text-white" />
                </span>
              </div>
              <div className="mt-5">
                <div className="text-xs font-medium text-zinc-400">Skill Gap Analysis</div>
                <div className="mt-1 text-2xl font-semibold tracking-tight text-white">
                  {dash?.engine2?.latest_readiness_pct != null
                    ? `${dash.engine2.latest_readiness_pct}% Ready`
                    : `${dash?.engine2?.tracked_skills ?? 0} skills tracked`}
                </div>
                <div className="mt-1.5 text-xs text-zinc-500">
                  {dash?.engine2?.verified_skills ?? 0} verified through quizzes
                </div>
              </div>
            </TiltCard>
          </Link>

          <Link to="/learning" className="group block md:col-span-4">
            <TiltCard className="flex h-full flex-col justify-between p-6">
              <div className="flex items-center justify-between">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-500/20 text-emerald-300">
                  <BookOpen className="h-5 w-5" />
                </div>
                <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-zinc-500">
                  LEARN <ArrowUpRight className="h-3.5 w-3.5 transition group-hover:text-white" />
                </span>
              </div>
              <div className="mt-5">
                <div className="text-xs font-medium text-zinc-400">Learning Studio</div>
                <div className="mt-1 text-xl font-semibold text-white">
                  {dash?.engine3?.documents_uploaded ?? 0} notes · {dash?.engine3?.quizzes_completed ?? 0} quizzes
                </div>
                <div className="mt-1 text-xs text-zinc-500">
                  {dash?.engine3?.average_quiz_accuracy_pct != null
                    ? `Average quiz score: ${dash.engine3.average_quiz_accuracy_pct}%`
                    : "Upload notes to ask questions & practice"}
                </div>
              </div>
            </TiltCard>
          </Link>

          <Link to="/industry" className="group block md:col-span-4">
            <TiltCard className="flex h-full flex-col justify-between p-6">
              <div className="flex items-center justify-between">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-amber-500/20 text-amber-300">
                  <Briefcase className="h-5 w-5" />
                </div>
                <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-zinc-500">
                  MATCH <ArrowUpRight className="h-3.5 w-3.5 transition group-hover:text-white" />
                </span>
              </div>
              <div className="mt-5">
                <div className="text-xs font-medium text-zinc-400">Opportunity Hub</div>
                <div className="mt-1 text-xl font-semibold text-white">
                  {dash?.engine4?.tracked_applications ?? 0} applications
                </div>
                <div className="mt-1 text-xs text-zinc-500">
                  {dash?.engine4?.saved_opportunities ?? 0} saved roles
                </div>
              </div>
            </TiltCard>
          </Link>

          <Link to="/profile" className="group block md:col-span-4">
            <TiltCard className="flex h-full flex-col justify-between p-6">
              <div className="flex items-center justify-between">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-sky-500/20 text-sky-300">
                  <UserCircle className="h-5 w-5" />
                </div>
                <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-zinc-500">
                  PROFILE <ArrowUpRight className="h-3.5 w-3.5 transition group-hover:text-white" />
                </span>
              </div>
              <div className="mt-5">
                <div className="text-xs font-medium text-zinc-400">Profile &amp; Education</div>
                <div className="mt-1 text-xl font-semibold text-white">{completion}% complete</div>
                <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/[0.08]">
                  <div
                    className="h-full rounded-full bg-sky-400 transition-all"
                    style={{ width: `${completion}%` }}
                  />
                </div>
              </div>
            </TiltCard>
          </Link>
        </div>
      </div>
    </AppLayout>
  );
}
