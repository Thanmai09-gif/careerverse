import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Plus, Save } from "lucide-react";
import { addEducationRecord, updateMyProfile } from "../api/auth";
import { extractErrorMessage } from "../api/client";
import { AppLayout } from "../components/Layout";
import { useAuth } from "../context/AuthContext";

export function ProfilePage() {
  const { profile, refreshProfile } = useAuth();

  const [fullName, setFullName] = useState("");
  const [careerGoal, setCareerGoal] = useState("");
  const [bio, setBio] = useState("");
  const [languages, setLanguages] = useState("");
  const [industries, setIndustries] = useState("");
  const [locations, setLocations] = useState("");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [degree, setDegree] = useState("B.Tech");
  const [branch, setBranch] = useState("CSE (Data Science)");
  const [institution, setInstitution] = useState("");
  const [gpaValue, setGpaValue] = useState("8.0");
  const [gpaScale, setGpaScale] = useState("10.0");
  const [gradYear, setGradYear] = useState("2027");
  const [eduSaving, setEduSaving] = useState(false);

  useEffect(() => {
    if (!profile) return;
    setFullName(profile.full_name);
    setCareerGoal(profile.career_goal ?? "");
    setBio(profile.bio ?? "");
    setLanguages(profile.programming_languages.join(", "));
    setIndustries(profile.preferred_industries.join(", "));
    setLocations(profile.preferred_locations.join(", "));
  }, [profile]);

  const toList = (csv: string) =>
    csv
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  const handleSaveProfile = async (e: FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    setSaving(true);
    try {
      await updateMyProfile({
        full_name: fullName.trim(),
        career_goal: careerGoal.trim() || null,
        bio: bio.trim() || null,
        programming_languages: toList(languages),
        preferred_industries: toList(industries),
        preferred_locations: toList(locations),
      });
      await refreshProfile();
      setMessage("Profile saved successfully.");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleAddEducation = async (e: FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    setEduSaving(true);
    try {
      await addEducationRecord({
        degree: degree.trim(),
        branch: branch.trim(),
        institution: institution.trim(),
        gpa_value: Number(gpaValue),
        gpa_scale: Number(gpaScale),
        graduation_year: Number(gradYear),
      });
      setInstitution("");
      await refreshProfile();
      setMessage("Education record added.");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setEduSaving(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Student Profile & Education
          </h1>
          <p className="mt-1 text-sm text-zinc-400">
            Keep your academic background and career preferences current. Completion:{" "}
            <span className="font-semibold text-white">
              {profile?.profile_completion_pct ?? 0}%
            </span>
          </p>
        </div>

        {message && (
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2 text-sm text-emerald-300">
            {message}
          </div>
        )}
        {error && (
          <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 text-sm text-red-300">
            {error}
          </div>
        )}

        <form
          onSubmit={handleSaveProfile}
          className="space-y-4 rounded-xl border border-white/[0.08] bg-white/[0.04] p-6"
        >
          <h2 className="text-base font-semibold text-white">Core Profile Details</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-zinc-300">Full Name</label>
              <input
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="mt-1 w-full rounded-lg border border-white/15 px-3 py-2 text-sm focus:border-[#ff6363]/60 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-300">Target Career Goal</label>
              <input
                value={careerGoal}
                onChange={(e) => setCareerGoal(e.target.value)}
                placeholder="e.g., Data Scientist"
                className="mt-1 w-full rounded-lg border border-white/15 px-3 py-2 text-sm focus:border-[#ff6363]/60 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-zinc-300">Short Bio</label>
            <textarea
              rows={3}
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              placeholder="Summarize your academic background and areas of interest."
              className="mt-1 w-full rounded-lg border border-white/15 px-3 py-2 text-sm focus:border-[#ff6363]/60 focus:outline-none"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label className="block text-sm font-medium text-zinc-300">
                Programming Languages (comma-separated)
              </label>
              <input
                value={languages}
                onChange={(e) => setLanguages(e.target.value)}
                placeholder="Python, SQL, TypeScript"
                className="mt-1 w-full rounded-lg border border-white/15 px-3 py-2 text-sm focus:border-[#ff6363]/60 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-300">
                Preferred Industries
              </label>
              <input
                value={industries}
                onChange={(e) => setIndustries(e.target.value)}
                placeholder="AI/ML, FinTech, SaaS"
                className="mt-1 w-full rounded-lg border border-white/15 px-3 py-2 text-sm focus:border-[#ff6363]/60 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-300">
                Preferred Locations
              </label>
              <input
                value={locations}
                onChange={(e) => setLocations(e.target.value)}
                placeholder="Hyderabad, Bengaluru, Remote"
                className="mt-1 w-full rounded-lg border border-white/15 px-3 py-2 text-sm focus:border-[#ff6363]/60 focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-[#ff6363] px-4 py-2 text-sm font-semibold text-white hover:bg-[#f05050] disabled:opacity-60"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving…" : "Save Profile"}
          </button>
        </form>

        <div className="space-y-4 rounded-xl border border-white/[0.08] bg-white/[0.04] p-6">
          <h2 className="text-base font-semibold text-white">Education Records</h2>

          {profile && profile.education_records.length > 0 ? (
            <ul className="space-y-2">
              {profile.education_records.map((rec) => (
                <li
                  key={rec.id}
                  className="flex flex-wrap items-center justify-between rounded-lg border border-white/[0.06] bg-white/[0.03] px-4 py-3 text-sm"
                >
                  <div>
                    <span className="font-semibold text-white">
                      {rec.degree} — {rec.branch}
                    </span>
                    <span className="block text-xs text-zinc-400">{rec.institution}</span>
                  </div>
                  <div className="text-right text-xs text-zinc-300">
                    <span className="font-semibold">
                      GPA {rec.gpa_value}/{rec.gpa_scale}
                    </span>
                    <span className="block text-zinc-400">Class of {rec.graduation_year}</span>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-zinc-400">No education records added yet.</p>
          )}

          <form onSubmit={handleAddEducation} className="grid gap-3 pt-2 sm:grid-cols-3">
            <input
              required
              value={degree}
              onChange={(e) => setDegree(e.target.value)}
              placeholder="Degree (e.g., B.Tech)"
              className="rounded-lg border border-white/15 px-3 py-2 text-sm"
            />
            <input
              required
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
              placeholder="Branch"
              className="rounded-lg border border-white/15 px-3 py-2 text-sm"
            />
            <input
              required
              value={institution}
              onChange={(e) => setInstitution(e.target.value)}
              placeholder="Institution Name"
              className="rounded-lg border border-white/15 px-3 py-2 text-sm"
            />
            <input
              required
              type="number"
              step="0.01"
              min="0"
              value={gpaValue}
              onChange={(e) => setGpaValue(e.target.value)}
              placeholder="GPA"
              className="rounded-lg border border-white/15 px-3 py-2 text-sm"
            />
            <input
              required
              type="number"
              step="0.1"
              min="1"
              value={gpaScale}
              onChange={(e) => setGpaScale(e.target.value)}
              placeholder="Scale (10.0)"
              className="rounded-lg border border-white/15 px-3 py-2 text-sm"
            />
            <input
              required
              type="number"
              min="1990"
              max="2040"
              value={gradYear}
              onChange={(e) => setGradYear(e.target.value)}
              placeholder="Graduation Year"
              className="rounded-lg border border-white/15 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={eduSaving}
              className="inline-flex items-center justify-center gap-2 rounded-lg border border-[#ff6363]/60 px-4 py-2 text-sm font-semibold text-[#ff8585] hover:bg-[#ff6363]/15 disabled:opacity-60 sm:col-span-3 sm:w-fit"
            >
              <Plus className="h-4 w-4" />
              {eduSaving ? "Adding…" : "Add Education Record"}
            </button>
          </form>
        </div>
      </div>
    </AppLayout>
  );
}
