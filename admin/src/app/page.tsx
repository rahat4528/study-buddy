"use client";

import React, { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";

type Tab = "analytics" | "content" | "helplines" | "flags" | "audit";

interface UserInfo {
  id: string;
  email: string;
  role: string;
}

interface Analytics {
  total_users: number;
  total_study_sessions: number;
  total_study_minutes: number;
  published_quran: number;
  published_hadith: number;
  published_duas: number;
  published_articles: number;
  pending_review_count: number;
  popular_topics: { topic: string; item_count: number }[];
  privacy_note: string;
}

export default function AdminDashboardPage() {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserInfo | null>(null);
  const [email, setEmail] = useState("admin@studybuddy.app");
  const [password, setPassword] = useState("AdminPass123!");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [tab, setTab] = useState<Tab>("analytics");

  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [contentType, setContentType] = useState<"quran" | "hadith" | "dua" | "article">("quran");
  const [contentList, setContentList] = useState<any[]>([]);
  const [helplines, setHelplines] = useState<any[]>([]);
  const [flags, setFlags] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);

  // New Article Draft Form
  const [artTitle, setArtTitle] = useState("");
  const [artSlug, setArtSlug] = useState("");
  const [artSummary, setArtSummary] = useState("");
  const [artBody, setArtBody] = useState("");

  // New Helpline Form
  const [hlCountry, setHlCountry] = useState("CA");
  const [hlCountryName, setHlCountryName] = useState("Canada");
  const [hlName, setHlName] = useState("");
  const [hlPhone, setHlPhone] = useState("");

  useEffect(() => {
    const saved = window.localStorage.getItem("sb_admin_token");
    const savedUser = window.localStorage.getItem("sb_admin_user");
    if (saved && savedUser) {
      setToken(saved);
      setUser(JSON.parse(savedUser));
    }
  }, []);

  async function refreshAll(activeToken: string, cType = contentType) {
    try {
      const [an, cl, fl] = await Promise.all([
        apiRequest<Analytics>("/api/v1/admin/analytics", {}, activeToken),
        apiRequest<any[]>(`/api/v1/admin/content/${cType}`, {}, activeToken),
        apiRequest<any[]>("/api/v1/admin/feature-flags", {}, activeToken),
      ]);
      setAnalytics(an);
      setContentList(cl);
      setFlags(fl);

      if (user?.role === "admin" || user?.role === "reviewer" || user?.role === "scholar_reviewer" || user?.role === "wellbeing_reviewer") {
        const [hl, logs] = await Promise.all([
          apiRequest<any[]>("/api/v1/admin/helplines", {}, activeToken),
          apiRequest<any[]>("/api/v1/admin/audit-logs?limit=40", {}, activeToken),
        ]);
        setHelplines(hl);
        setAuditLogs(logs);
      }
    } catch (e: any) {
      setError(e.message);
    }
  }

  useEffect(() => {
    if (token && user) {
      refreshAll(token, contentType);
    }
  }, [token, user, contentType]);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const data = await apiRequest<{ access_token: string; user: UserInfo }>(
        "/api/v1/auth/login",
        { method: "POST", body: JSON.stringify({ email, password }) }
      );
      if (!["admin", "content_editor", "reviewer", "scholar_reviewer", "wellbeing_reviewer"].includes(data.user.role)) {
        throw new Error("Staff role required (admin, content_editor, scholar_reviewer, or wellbeing_reviewer).");
      }
      window.localStorage.setItem("sb_admin_token", data.access_token);
      window.localStorage.setItem("sb_admin_user", JSON.stringify(data.user));
      setToken(data.access_token);
      setUser(data.user);
    } catch (e: any) {
      setError(e.message);
    }
  }

  function handleLogout() {
    window.localStorage.removeItem("sb_admin_token");
    window.localStorage.removeItem("sb_admin_user");
    setToken(null);
    setUser(null);
  }

  async function transitionStatus(type: string, id: string, toStatus: "draft" | "reviewed" | "published") {
    if (!token) return;
    setError("");
    try {
      await apiRequest(
        `/api/v1/admin/content/${type}/${id}/review`,
        {
          method: "POST",
          body: JSON.stringify({ to_status: toStatus, verified_by: user?.email || "Scholar Reviewer" }),
        },
        token
      );
      setNotice(`Item transitioned to ${toStatus}.`);
      await refreshAll(token);
    } catch (e: any) {
      setError(e.message);
    }
  }

  async function createArticleDraft(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setError("");
    try {
      await apiRequest(
        "/api/v1/admin/content/article",
        {
          method: "POST",
          body: JSON.stringify({
            slug: artSlug || artTitle.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
            category: "study_habits",
            title_en: artTitle,
            title_bn: artTitle,
            summary_en: artSummary,
            body_en: artBody,
            body_bn: artBody,
            tags: ["tawakkul"],
          }),
        },
        token
      );
      setArtTitle("");
      setArtSlug("");
      setArtSummary("");
      setArtBody("");
      setContentType("article");
      setNotice("Draft article created. Submit for scholar review before publishing.");
      await refreshAll(token, "article");
    } catch (e: any) {
      setError(e.message);
    }
  }

  async function createHelpline(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setError("");
    try {
      await apiRequest(
        "/api/v1/admin/helplines",
        {
          method: "POST",
          body: JSON.stringify({
            country_code: hlCountry,
            country_name: hlCountryName,
            name: hlName,
            phone: hlPhone,
            hours: "24/7",
            notes: "Added via Admin Panel",
            is_emergency: false,
            is_active: true,
          }),
        },
        token
      );
      setHlName("");
      setHlPhone("");
      setNotice("Helpline saved.");
      await refreshAll(token);
    } catch (e: any) {
      setError(e.message);
    }
  }

  async function toggleFlag(key: string, enabled: boolean) {
    if (!token) return;
    setError("");
    try {
      await apiRequest(
        `/api/v1/admin/feature-flags/${key}`,
        { method: "PATCH", body: JSON.stringify({ enabled }) },
        token
      );
      setNotice(`Feature flag ${key} updated to ${enabled}.`);
      await refreshAll(token);
    } catch (e: any) {
      setError(e.message);
    }
  }

  async function publishContentPack() {
    if (!token) return;
    setError("");
    try {
      const pack = await apiRequest<{ version: number; sha256_checksum: string }>(
        "/api/v1/admin/content-packs/publish",
        { method: "POST" },
        token
      );
      setNotice(`Signed Content Pack v${pack.version} published (SHA-256: ${pack.sha256_checksum.slice(0, 12)}...).`);
      await refreshAll(token);
    } catch (e: any) {
      setError(e.message);
    }
  }

  if (!token || !user) {
    return (
      <main className="mx-auto mt-20 max-w-md rounded-2xl border border-emerald-100 bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-brand-700">Study Buddy Admin</h1>
        <p className="mt-1 text-sm text-slate-600">
          Scholar review workflow, country helpline editor & aggregate analytics.
        </p>
        {error && <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
        <form onSubmit={handleLogin} className="mt-6 space-y-4">
          <div>
            <label className="block text-sm font-medium">Staff Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border px-3 py-2"
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border px-3 py-2"
              required
            />
          </div>
          <button
            type="submit"
            className="w-full rounded-lg bg-brand-600 px-4 py-2.5 font-semibold text-white hover:bg-brand-700"
          >
            Sign In
          </button>
        </form>
      </main>
    );
  }

  return (
    <div className="min-h-screen">
      <header className="border-b bg-white px-6 py-4">
        <div className="mx-auto flex max-w-6xl items-center justify-between">
          <div>
            <h1 className="text-xl font-bold text-brand-700">Study Buddy Admin Portal</h1>
            <p className="text-xs text-slate-500">
              Signed in as {user.email} • Role: <span className="font-semibold">{user.role}</span>
            </p>
          </div>
          <button onClick={handleLogout} className="rounded-lg border px-3 py-1.5 text-sm hover:bg-slate-50">
            Sign Out
          </button>
        </div>
      </header>

      <nav className="border-b bg-brand-50/50 px-6">
        <div className="mx-auto flex max-w-6xl gap-2 py-2">
          {(["analytics", "content", "helplines", "flags", "audit"] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded-lg px-4 py-2 text-sm font-medium capitalize ${
                tab === t ? "bg-brand-600 text-white" : "text-slate-700 hover:bg-white"
              }`}
            >
              {t === "flags" ? "Feature Flags" : t === "audit" ? "Audit Log" : t}
            </button>
          ))}
        </div>
      </nav>

      <main className="mx-auto max-w-6xl p-6">
        {error && <div className="mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}
        {notice && <div className="mb-4 rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</div>}

        {tab === "analytics" && analytics && (
          <section className="space-y-6">
            <div className="rounded-xl border border-emerald-200 bg-brand-50 p-4 text-sm text-brand-700">
              <strong>Privacy Guarantee:</strong> {analytics.privacy_note}
            </div>
            <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
              <StatCard label="Registered Accounts" value={analytics.total_users} />
              <StatCard label="Focus Sessions" value={analytics.total_study_sessions} />
              <StatCard label="Published Quran/Hadith" value={analytics.published_quran + analytics.published_hadith} />
              <StatCard label="Pending Review" value={analytics.pending_review_count} />
            </div>
            <div className="rounded-xl border bg-white p-5">
              <h2 className="font-semibold">Popular Islamic Content Topics</h2>
              <div className="mt-3 grid gap-2 sm:grid-cols-2 md:grid-cols-4">
                {analytics.popular_topics.map((t) => (
                  <div key={t.topic} className="rounded-lg border p-3">
                    <div className="text-sm font-medium">{t.topic}</div>
                    <div className="text-xs text-slate-500">{t.item_count} verified items</div>
                  </div>
                ))}
              </div>
            </div>
          </section>
        )}

        {tab === "content" && (
          <section className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex gap-2">
                {(["quran", "hadith", "dua", "article"] as const).map((ct) => (
                  <button
                    key={ct}
                    onClick={() => setContentType(ct)}
                    className={`rounded-lg border px-3 py-1.5 text-sm capitalize ${
                      contentType === ct ? "border-brand-600 bg-brand-50 font-semibold text-brand-700" : "bg-white"
                    }`}
                  >
                    {ct}
                  </button>
                ))}
              </div>
              <div className="flex items-center gap-3">
                <span className="text-xs text-slate-500">
                  Workflow: draft → reviewed → published (only published reaches students)
                </span>
                <button
                  onClick={publishContentPack}
                  className="rounded-lg bg-brand-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-600"
                >
                  Publish Signed Content Pack
                </button>
              </div>
            </div>

            <form onSubmit={createArticleDraft} className="rounded-xl border bg-white p-4 space-y-3">
              <h3 className="font-semibold text-sm">Create New Wellbeing Article Draft</h3>
              <div className="grid gap-3 md:grid-cols-2">
                <input
                  placeholder="Article title"
                  value={artTitle}
                  onChange={(e) => setArtTitle(e.target.value)}
                  className="rounded-lg border px-3 py-2 text-sm"
                  required
                />
                <input
                  placeholder="Slug (optional)"
                  value={artSlug}
                  onChange={(e) => setArtSlug(e.target.value)}
                  className="rounded-lg border px-3 py-2 text-sm"
                />
              </div>
              <input
                placeholder="One-line summary"
                value={artSummary}
                onChange={(e) => setArtSummary(e.target.value)}
                className="w-full rounded-lg border px-3 py-2 text-sm"
                required
              />
              <textarea
                placeholder="Article body"
                value={artBody}
                onChange={(e) => setArtBody(e.target.value)}
                className="w-full rounded-lg border px-3 py-2 text-sm"
                rows={2}
                required
              />
              <button type="submit" className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white">
                Save as Draft
              </button>
            </form>

            <div className="space-y-3">
              {contentList.map((item) => (
                <div key={item.id} className="rounded-xl border bg-white p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="font-semibold">{item.reference || item.title_en}</span>
                      {item.card_type && (
                        <span className="ml-2 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs text-emerald-800">
                          {item.card_type}
                        </span>
                      )}
                      <span className="ml-2 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs uppercase">
                        {item.status}
                      </span>
                    </div>
                    <div className="flex gap-2">
                      {item.status === "draft" && (
                        <button
                          onClick={() => transitionStatus(contentType, item.id, "reviewed")}
                          className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-1 text-xs font-medium"
                        >
                          Mark Reviewed
                        </button>
                      )}
                      {item.status === "reviewed" && (
                        <button
                          onClick={() => transitionStatus(contentType, item.id, "published")}
                          className="rounded-lg bg-brand-600 px-3 py-1 text-xs font-medium text-white"
                        >
                          Publish
                        </button>
                      )}
                    </div>
                  </div>
                  <p className="mt-2 text-sm text-slate-700">{item.translation_en || item.summary_en}</p>
                  {item.sunnah_reference && (
                    <p className="mt-1 text-xs text-slate-500">
                      Numbering: {item.numbering_system} • {item.sunnah_reference}
                    </p>
                  )}
                  {item.verified_by && (
                    <p className="mt-1 text-xs text-slate-500">Verified by: {item.verified_by}</p>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {tab === "helplines" && (
          <section className="space-y-6">
            <form onSubmit={createHelpline} className="grid gap-3 rounded-xl border bg-white p-4 md:grid-cols-5">
              <input
                placeholder="Code (e.g. CA)"
                value={hlCountry}
                onChange={(e) => setHlCountry(e.target.value)}
                className="rounded-lg border px-3 py-2 text-sm"
                required
              />
              <input
                placeholder="Country Name"
                value={hlCountryName}
                onChange={(e) => setHlCountryName(e.target.value)}
                className="rounded-lg border px-3 py-2 text-sm"
                required
              />
              <input
                placeholder="Helpline Name"
                value={hlName}
                onChange={(e) => setHlName(e.target.value)}
                className="rounded-lg border px-3 py-2 text-sm"
                required
              />
              <input
                placeholder="Phone"
                value={hlPhone}
                onChange={(e) => setHlPhone(e.target.value)}
                className="rounded-lg border px-3 py-2 text-sm"
                required
              />
              <button type="submit" className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white">
                Add Helpline
              </button>
            </form>

            <div className="space-y-2">
              {helplines.map((h) => (
                <div key={h.id} className="flex items-center justify-between rounded-xl border bg-white p-4">
                  <div>
                    <div className="font-semibold">
                      [{h.country_code}] {h.name}
                    </div>
                    <div className="text-sm text-slate-600">
                      {h.phone} • {h.hours}
                    </div>
                  </div>
                  <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs text-emerald-700">
                    {h.is_emergency ? "Emergency" : "Support"}
                  </span>
                </div>
              ))}
            </div>
          </section>
        )}

        {tab === "flags" && (
          <section className="space-y-3">
            {flags.map((f) => (
              <div key={f.id} className="flex items-center justify-between rounded-xl border bg-white p-4">
                <div>
                  <div className="font-semibold">{f.key}</div>
                  <div className="text-sm text-slate-600">{f.description}</div>
                </div>
                <button
                  onClick={() => toggleFlag(f.key, !f.enabled)}
                  className={`rounded-lg px-4 py-1.5 text-sm font-medium ${
                    f.enabled ? "bg-brand-600 text-white" : "border bg-slate-100 text-slate-700"
                  }`}
                >
                  {f.enabled ? "Enabled" : "Disabled"}
                </button>
              </div>
            ))}
          </section>
        )}

        {tab === "audit" && (
          <section className="space-y-2">
            {auditLogs.map((log) => (
              <div key={log.id} className="rounded-xl border bg-white p-3 text-sm">
                <span className="font-semibold">{log.action}</span> by {log.actor_email} on {log.target_type} ({log.target_id})
              </div>
            ))}
          </section>
        )}
      </main>
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl border bg-white p-4">
      <div className="text-xs text-slate-500">{label}</div>
      <div className="mt-1 text-2xl font-bold text-brand-700">{value}</div>
    </div>
  );
}
