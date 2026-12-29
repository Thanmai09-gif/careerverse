import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Briefcase,
  Compass,
  CornerDownLeft,
  FileText,
  Layers,
  Search,
  Sparkles,
  UserCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import { TiltCard } from "../components/TiltCard";

const previewRows = [
  { label: "Explore Recommended Careers", meta: "Matched to your strengths", icon: Compass, color: "text-[#ff8585]" },
  { label: "Run Skill Gap Analysis", meta: "See what to learn next", icon: Layers, color: "text-indigo-300" },
  { label: "Study with Your Notes", meta: "Ask questions & quiz yourself", icon: BookOpen, color: "text-emerald-300" },
  { label: "Discover Matching Roles", meta: "Internships & entry-level", icon: Briefcase, color: "text-amber-300" },
];

export function LandingPage() {
  return (
    <div className="rc-beam-bg min-h-screen">
      <div className="rc-grid-overlay" aria-hidden />
      <div className="rc-diagonal-rays" aria-hidden />

      {/* Top Glass Header */}
      <header className="sticky top-0 z-30 border-b border-white/[0.07] bg-[#07080a]/75 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-[#ff6b6b] to-[#c92a42] text-white shadow-rc-glow">
              <Compass className="h-4.5 w-4.5" />
            </div>
            <span className="text-[15px] font-semibold tracking-tight text-white">CareerVerse</span>
          </div>
          <nav className="hidden items-center gap-6 text-xs font-medium text-zinc-400 md:flex">
            <a href="#features" className="transition hover:text-white">Features</a>
            <a href="#how-it-works" className="transition hover:text-white">How It Works</a>
            <Link to="/career" className="transition hover:text-white">Careers</Link>
            <Link to="/competencies" className="transition hover:text-white">Skill Gaps</Link>
            <Link to="/learning" className="transition hover:text-white">Learning</Link>
            <Link to="/industry" className="transition hover:text-white">Opportunities</Link>
          </nav>
          <div className="flex items-center gap-2.5">
            <Link to="/auth?mode=login" className="rc-btn-ghost !py-1.5 text-xs">
              Sign in
            </Link>
            <Link to="/auth?mode=register" className="rc-btn-primary !py-1.5 text-xs">
              Get started
            </Link>
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto max-w-6xl px-6 pb-24 pt-14 sm:pt-20">
        {/* Hero */}
        <section className="mx-auto max-w-3xl text-center">
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.04] px-3.5 py-1 text-xs font-medium text-zinc-300 backdrop-blur">
            <Sparkles className="h-3.5 w-3.5 text-[#ff7e7e]" />
            From Career Discovery to Industry Readiness
          </div>

          <h1 className="bg-gradient-to-b from-white via-white to-zinc-400 bg-clip-text text-4xl font-bold tracking-tight text-transparent sm:text-6xl sm:leading-[1.06]">
            Your shortcut from
            <br />
            discovery to readiness.
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-zinc-400 sm:text-lg">
            Discover the right career path, uncover skill gaps, learn directly from your own notes,
            and match with internships and roles—all in one focused workspace.
          </p>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link to="/auth?mode=register" className="rc-btn-primary px-6 py-3 text-sm">
              Create free account
              <ArrowRight className="h-4 w-4" />
            </Link>
            <a href="#features" className="rc-btn-ghost px-6 py-3 text-sm">
              Explore features ↓
            </a>
          </div>
        </section>

        {/* Floating 3D Command Window Preview */}
        <section className="mx-auto mt-14 max-w-3xl [perspective:1200px]">
          <div className="rc-window animate-float-slow overflow-hidden rounded-2xl">
            <div className="flex items-center justify-between border-b border-white/[0.08] bg-white/[0.02] px-4 py-3">
              <div className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-white/15" />
                <span className="h-2.5 w-2.5 rounded-full bg-white/15" />
                <span className="h-2.5 w-2.5 rounded-full bg-white/15" />
              </div>
              <div className="flex items-center gap-2 text-xs text-zinc-400">
                <Search className="h-3.5 w-3.5 text-[#ff6363]" />
                <span>What would you like to work on today?</span>
              </div>
              <div className="flex items-center gap-1">
                <kbd className="rc-kbd">⌘</kbd>
                <kbd className="rc-kbd">K</kbd>
              </div>
            </div>
            <div className="divide-y divide-white/[0.05] p-2">
              {previewRows.map((row, idx) => {
                const Icon = row.icon;
                return (
                  <div
                    key={row.label}
                    className={`flex items-center justify-between rounded-lg px-3 py-2.5 text-sm ${
                      idx === 0 ? "bg-white/[0.07] text-white" : "text-zinc-300"
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <Icon className={`h-4 w-4 ${row.color}`} />
                      <span className="font-medium">{row.label}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="hidden text-xs text-zinc-500 sm:inline">{row.meta}</span>
                      {idx === 0 && <CornerDownLeft className="h-3.5 w-3.5 text-zinc-400" />}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* Scroll-Down Side-by-Side Bento Grid */}
        <section id="features" className="mt-24 scroll-mt-20">
          <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#ff8585]">
                Core Capabilities
              </div>
              <h2 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
                Everything you need to become job-ready.
              </h2>
            </div>
            <p className="max-w-sm text-sm text-zinc-400">
              Select any workspace below to begin planning your career path.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-12">
            {/* Row 1 Left — Career Intelligence */}
            <Link to="/career" className="group block md:col-span-7">
              <TiltCard className="flex h-full flex-col justify-between p-6">
                <div>
                  <div className="mb-4 flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#ff6363]/20 text-[#ff8585]">
                      <Compass className="h-5 w-5" />
                    </div>
                    <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-zinc-500">
                      DISCOVER <ArrowUpRight className="h-3.5 w-3.5 transition group-hover:text-white" />
                    </span>
                  </div>
                  <h3 className="text-xl font-semibold text-white">Career Intelligence</h3>
                  <p className="mt-2 max-w-lg text-sm leading-relaxed text-zinc-400">
                    Find roles that genuinely match your skills and aptitude. Explore clear,
                    step-by-step roadmaps built for students entering tech and data careers.
                  </p>
                </div>
                <div className="mt-6 grid gap-2 sm:grid-cols-3">
                  {[
                    ["15 Roles", "Guided roadmaps"],
                    ["40 Questions", "Aptitude assessment"],
                    ["Clear Fit", "Strengths & next steps"],
                  ].map(([k, v]) => (
                    <div
                      key={k}
                      className="rounded-lg border border-white/[0.07] bg-black/35 px-3 py-2.5"
                    >
                      <div className="text-sm font-semibold text-white">{k}</div>
                      <div className="text-[11px] text-zinc-500">{v}</div>
                    </div>
                  ))}
                </div>
              </TiltCard>
            </Link>

            {/* Row 1 Right — Skill Gap Analysis */}
            <Link to="/competencies" className="group block md:col-span-5">
              <TiltCard className="flex h-full flex-col justify-between p-6">
                <div>
                  <div className="mb-4 flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-500/20 text-indigo-300">
                      <Layers className="h-5 w-5" />
                    </div>
                    <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-zinc-500">
                      EVALUATE <ArrowUpRight className="h-3.5 w-3.5 transition group-hover:text-white" />
                    </span>
                  </div>
                  <h3 className="text-xl font-semibold text-white">Skill Gap Analysis</h3>
                  <p className="mt-2 text-sm leading-relaxed text-zinc-400">
                    Scan your resume or project notes, compare your current level against your
                    target role, and see which skills to prioritize first.
                  </p>
                </div>
                <div className="mt-6 space-y-2.5 rounded-lg border border-white/[0.07] bg-black/35 p-3">
                  {[
                    ["Core Skills", "64 career skills", "w-[92%] bg-indigo-400"],
                    ["Verified Skills", "Backed by quizzes", "w-[68%] bg-emerald-400"],
                    ["Priority Focus", "Clear learning order", "w-[46%] bg-amber-400"],
                  ].map(([label, sub, bar]) => (
                    <div key={label} className="space-y-1">
                      <div className="flex justify-between text-[11px]">
                        <span className="text-zinc-200">{label}</span>
                        <span className="text-zinc-500">{sub}</span>
                      </div>
                      <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/[0.07]">
                        <div className={`h-full rounded-full ${bar}`} />
                      </div>
                    </div>
                  ))}
                </div>
              </TiltCard>
            </Link>

            {/* Row 2 Left — Learning Studio */}
            <Link to="/learning" className="group block md:col-span-4">
              <TiltCard className="flex h-full flex-col justify-between p-6">
                <div>
                  <div className="mb-4 flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-500/20 text-emerald-300">
                      <BookOpen className="h-5 w-5" />
                    </div>
                    <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-zinc-500">
                      LEARN <ArrowUpRight className="h-3.5 w-3.5 transition group-hover:text-white" />
                    </span>
                  </div>
                  <h3 className="text-lg font-semibold text-white">Learning Studio</h3>
                  <p className="mt-2 text-xs leading-relaxed text-zinc-400">
                    Upload PDFs, slides, or text notes to ask questions with page citations and
                    practice with tailored quizzes that update your progress automatically.
                  </p>
                </div>
                <div className="mt-5 space-y-1.5 rounded-lg border border-white/[0.07] bg-black/35 p-3 text-[11px]">
                  <div className="flex items-center gap-2 font-medium text-emerald-300">
                    <FileText className="h-3.5 w-3.5" /> lecture_notes.pdf · Ready
                  </div>
                  <div className="text-zinc-400">Answers with page references &amp; quick quizzes</div>
                </div>
              </TiltCard>
            </Link>

            {/* Row 2 Middle — Opportunity Hub */}
            <Link to="/industry" className="group block md:col-span-4">
              <TiltCard className="flex h-full flex-col justify-between p-6">
                <div>
                  <div className="mb-4 flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-amber-500/20 text-amber-300">
                      <Briefcase className="h-5 w-5" />
                    </div>
                    <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-zinc-500">
                      MATCH <ArrowUpRight className="h-3.5 w-3.5 transition group-hover:text-white" />
                    </span>
                  </div>
                  <h3 className="text-lg font-semibold text-white">Opportunity Hub</h3>
                  <p className="mt-2 text-xs leading-relaxed text-zinc-400">
                    Browse internships and entry-level openings ranked by your actual skills, see
                    what is missing, and organize every application in one place.
                  </p>
                </div>
                <div className="mt-5 space-y-1.5 rounded-lg border border-white/[0.07] bg-black/35 p-3 text-[11px]">
                  <div className="flex justify-between">
                    <span className="text-zinc-200">Personalized Matching</span>
                    <span className="font-medium text-amber-300">Best Fit First</span>
                  </div>
                  <div className="flex justify-between text-zinc-500">
                    <span>Application Tracker</span>
                    <span>Saved to Interview</span>
                  </div>
                </div>
              </TiltCard>
            </Link>

            {/* Row 2 Right — Profile & Education */}
            <Link to="/profile" className="group block md:col-span-4">
              <TiltCard className="flex h-full flex-col justify-between p-6">
                <div>
                  <div className="mb-4 flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-sky-500/20 text-sky-300">
                      <UserCircle className="h-5 w-5" />
                    </div>
                    <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-zinc-500">
                      PROFILE <ArrowUpRight className="h-3.5 w-3.5 transition group-hover:text-white" />
                    </span>
                  </div>
                  <h3 className="text-lg font-semibold text-white">Profile &amp; Education</h3>
                  <p className="mt-2 text-xs leading-relaxed text-zinc-400">
                    Keep your degree, branch, GPA, programming languages, and career preferences up
                    to date for sharper recommendations across the platform.
                  </p>
                </div>
                <div className="mt-5 flex flex-wrap gap-1.5 rounded-lg border border-white/[0.07] bg-black/35 p-3">
                  {["Degree & GPA", "Languages", "Industries", "Locations"].map((chip) => (
                    <span
                      key={chip}
                      className="rounded border border-white/10 bg-white/[0.05] px-2 py-0.5 text-[10px] text-zinc-300"
                    >
                      {chip}
                    </span>
                  ))}
                </div>
              </TiltCard>
            </Link>
          </div>
        </section>

        {/* How It Works Strip */}
        <section id="how-it-works" className="mt-16 scroll-mt-20">
          <div className="rc-card rounded-2xl p-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                How It Works
              </span>
              <span className="text-xs text-zinc-500">
                One connected flow from first login to job application
              </span>
            </div>
            <div className="grid gap-3 sm:grid-cols-4">
              {[
                ["01", "Discover", "Career Intelligence", "Identify your strongest role matches"],
                ["02", "Evaluate", "Skill Gap Analysis", "Pinpoint what to improve next"],
                ["03", "Learn", "Learning Studio", "Study notes & verify with quizzes"],
                ["04", "Apply", "Opportunity Hub", "Match & track best-fit openings"],
              ].map(([n, verb, title, desc]) => (
                <div
                  key={n}
                  className="rounded-xl border border-white/[0.07] bg-black/35 px-4 py-3"
                >
                  <div className="font-mono text-[11px] text-[#ff7e7e]">
                    {n} · {verb.toUpperCase()}
                  </div>
                  <div className="mt-1 text-sm font-semibold text-white">{title}</div>
                  <div className="mt-0.5 text-[11px] text-zinc-500">{desc}</div>
                </div>
              ))}
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
