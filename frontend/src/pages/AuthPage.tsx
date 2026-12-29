import { useState } from "react";
import type { FormEvent } from "react";
import { Compass } from "lucide-react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { extractErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function AuthPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const mode = searchParams.get("mode") === "register" ? "register" : "login";
  const navigate = useNavigate();
  const { login, register } = useAuth();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const switchMode = (next: "login" | "register") => {
    setError(null);
    setSearchParams({ mode: next });
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "register") {
        await register(fullName.trim(), email.trim(), password);
      } else {
        await login(email.trim(), password);
      }
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="rc-beam-bg flex min-h-screen flex-col items-center justify-center px-4 py-12">
      <div className="rc-grid-overlay" aria-hidden />
      <div className="rc-diagonal-rays" aria-hidden />

      <Link to="/" className="relative z-10 mb-8 flex items-center gap-2.5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-[#ff6b6b] to-[#c92a42] text-white shadow-rc-glow">
          <Compass className="h-5 w-5" />
        </div>
        <span className="text-xl font-semibold tracking-tight text-white">CareerVerse</span>
      </Link>

      <div className="rc-window relative z-10 w-full max-w-md rounded-2xl p-8 animate-fade-up">
        <div className="mb-6 grid grid-cols-2 rounded-lg border border-white/10 bg-black/40 p-1 text-sm font-medium">
          <button
            type="button"
            onClick={() => switchMode("login")}
            className={`rounded-md py-2 transition ${
              mode === "login"
                ? "bg-white/10 text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.12)]"
                : "text-zinc-400 hover:text-zinc-200"
            }`}
          >
            Sign in
          </button>
          <button
            type="button"
            onClick={() => switchMode("register")}
            className={`rounded-md py-2 transition ${
              mode === "register"
                ? "bg-white/10 text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.12)]"
                : "text-zinc-400 hover:text-zinc-200"
            }`}
          >
            Register
          </button>
        </div>

        <h1 className="text-xl font-semibold text-white">
          {mode === "register" ? "Create your student account" : "Welcome back"}
        </h1>
        <p className="mt-1 text-sm text-zinc-400">
          {mode === "register"
            ? "Start building your verified career profile."
            : "Sign in to access your CareerVerse command workspace."}
        </p>

        {error && (
          <div className="mt-4 rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          {mode === "register" && (
            <div>
              <label htmlFor="fullName" className="block text-xs font-medium text-zinc-300">
                Full Name
              </label>
              <input
                id="fullName"
                type="text"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="e.g., Asha Rao"
                className="mt-1.5 w-full rounded-lg px-3 py-2 text-sm"
              />
            </div>
          )}

          <div>
            <label htmlFor="email" className="block text-xs font-medium text-zinc-300">
              Email Address
            </label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="student@college.edu"
              className="mt-1.5 w-full rounded-lg px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-xs font-medium text-zinc-300">
              Password
            </label>
            <input
              id="password"
              type="password"
              required
              minLength={mode === "register" ? 8 : 1}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={mode === "register" ? "At least 8 characters" : "Enter password"}
              className="mt-1.5 w-full rounded-lg px-3 py-2 text-sm"
            />
          </div>

          <button type="submit" disabled={submitting} className="rc-btn-primary w-full py-2.5">
            {submitting
              ? "Please wait…"
              : mode === "register"
                ? "Create Account"
                : "Sign In"}
          </button>
        </form>
      </div>
    </div>
  );
}
