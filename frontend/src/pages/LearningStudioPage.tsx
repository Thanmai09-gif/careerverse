import { useEffect, useState } from "react";
import { BookOpen, FileUp, MessageSquare, Trash2, TrendingUp } from "lucide-react";
import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  askRagTutor,
  deleteDocument,
  fetchDocuments,
  fetchLearningProgress,
  fetchLearningStatus,
  fetchQuizQuestions,
  fetchQuizzes,
  fetchSkillsTaxonomy,
  generateQuiz,
  submitQuiz,
  uploadDocument,
} from "../api/engines";
import { extractErrorMessage } from "../api/client";
import { AppLayout } from "../components/Layout";

type Tab = "docs" | "chat" | "quiz" | "progress";

export function LearningStudioPage() {
  const [tab, setTab] = useState<Tab>("docs");
  const [engineStatus, setEngineStatus] = useState<any>(null);
  const [docs, setDocs] = useState<any[]>([]);
  const [skills, setSkills] = useState<any[]>([]);
  const [quizzes, setQuizzes] = useState<any[]>([]);
  const [progress, setProgress] = useState<any>(null);
  const [selectedDocId, setSelectedDocId] = useState("");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<any[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [quizSkillId, setQuizSkillId] = useState("");
  const [quizDiff, setQuizDiff] = useState("medium");
  const [activeQuiz, setActiveQuiz] = useState<any | null>(null);
  const [quizAnswers, setQuizAnswers] = useState<Record<string, number>>({});
  const [quizResult, setQuizResult] = useState<any | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const loadAll = async () => {
    const [st, d, sk, qz, pr] = await Promise.all([
      fetchLearningStatus(),
      fetchDocuments(),
      fetchSkillsTaxonomy(),
      fetchQuizzes(),
      fetchLearningProgress(),
    ]);
    setEngineStatus(st);
    setDocs(d);
    if (d.length && !selectedDocId) setSelectedDocId(d[0].id);
    setSkills(sk);
    setQuizzes(qz);
    setProgress(pr);
  };

  useEffect(() => {
    void loadAll().catch((e) => setErr(extractErrorMessage(e)));
  }, []);

  const handleUpload = async (file: File | undefined) => {
    if (!file) return;
    setErr(null);
    setMsg(null);
    setBusy(true);
    try {
      const doc = await uploadDocument(file);
      await loadAll();
      setSelectedDocId(doc.id);
      setMsg(`Uploaded "${doc.original_filename}" (${doc.page_count} page(s)) and ready for study.`);
    } catch (e) {
      setErr(extractErrorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (docId: string) => {
    try {
      await deleteDocument(docId);
      await loadAll();
      setMsg("Document removed.");
    } catch (e) {
      setErr(extractErrorMessage(e));
    }
  };

  const handleAsk = async () => {
    if (!question.trim()) return;
    setErr(null);
    setBusy(true);
    const qText = question.trim();
    setMessages((m) => [...m, { role: "user", content: qText }]);
    setQuestion("");
    try {
      const res = await askRagTutor({
        question: qText,
        document_id: selectedDocId || null,
        session_id: sessionId,
      });
      setSessionId(res.session_id);
      setMessages((m) => [...m, { role: "assistant", content: res.answer, ...res }]);
    } catch (e) {
      setErr(extractErrorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateQuiz = async () => {
    if (!selectedDocId) return;
    setErr(null);
    setMsg(null);
    setBusy(true);
    try {
      const qz = await generateQuiz({
        document_id: selectedDocId,
        num_questions: 5,
        difficulty: quizDiff,
        skill_id: quizSkillId || null,
      });
      await loadAll();
      const full = await fetchQuizQuestions(qz.id);
      setActiveQuiz(full);
      setQuizAnswers({});
      setQuizResult(null);
      setMsg(`Generated ${full.questions.length} grounded questions (${qz.generation_model}).`);
    } catch (e) {
      setErr(extractErrorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  const handleSubmitQuiz = async () => {
    if (!activeQuiz) return;
    setErr(null);
    setBusy(true);
    try {
      const res = await submitQuiz(activeQuiz.id, quizAnswers);
      setQuizResult(res);
      await loadAll();
      setMsg(`Quiz graded: ${res.accuracy_pct}% accuracy.`);
    } catch (e) {
      setErr(extractErrorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  const progressData = [...(progress?.recent_attempts || [])]
    .reverse()
    .map((a: any, i: number) => ({ attempt: `#${i + 1}`, Accuracy: a.accuracy_pct }));

  const tabs: Array<{ id: Tab; label: string; icon: any }> = [
    { id: "docs", label: "Study Notes", icon: FileUp },
    { id: "chat", label: "Ask Tutor", icon: MessageSquare },
    { id: "quiz", label: "Practice Quizzes", icon: BookOpen },
    { id: "progress", label: "Progress", icon: TrendingUp },
  ];

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-white">Learning Studio</h1>
            <p className="mt-1 text-sm text-zinc-400">
              Upload your notes to ask questions with page references and practice with custom quizzes.
            </p>
          </div>
          {engineStatus && (
            <span className="rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300">
              {engineStatus.gemini_configured ? "AI Tutor Active" : "Study Assistant Ready"}
            </span>
          )}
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

        {tab === "docs" && (
          <div className="space-y-4">
            <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-white/15 bg-white/[0.04] p-8 text-center transition hover:border-[#ff6363]/60">
              <FileUp className="h-8 w-8 text-[#ff7e7e]" />
              <span className="mt-2 text-sm font-semibold text-zinc-100">
                {busy ? "Processing your document…" : "Upload PDF, PPTX, or TXT (max 15 MB)"}
              </span>
              <span className="mt-1 text-xs text-zinc-400">
                Private to your account and searchable immediately inside Ask Tutor &amp; Quizzes.
              </span>
              <input
                type="file"
                accept=".pdf,.pptx,.txt"
                disabled={busy}
                className="hidden"
                onChange={(e) => void handleUpload(e.target.files?.[0])}
              />
            </label>

            <div className="space-y-2 rounded-xl border border-white/[0.08] bg-white/[0.04] p-5">
              <h2 className="text-sm font-semibold text-white">Your Indexed Documents</h2>
              {docs.length === 0 ? (
                <p className="text-sm text-zinc-400">No documents uploaded yet.</p>
              ) : (
                docs.map((d) => (
                  <div
                    key={d.id}
                    className="flex items-center justify-between rounded-lg border border-white/[0.06] bg-white/[0.03] px-4 py-3 text-sm"
                  >
                    <div>
                      <span className="font-semibold text-white">{d.original_filename}</span>
                      <span className="ml-2 text-xs text-zinc-400">
                        {d.file_type.toUpperCase()} · {d.page_count} page(s) · {d.ingestion_status}
                      </span>
                    </div>
                    <button
                      onClick={() => void handleDelete(d.id)}
                      className="rounded p-1.5 text-zinc-500 hover:bg-red-500/10 hover:text-red-300"
                      title="Delete document"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {tab === "chat" && (
          <div className="space-y-4 rounded-xl border border-white/[0.08] bg-white/[0.04] p-6">
            <div className="flex flex-wrap gap-2">
              <select
                value={selectedDocId}
                onChange={(e) => setSelectedDocId(e.target.value)}
                className="rounded-lg border border-white/15 px-3 py-2 text-sm"
              >
                <option value="">All uploaded documents</option>
                {docs.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.original_filename}
                  </option>
                ))}
              </select>
            </div>
            <div className="max-h-96 space-y-3 overflow-y-auto rounded-lg bg-white/[0.03] p-4">
              {messages.length === 0 ? (
                <p className="text-sm text-zinc-400">
                  Ask any question about your uploaded notes—or any general tech/career topic.
                  Answers from your notes include page citations.
                </p>
              ) : (
                messages.map((m, i) => (
                  <div
                    key={i}
                    className={`rounded-lg p-3 text-sm ${
                      m.role === "user"
                        ? "ml-auto max-w-xl bg-[#ff6363] text-white"
                        : "max-w-2xl border border-white/[0.08] bg-white/[0.04] text-zinc-100"
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{m.content || m.answer}</p>
                    {m.citations?.length > 0 && (
                      <div className="mt-2 border-t border-white/[0.06] pt-2 text-xs text-zinc-400">
                        {m.citations.map((c: any, ci: number) => (
                          <div key={ci}>
                            Source: <strong>{c.filename}</strong> (Page {c.page_or_slide_num})
                          </div>
                        ))}
                      </div>
                    )}
                    {m.role === "assistant" && m.answer_mode === "general" && (
                      <div className="mt-2 border-t border-white/[0.06] pt-1.5 text-[11px] font-medium text-sky-300">
                        Answered using general AI knowledge (outside your uploaded notes)
                      </div>
                    )}
                    {m.role === "assistant" && m.answer_mode === "notes" && (
                      <div className="mt-1.5 text-[11px] font-medium text-emerald-300">
                        Grounded in your uploaded notes
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
            <div className="flex gap-2">
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && void handleAsk()}
                placeholder="Ask about your uploaded notes…"
                className="flex-1 rounded-lg border border-white/15 px-3 py-2 text-sm"
              />
              <button
                onClick={() => void handleAsk()}
                disabled={busy}
                className="rounded-lg bg-[#ff6363] px-4 py-2 text-sm font-semibold text-white hover:bg-[#f05050] disabled:opacity-50"
              >
                Ask Tutor
              </button>
            </div>
          </div>
        )}

        {tab === "quiz" && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-3 rounded-xl border border-white/[0.08] bg-white/[0.04] p-4">
              <select
                value={selectedDocId}
                onChange={(e) => setSelectedDocId(e.target.value)}
                className="rounded-lg border border-white/15 px-3 py-2 text-sm"
              >
                <option value="">Select document…</option>
                {docs.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.original_filename}
                  </option>
                ))}
              </select>
              <select
                value={quizSkillId}
                onChange={(e) => setQuizSkillId(e.target.value)}
                className="rounded-lg border border-white/15 px-3 py-2 text-sm"
              >
                <option value="">Link to a skill (tracks progress)</option>
                {skills.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
              <select
                value={quizDiff}
                onChange={(e) => setQuizDiff(e.target.value)}
                className="rounded-lg border border-white/15 px-3 py-2 text-sm"
              >
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
              <button
                onClick={() => void handleGenerateQuiz()}
                disabled={busy || !selectedDocId}
                className="rounded-lg bg-[#ff6363] px-4 py-2 text-sm font-semibold text-white hover:bg-[#f05050] disabled:opacity-50"
              >
                Generate Quiz
              </button>
            </div>

            {activeQuiz && (
              <div className="space-y-4 rounded-xl border border-white/[0.08] bg-white/[0.04] p-6">
                <h3 className="text-base font-bold text-white">{activeQuiz.title}</h3>
                {activeQuiz.questions.map((q: any, idx: number) => (
                  <div key={q.id} className="border-b border-white/[0.06] pb-3">
                    <div className="text-sm font-medium text-white">
                      {idx + 1}. {q.question_text}
                    </div>
                    <div className="mt-2 grid gap-2 sm:grid-cols-2">
                      {q.options.map((opt: string, oi: number) => (
                        <label
                          key={oi}
                          className="flex cursor-pointer items-center gap-2 rounded-lg border border-white/[0.08] px-3 py-2 text-xs"
                        >
                          <input
                            type="radio"
                            name={q.id}
                            checked={quizAnswers[q.id] === oi}
                            onChange={() => setQuizAnswers((p) => ({ ...p, [q.id]: oi }))}
                          />
                          {opt}
                        </label>
                      ))}
                    </div>
                  </div>
                ))}
                <button
                  onClick={() => void handleSubmitQuiz()}
                  disabled={busy}
                  className="rounded-lg bg-[#ff6363] px-4 py-2 text-sm font-semibold text-white hover:bg-[#f05050]"
                >
                  Submit Quiz
                </button>
                {quizResult && (
                  <div className="space-y-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-xs text-emerald-200">
                    <div className="text-sm font-bold">
                      Accuracy: {quizResult.accuracy_pct}% ({quizResult.correct_count}/
                      {quizResult.total_count})
                    </div>
                    {quizResult.weak_topics?.length > 0 && (
                      <div>Weak topics: {quizResult.weak_topics.join(", ")}</div>
                    )}
                    {quizResult.skill_updates?.map((u: any) => (
                      <div key={u.skill_id}>
                        Skill Progress Updated: <strong>{u.skill_name}</strong>{" "}
                        {u.previous_proficiency} → <strong>{u.new_proficiency}/5</strong> (verified)
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {quizzes.length > 0 && !activeQuiz && (
              <div className="rounded-xl border border-white/[0.08] bg-white/[0.04] p-4">
                <h3 className="mb-2 text-sm font-semibold text-white">Recent Quizzes</h3>
                <div className="space-y-2">
                  {quizzes.map((qz) => (
                    <button
                      key={qz.id}
                      onClick={async () => {
                        setActiveQuiz(await fetchQuizQuestions(qz.id));
                        setQuizAnswers({});
                        setQuizResult(null);
                      }}
                      className="flex w-full items-center justify-between rounded-lg bg-white/[0.03] px-3 py-2 text-left text-xs hover:bg-white/[0.08]/[0.08]"
                    >
                      <span className="font-medium text-zinc-100">{qz.title}</span>
                      <span className="text-zinc-400">
                        {qz.question_count} Qs · {qz.difficulty}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {tab === "progress" && (
          <div className="space-y-4 rounded-xl border border-white/[0.08] bg-white/[0.04] p-6">
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="rounded-lg bg-white/[0.03] p-4">
                <span className="text-xs text-zinc-400">Documents Indexed</span>
                <p className="text-2xl font-bold text-white">
                  {progress?.documents_uploaded ?? 0}
                </p>
              </div>
              <div className="rounded-lg bg-white/[0.03] p-4">
                <span className="text-xs text-zinc-400">Quizzes Completed</span>
                <p className="text-2xl font-bold text-white">
                  {progress?.quizzes_completed ?? 0}
                </p>
              </div>
              <div className="rounded-lg bg-white/[0.03] p-4">
                <span className="text-xs text-zinc-400">Average Accuracy</span>
                <p className="text-2xl font-bold text-[#ff8585]">
                  {progress?.average_accuracy_pct ?? 0}%
                </p>
              </div>
            </div>
            {progressData.length > 0 && (
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={progressData}>
                    <XAxis dataKey="attempt" />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Line type="monotone" dataKey="Accuracy" stroke="#ff6363" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
