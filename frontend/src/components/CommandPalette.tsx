import { useEffect, useMemo, useState } from "react";
import {
  BookOpen,
  Briefcase,
  Compass,
  CornerDownLeft,
  Layers,
  LayoutDashboard,
  Search,
  Shield,
  UserCircle,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

interface CommandItem {
  id: string;
  label: string;
  group: string;
  hint: string;
  to: string;
  icon: typeof Compass;
  accent: string;
  adminOnly?: boolean;
}

const COMMANDS: CommandItem[] = [
  { id: "dash", label: "Dashboard", group: "Workspace", hint: "Your progress overview", to: "/dashboard", icon: LayoutDashboard, accent: "bg-zinc-500/20 text-zinc-200" },
  { id: "career", label: "Career Intelligence", group: "Tools", hint: "Explore roles, aptitude & roadmaps", to: "/career", icon: Compass, accent: "bg-[#ff6363]/20 text-[#ff8585]" },
  { id: "comp", label: "Skill Gap Analysis", group: "Tools", hint: "Compare your skills & scan resume", to: "/competencies", icon: Layers, accent: "bg-indigo-500/20 text-indigo-300" },
  { id: "learn", label: "Learning Studio", group: "Tools", hint: "Study notes, Q&A & practice quizzes", to: "/learning", icon: BookOpen, accent: "bg-emerald-500/20 text-emerald-300" },
  { id: "ind", label: "Opportunity Hub", group: "Tools", hint: "Matched roles & application tracker", to: "/industry", icon: Briefcase, accent: "bg-amber-500/20 text-amber-300" },
  { id: "prof", label: "Profile & Education", group: "Workspace", hint: "Degree, GPA, languages & preferences", to: "/profile", icon: UserCircle, accent: "bg-sky-500/20 text-sky-300" },
  { id: "admin", label: "Placement Admin", group: "Admin", hint: "Overview & post new openings", to: "/admin", icon: Shield, accent: "bg-rose-500/20 text-rose-300", adminOnly: true },
];

export function CommandPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [activeIdx, setActiveIdx] = useState(0);

  const items = useMemo(() => {
    const q = query.trim().toLowerCase();
    return COMMANDS.filter((item) => {
      if (item.adminOnly && user?.role !== "admin") return false;
      if (!q) return true;
      return `${item.label} ${item.hint} ${item.group}`.toLowerCase().includes(q);
    });
  }, [query, user?.role]);

  useEffect(() => {
    setActiveIdx(0);
  }, [query, open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "ArrowDown") {
        e.preventDefault();
        setActiveIdx((i) => (items.length ? (i + 1) % items.length : 0));
      }
      if (e.key === "ArrowUp") {
        e.preventDefault();
        setActiveIdx((i) => (items.length ? (i - 1 + items.length) % items.length : 0));
      }
      if (e.key === "Enter" && items[activeIdx]) {
        navigate(items[activeIdx].to);
        onClose();
        setQuery("");
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, items, activeIdx, navigate, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/70 px-4 pt-24 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="rc-window w-full max-w-xl overflow-hidden rounded-2xl animate-fade-up"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-3 border-b border-white/10 px-4 py-3.5">
          <Search className="h-4 w-4 text-zinc-400" />
          <input
            autoFocus
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to an engine, analyzer, or workspace page…"
            className="w-full !border-0 !bg-transparent !ring-0 text-sm text-white placeholder:text-zinc-500"
          />
          <kbd className="rc-kbd">ESC</kbd>
        </div>

        <div className="max-h-80 overflow-y-auto p-2">
          {items.length === 0 ? (
            <div className="py-8 text-center text-sm text-zinc-500">No matching commands.</div>
          ) : (
            items.map((item, idx) => {
              const Icon = item.icon;
              const selected = idx === activeIdx;
              return (
                <button
                  key={item.id}
                  onMouseEnter={() => setActiveIdx(idx)}
                  onClick={() => {
                    navigate(item.to);
                    onClose();
                    setQuery("");
                  }}
                  className={`flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left transition ${
                    selected ? "bg-white/[0.09] text-white" : "text-zinc-300"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div className={`flex h-7 w-7 items-center justify-center rounded-md ${item.accent}`}>
                      <Icon className="h-4 w-4" />
                    </div>
                    <div>
                      <div className="text-sm font-medium">{item.label}</div>
                      <div className="text-xs text-zinc-500">{item.hint}</div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] text-zinc-500">{item.group}</span>
                    {selected && <CornerDownLeft className="h-3.5 w-3.5 text-zinc-400" />}
                  </div>
                </button>
              );
            })
          )}
        </div>

        <div className="flex items-center justify-between border-t border-white/10 bg-black/30 px-4 py-2 text-[11px] text-zinc-500">
          <span>CareerVerse Command Palette</span>
          <span className="flex items-center gap-1.5">
            <kbd className="rc-kbd">↑↓</kbd> navigate <kbd className="rc-kbd">↵</kbd> open
          </span>
        </div>
      </div>
    </div>
  );
}
