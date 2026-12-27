import Link from "next/link";

export default function HomePage() {
  return (
    <div className="space-y-10 py-6">
      <section className="rounded-3xl bg-gradient-to-br from-blue-600 to-indigo-700 p-8 text-white shadow-lg">
        <p className="text-sm font-bold uppercase tracking-wider text-blue-100">
          100% Offline &amp; Kid-Safe Learning Studio
        </p>
        <h1 className="mt-2 text-4xl font-extrabold tracking-tight sm:text-5xl">
          Turn School Lessons into Animated Adventures
        </h1>
        <p className="mt-4 max-w-2xl text-lg text-blue-100">
          Built for ages 5–10 with local AI scripting, Kokoro voiceovers,
          teacher Human-In-The-Loop approval, and adaptive pacing.
        </p>
      </section>

      <section className="grid gap-6 md:grid-cols-2">
        <Link
          href="/student"
          className="group rounded-3xl border-2 border-amber-200 bg-amber-50 p-8 shadow-sm transition hover:-translate-y-1 hover:border-amber-400 hover:shadow-md"
        >
          <div className="text-4xl" aria-hidden="true">🦉🎬</div>
          <h2 className="mt-4 text-2xl font-extrabold text-amber-950">
            Student Canvas
          </h2>
          <p className="mt-2 text-amber-900/80">
            Pick your mascot buddy, watch approved animated lessons, and play
            adaptive quizzes.
          </p>
          <span className="mt-5 inline-block rounded-full bg-amber-500 px-5 py-2 text-sm font-bold text-white group-hover:bg-amber-600">
            Start Learning →
          </span>
        </Link>

        <Link
          href="/teacher"
          className="group rounded-3xl border-2 border-blue-200 bg-white p-8 shadow-sm transition hover:-translate-y-1 hover:border-blue-400 hover:shadow-md"
        >
          <div className="text-4xl" aria-hidden="true">👩‍🏫✅</div>
          <h2 className="mt-4 text-2xl font-extrabold text-slate-900">
            Teacher &amp; Parent Portal
          </h2>
          <p className="mt-2 text-slate-600">
            Upload syllabus PDFs, generate Tier A/B/C scripts with local AI,
            approve at the HITL gate, and render MP4 lessons.
          </p>
          <span className="mt-5 inline-block rounded-full bg-blue-600 px-5 py-2 text-sm font-bold text-white group-hover:bg-blue-700">
            Open Portal →
          </span>
        </Link>
      </section>
    </div>
  );
}
