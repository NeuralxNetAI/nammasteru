"use client";

import { useEffect, useState } from "react";
import type { LessonScript } from "@/contracts/lessonScript";
import {
  API_BASE,
  type AssessmentPack,
  type AssessmentResult,
  getAssessment,
  listScripts,
  studentSession,
  submitAssessment,
} from "@/lib/api";

const MASCOTS = [
  { id: "owl_pip", name: "Pip the Owl", emoji: "🦉", badge: "bg-amber-100 border-amber-300" },
  { id: "bear_bubu", name: "Bubu the Bear", emoji: "🐻", badge: "bg-emerald-100 border-emerald-300" },
  { id: "fox_zuzu", name: "Zuzu the Fox", emoji: "🦊", badge: "bg-orange-100 border-orange-300" },
];

export default function StudentCanvasPage() {
  const [studentId, setStudentId] = useState("kid-01");
  const [token, setToken] = useState<string | null>(null);
  const [mascot, setMascot] = useState(MASCOTS[0]);
  const [scripts, setScripts] = useState<LessonScript[]>([]);
  const [selected, setSelected] = useState<LessonScript | null>(null);
  const [quiz, setQuiz] = useState<AssessmentPack | null>(null);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [quizResult, setQuizResult] = useState<AssessmentResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [videoError, setVideoError] = useState(false);

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        setError(null);
        const auth = await studentSession(studentId);
        if (!active) return;
        setToken(auth.access_token);
        const approved = await listScripts(auth.access_token);
        if (!active) return;
        setScripts(approved);
        if (approved.length > 0 && !selected) {
          setSelected(approved[0]);
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Unable to connect to orchestrator.");
      }
    }
    init();
    return () => {
      active = false;
    };
  }, [studentId]);

  async function handleLoadQuiz() {
    if (!token || !selected) return;
    setError(null);
    setQuizResult(null);
    setAnswers({});
    try {
      const pack = await getAssessment(token, selected.script_id);
      setQuiz(pack);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load quiz.");
    }
  }

  async function handleSubmitQuiz() {
    if (!token || !selected || !quiz) return;
    try {
      const res = await submitAssessment(token, selected.script_id, studentId, answers);
      setQuizResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit quiz.");
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl bg-white p-6 shadow-sm">
        <div className="flex items-center gap-4">
          <div className={`flex h-16 w-16 items-center justify-center rounded-2xl border-2 text-4xl ${mascot.badge}`}>
            {mascot.emoji}
          </div>
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900">
              Hi! I&apos;m {mascot.name}
            </h1>
            <p className="text-sm text-slate-600">
              Pick a mascot skin below and choose an approved lesson to watch!
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {MASCOTS.map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => setMascot(m)}
              className={`rounded-full border px-3 py-1.5 text-sm font-semibold transition ${
                mascot.id === m.id
                  ? "border-blue-600 bg-blue-600 text-white"
                  : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
              }`}
            >
              {m.emoji} {m.name}
            </button>
          ))}
          <input
            aria-label="Student ID"
            value={studentId}
            onChange={(e) => setStudentId(e.target.value || "kid-01")}
            className="w-28 rounded-full border border-slate-300 px-3 py-1.5 text-sm font-medium"
          />
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {error}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <aside className="space-y-3 rounded-3xl bg-white p-5 shadow-sm">
          <h2 className="text-lg font-bold text-slate-900">Approved Lessons</h2>
          {scripts.length === 0 ? (
            <p className="text-sm text-slate-500">
              No approved lessons yet. Ask a teacher to approve one in the Teacher Portal!
            </p>
          ) : (
            <ul className="space-y-2">
              {scripts.map((s) => (
                <li key={s.script_id}>
                  <button
                    type="button"
                    onClick={() => {
                      setSelected(s);
                      setQuiz(null);
                      setQuizResult(null);
                      setVideoError(false);
                    }}
                    className={`w-full rounded-2xl border p-3 text-left transition ${
                      selected?.script_id === s.script_id
                        ? "border-blue-500 bg-blue-50"
                        : "border-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    <div className="font-bold text-slate-900">{s.title}</div>
                    <div className="mt-1 text-xs font-medium text-blue-700">
                      {s.tier} · {s.grade_band}
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </aside>

        <section className="space-y-6 lg:col-span-2">
          {selected && (
            <>
              <div className="rounded-3xl bg-white p-6 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-2xl font-extrabold text-slate-900">{selected.title}</h2>
                  <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-800">
                    HITL Approved
                  </span>
                </div>
                <p className="mt-2 text-sm text-slate-600">{selected.comedic_hook}</p>

                <div className="mt-4 overflow-hidden rounded-2xl bg-slate-900">
                  {videoError ? (
                    <div className="p-8 text-center text-sm text-slate-200">
                      This lesson hasn&apos;t been rendered to MP4 yet. Ask a teacher to click{" "}
                      <strong>Render MP4 Video</strong> in the Teacher Portal!
                    </div>
                  ) : (
                    <video
                      key={selected.script_id}
                      controls
                      onError={() => setVideoError(true)}
                      className="aspect-video w-full"
                    >
                      <source
                        src={`${API_BASE}/renders/${selected.script_id}/video`}
                        type="video/mp4"
                      />
                    </video>
                  )}
                </div>

                <div className="mt-4 rounded-2xl bg-blue-50 p-4 text-sm text-blue-950">
                  <strong>30-Second Recap:</strong> {selected.exam_summary_30s}
                </div>
              </div>

              <div className="rounded-3xl bg-white p-6 shadow-sm">
                <div className="flex items-center justify-between">
                  <h3 className="text-xl font-bold text-slate-900">
                    {mascot.emoji} Quick Quiz Challenge
                  </h3>
                  <button
                    type="button"
                    onClick={handleLoadQuiz}
                    className="rounded-full bg-amber-500 px-4 py-2 text-sm font-bold text-white hover:bg-amber-600"
                  >
                    {quiz ? "Reset Quiz" : "Start Quiz"}
                  </button>
                </div>

                {quiz && (
                  <div className="mt-4 space-y-4">
                    {quiz.questions.map((q) => (
                      <div key={q.question_id} className="rounded-2xl border border-slate-200 p-4">
                        <p className="font-bold text-slate-900">{q.prompt}</p>
                        <div className="mt-2 space-y-2">
                          {q.options.map((opt, idx) => (
                            <label
                              key={idx}
                              className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-100 p-2 hover:bg-slate-50"
                            >
                              <input
                                type="radio"
                                name={q.question_id}
                                checked={answers[q.question_id] === idx}
                                onChange={() =>
                                  setAnswers((prev) => ({ ...prev, [q.question_id]: idx }))
                                }
                              />
                              <span className="text-sm text-slate-800">{opt}</span>
                            </label>
                          ))}
                        </div>
                      </div>
                    ))}
                    <button
                      type="button"
                      onClick={handleSubmitQuiz}
                      className="rounded-full bg-blue-600 px-6 py-2.5 text-sm font-bold text-white hover:bg-blue-700"
                    >
                      Check My Answers!
                    </button>
                  </div>
                )}

                {quizResult && (
                  <div className="mt-4 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-950">
                    <p className="text-lg font-extrabold">
                      Score: {quizResult.correct_count}/{quizResult.total_questions} ({Math.round(quizResult.score * 100)}%)
                    </p>
                    <p className="mt-1 text-sm">{quizResult.feedback}</p>
                    <p className="mt-1 text-xs font-semibold text-emerald-800">
                      Next Recommended Pacing Tier: {quizResult.next_recommended_tier}
                    </p>
                  </div>
                )}
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
