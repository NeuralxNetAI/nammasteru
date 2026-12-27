export type GradeBand = "ages_5_7" | "ages_8_10";

export type ScriptTier =
  | "tier_a_analogy"
  | "tier_b_standard"
  | "tier_c_quick_revision";

export type ScriptStatus = "draft" | "pending_hitl" | "approved" | "rejected";

export type EmotionTag =
  | "happy"
  | "curious"
  | "excited"
  | "encouraging"
  | "thoughtful"
  | "celebrating";

export interface DialogueLine {
  speaker: string;
  text: string;
  emotion: EmotionTag;
}

export interface SceneBlock {
  scene_number: number;
  heading: string;
  duration_sec: number;
  visual_cue: string;
  latex_expressions: string[];
  dialogue: DialogueLine[];
}

export interface LessonScript {
  script_id: string;
  topic_id: string;
  title: string;
  grade_band: GradeBand;
  tier: ScriptTier;
  status: ScriptStatus;
  comedic_hook: string;
  syllabus_analogy: string;
  exam_summary_30s: string;
  scenes: SceneBlock[];
}
