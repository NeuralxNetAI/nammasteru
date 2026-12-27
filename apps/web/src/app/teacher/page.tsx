"use client";

import { useState } from "react";
import type { GradeBand, LessonScript, ScriptTier } from "@/contracts/lessonScript";
import {
  API_BASE,
  generateScript,
  hitlReview,
  ingestCurriculum,
  listScripts,
  renderVideo,
  teacherLogin,
} from "@/lib/api";

export default function TeacherPortalPage() {
  const [pin, setPin] = useState("123456");
  const [token, setToken] = useState<string | null>(null);
  const [scripts, setScripts] = useState<LessonScript[]>([]);
  const [topicId, setTopicId] = useState("math-fractions-01");
  const [title, setTitle] = useState("Fun with Fractions");
  const [subject, setSubject] = useState("Mathematics");
  const [gradeBand, setGradeBand] = useState<GradeBand>("ages_5_7");
  const [tier, setTier] = useState<ScriptTier>("tier_a_analogy");
  const [file, setFile] = useState<File | null>(null);
  const [editedSummaries, setEditedSummaries] = useState<Record<string, string>>({});
  const [renderedIds, setRenderedIds] = useState<Record<string, number>>({});
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function refreshScripts(tok: string) {
    const items = await listScripts(tok);
    setScripts(items);
  }

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setStatusMsg(null);
    try {
      const auth = await teacherLogin(pin);
      setToken(auth.access_token);
      await refreshScripts(auth.access_token);
      setStatusMsg("Signed in as Teacher.");
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Login failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleIngest(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !file) return;
    setBusy(true);
    setStatusMsg(null);
    try {
      const fd = new FormData();
      fd.append("topic_id", topicId);
      fd.append("title", title);
      fd.append("subject", subject);
      fd.append("grade_band", gradeBand);
      fd.append("file", file);
      const doc = await ingestCurriculum(token, fd);
      setStatusMsg(`Ingested "${doc.title}" (${doc.chunks.length} chunks indexed in ChromaDB).`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleGenerate() {
    if (!token) return;
    setBusy(true);
    setStatusMsg("Generating script with local AI...");
    try {
      const created = await generateScript(token, {
        topic_id: topicId,
        title,
        grade_band: gradeBand,
        tier,
      });
      await refreshScripts(token);
      setStatusMsg(`Generated script ${created.script_id} (pending HITL approval).`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Generation failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleHitl(scriptId: string, approved: boolean) {
    if (!token) return;
    setBusy(true);
    try {
      await hitlReview(token, scriptId, {
        approved,
        reviewer_notes: approved ? "Approved in Teacher Portal" : "Needs revision",
        edited_exam_summary_30s: editedSummaries[scriptId],
      });
      await refreshScripts(token);
      setStatusMsg(`Script ${scriptId} marked ${approved ? "APPROVED" : "REJECTED"}.`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "HITL update failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRender(scriptId: string) {
    if (!token) return;
    setBusy(true);
    setStatusMsg(`Rendering Kokoro TTS + 10fps MP4 for ${scriptId}...`);
    try {
      const manifest = await renderVideo(token, scriptId);
      setRenderedIds((prev) => ({ ...prev, [scriptId]: manifest.total_duration_sec }));
      setStatusMsg(`Rendered ${scriptId}.mp4 (${manifest.total_duration_sec}s)!`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Render failed.");
    } finally {
      setBusy(false);
    }
  }

  if (!token) {
    return (
      <form onSubmit={handleLogin} className="mx-auto max-w-md space-y-4 rounded-3xl bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-extrabold text-slate-900">Teacher / Parent Login</h1>
        <p className="text-sm text-slate-600">
          Enter your local PIN (dev default: <code>123456</code>) to upload curriculum and approve scripts.
        </p>
        <input
          type="password"
          value={pin}
          onChange={(e) => setPin(e.target.value)}
          className="w-full rounded-xl border border-slate-300 px-4 py-2.5"
          placeholder="PIN"
        />
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-full bg-blue-600 py-2.5 font-bold text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {busy ? "Signing in..." : "Unlock Teacher Portal"}
        </button>
        {statusMsg && <p className="text-sm text-red-600">{statusMsg}</p>}
      </form>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-extrabold text-slate-900">Teacher &amp; HITL Studio</h1>
        {statusMsg && (
          <div className="rounded-full bg-blue-100 px-4 py-1.5 text-sm font-semibold text-blue-900">
            {statusMsg}
          </div>
        )}
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <form onSubmit={handleIngest} className="space-y-4 rounded-3xl bg-white p-6 shadow-sm">
          <h2 className="text-xl font-bold text-slate-900">1. Curriculum Ingestion</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              value={topicId}
              onChange={(e) => setTopicId(e.target.value)}
              placeholder="Topic ID"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="Subject"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Lesson Title"
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="file"
            accept=".pdf,.md,.txt"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="w-full text-sm"
          />
          <button
            type="submit"
            disabled={busy || !file}
            className="rounded-full bg-slate-900 px-5 py-2 text-sm font-bold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            Upload &amp; Index to RAG
          </button>
        </form>

        <div className="space-y-4 rounded-3xl bg-white p-6 shadow-sm">
          <h2 className="text-xl font-bold text-slate-900">2. Generate Modular Script</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <select
              value={gradeBand}
              onChange={(e) => setGradeBand(e.target.value as GradeBand)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="ages_5_7">Ages 5–7 (Grades 1–2)</option>
              <option value="ages_8_10">Ages 8–10 (Grades 3–5)</option>
            </select>
            <select
              value={tier}
              onChange={(e) => setTier(e.target.value as ScriptTier)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="tier_a_analogy">Tier A: Analogy</option>
              <option value="tier_b_standard">Tier B: Standard</option>
              <option value="tier_c_quick_revision">Tier C: Quick Revision</option>
            </select>
          </div>
          <p className="text-xs text-slate-500">
            Uses topic <strong>{topicId}</strong> &amp; title <strong>{title}</strong>.
          </p>
          <button
            type="button"
            disabled={busy}
            onClick={handleGenerate}
            className="rounded-full bg-blue-600 px-5 py-2 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {busy ? "Working..." : "Generate Lesson Script"}
          </button>
        </div>
      </div>

      <section className="space-y-4">
        <h2 className="text-2xl font-extrabold text-slate-900">3. HITL Validation Gate &amp; Renders</h2>
        {scripts.map((s) => (
          <div key={s.script_id} className="space-y-3 rounded-3xl bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-lg font-extrabold text-slate-900">{s.title}</h3>
                <p className="text-xs text-slate-500">
                  {s.script_id} · {s.tier} · Status: <strong>{s.status}</strong>
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => handleHitl(s.script_id, true)}
                  className="rounded-full bg-emerald-600 px-4 py-1.5 text-xs font-bold text-white hover:bg-emerald-700"
                >
                  Approve
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => handleHitl(s.script_id, false)}
                  className="rounded-full bg-rose-600 px-4 py-1.5 text-xs font-bold text-white hover:bg-rose-700"
                >
                  Reject
                </button>
                {s.status === "approved" && (
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleRender(s.script_id)}
                    className="rounded-full bg-indigo-600 px-4 py-1.5 text-xs font-bold text-white hover:bg-indigo-700"
                  >
                    Render MP4 Video
                  </button>
                )}
              </div>
            </div>

            <p className="text-sm text-slate-700">
              <strong>Hook:</strong> {s.comedic_hook}
            </p>
            <textarea
              rows={2}
              value={editedSummaries[s.script_id] ?? s.exam_summary_30s}
              onChange={(e) =>
                setEditedSummaries((prev) => ({ ...prev, [s.script_id]: e.target.value }))
              }
              className="w-full rounded-xl border border-slate-200 p-2 text-sm"
            />
            {renderedIds[s.script_id] && (
              <a
                href={`${API_BASE}/renders/${s.script_id}/watch`}
                target="_blank"
                rel="noreferrer"
                className="inline-block text-sm font-bold text-blue-600 underline"
              >
                Watch Rendered Video ({renderedIds[s.script_id]}s) ↗
              </a>
            )}
          </div>
        ))}
      </section>
    </div>
  );
}
