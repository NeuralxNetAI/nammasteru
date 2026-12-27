import type { GradeBand, LessonScript, ScriptTier } from "@/contracts/lessonScript";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000";

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  role: string;
}

export interface QuizQuestion {
  question_id: string;
  prompt: string;
  options: string[];
  correct_index: number;
  encouraging_hint: string;
}

export interface AssessmentPack {
  assessment_id: string;
  script_id: string;
  topic_id: string;
  questions: QuizQuestion[];
}

export interface AssessmentResult {
  student_id: string;
  topic_id: string;
  correct_count: number;
  total_questions: number;
  score: number;
  feedback: string;
  next_recommended_tier: ScriptTier;
}

export interface RenderManifest {
  render_id: string;
  script_id: string;
  topic_id: string;
  video_path: string;
  total_duration_sec: number;
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || `Request failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export function teacherLogin(pin: string): Promise<AuthTokenResponse> {
  return apiFetch("/auth/teacher/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ pin, teacher_id: "teacher-local" }),
  });
}

export function studentSession(studentId: string): Promise<AuthTokenResponse> {
  return apiFetch("/auth/student/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ student_id: studentId }),
  });
}

export function listScripts(token: string): Promise<LessonScript[]> {
  return apiFetch("/scripts", {
    headers: { Authorization: `Bearer ${token}` },
  });
}

export function generateScript(
  token: string,
  payload: {
    topic_id: string;
    title: string;
    grade_band: GradeBand;
    tier: ScriptTier;
  }
): Promise<LessonScript> {
  return apiFetch("/scripts/generate", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
}

export function hitlReview(
  token: string,
  scriptId: string,
  decision: {
    approved: boolean;
    reviewer_notes?: string;
    edited_exam_summary_30s?: string;
  }
): Promise<LessonScript> {
  return apiFetch(`/scripts/${scriptId}/hitl`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(decision),
  });
}

export function renderVideo(token: string, scriptId: string): Promise<RenderManifest> {
  return apiFetch(`/renders/${scriptId}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
  });
}

export async function ingestCurriculum(
  token: string,
  formData: FormData
): Promise<{ doc_id: string; title: string; chunks: unknown[] }> {
  return apiFetch("/curriculum/ingest", {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: formData,
  });
}

export function getAssessment(token: string, scriptId: string): Promise<AssessmentPack> {
  return apiFetch(`/assessments/${scriptId}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
}

export function submitAssessment(
  token: string,
  scriptId: string,
  studentId: string,
  answers: Record<string, number>
): Promise<AssessmentResult> {
  return apiFetch(`/assessments/${scriptId}/submit`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ student_id: studentId, answers }),
  });
}
