import { useEffect, useState } from "react";
import {
  BookOpen,
  Briefcase,
  Compass,
  Layers,
  LayoutDashboard,
  LogOut,
  Search,
  Shield,
  UserCircle,
} from "lucide-react";
import type { ReactNode } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { CommandPalette } from "./CommandPalette";

const navItems = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard, tile: "bg-white/10 text-zinc-200" },
  { to: "/career", label: "Career Intelligence", icon: Compass, tile: "bg-[#ff6363]/20 text-[#ff8585]" },
  { to: "/competencies", label: "Skill Gap Analysis", icon: Layers, tile: "bg-indigo-500/20 text-indigo-300" },
  { to: "/learning", label: "Learning Studio", icon: BookOpen, tile: "bg-emerald-500/20 text-emerald-300" },
  { to: "/industry", label: "Opportunity Hub", icon: Briefcase, tile: "bg-amber-500/20 text-amber-300" },
  { to: "/profile", label: "Profile & Education", icon: UserCircle, tile: "bg-sky-500/20 text-sky-300" },
];

export function AppLayout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [paletteOpen, setPaletteOpen] = useState(false);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  return (
    <div className="rc-beam-bg flex min-h-screen">
      <div className="rc-grid-overlay" aria-hidden />
      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />

      <aside className="relative z-20 hidden w-64 flex-col border-r border-white/[0.08] bg-[#0b0c0f]/80 backdrop-blur-xl md:flex">
        <div className="flex h-16 items-center gap-2.5 border-b border-white/[0.07] px-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-[#ff6b6b] to-[#c92a42] text-white shadow-rc-glow">
            <Compass className="h-4.5 w-4.5" />
          </div>
          <Link to="/dashboard" className="text-[15px] font-semibold tracking-tight text-white">
            CareerVerse
          </Link>
          <span className="ml-auto rounded border border-white/10 bg-white/[0.04] px-1.5 py-0.5 font-mono text-[10px] text-zinc-400">
            v1.0
          </span>
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {navItems.map(({ to, label, icon: Icon, tile }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition ${
                  isActive
                    ? "border border-white/10 bg-white/[0.08] text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.08)]"
                    : "border border-transparent text-zinc-400 hover:bg-white/[0.04] hover:text-zinc-100"
                }`
              }
            >
              <span className={`flex h-6 w-6 items-center justify-center rounded-md ${tile}`}>
                <Icon className="h-3.5 w-3.5" />
              </span>
              {label}
            </NavLink>
          ))}

          {user?.role === "admin" && (
            <NavLink
              to="/admin"
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition ${
                  isActive
                    ? "border border-white/10 bg-white/[0.08] text-white"
                    : "border border-transparent text-zinc-400 hover:bg-white/[0.04] hover:text-zinc-100"
                }`
              }
            >
              <span className="flex h-6 w-6 items-center justify-center rounded-md bg-rose-500/20 text-rose-300">
                <Shield className="h-3.5 w-3.5" />
              </span>
              Admin Panel
            </NavLink>
          )}
        </nav>

        <div className="border-t border-white/[0.07] p-4">
          <div className="mb-3 truncate text-xs text-zinc-500">
            <span className="block font-medium text-zinc-200">{user?.full_name ?? "Student"}</span>
            {user?.email}
          </div>
          <button onClick={handleLogout} className="rc-btn-ghost w-full !py-1.5 text-xs">
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </button>
        </div>
      </aside>

      <div className="relative z-10 flex flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-white/[0.07] bg-[#090a0d]/75 px-6 backdrop-blur-xl">
          <button
            onClick={() => setPaletteOpen(true)}
            className="flex w-full max-w-sm items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-3 py-1.5 text-xs text-zinc-400 transition hover:border-white/20 hover:bg-white/[0.07] hover:text-zinc-200"
          >
            <span className="flex items-center gap-2">
              <Search className="h-3.5 w-3.5" />
              Quick jump to any engine…
            </span>
            <span className="flex items-center gap-1">
              <kbd className="rc-kbd">⌘</kbd>
              <kbd className="rc-kbd">K</kbd>
            </span>
          </button>

          <span className="hidden rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 font-mono text-[11px] uppercase tracking-wider text-zinc-300 sm:inline-flex">
            {user?.role}
          </span>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
