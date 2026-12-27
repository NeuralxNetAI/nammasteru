"""Stage 2: Adaptive Assessment Agent (Quiz Generation + Mastery Matrix Feedback Loop)."""

from __future__ import annotations

import uuid

from nammasteru.agents.profiling import MasteryPacingController
from nammasteru.domain.assessment import AssessmentPack, AssessmentResult, AssessmentSubmission, QuizQuestion
from nammasteru.domain.scripting import LessonScript


class AdaptiveAssessmentAgent:
    """Formulates kid-friendly quizzes from approved scripts and updates mastery."""

    def __init__(self, pacing_controller: MasteryPacingController) -> None:
        self.pacing_controller = pacing_controller

    def generate_quiz(self, script: LessonScript) -> AssessmentPack:
        """Create targeted multiple-choice questions from the lesson's scenes & summary."""
        questions = [
            QuizQuestion(
                question_id="q1",
                prompt=f"What was Pip the Owl teaching us about in '{script.title}'?",
                options=[
                    script.title,
                    "How to sleep all day",
                    "Driving a race car",
                ],
                correct_index=0,
                encouraging_hint=f"Remember Pip's fun story: {script.comedic_hook[:80]}",
            ),
            QuizQuestion(
                question_id="q2",
                prompt=f"Which analogy best matches '{script.title}'?",
                options=[
                    "Forgetting everything right away",
                    script.syllabus_analogy,
                    "Skipping every step",
                ],
                correct_index=1,
                encouraging_hint="Think back to Scene 1 when Pip shared the analogy!",
            ),
        ]
        return AssessmentPack(
            assessment_id=f"asmt-{uuid.uuid4().hex[:10]}",
            script_id=script.script_id,
            topic_id=script.topic_id,
            questions=questions,
        )

    def grade_submission(self, pack: AssessmentPack, submission: AssessmentSubmission) -> AssessmentResult:
        """Grade answers and update the student's Mastery Matrix score."""
        correct = sum(
            1
            for q in pack.questions
            if submission.answers.get(q.question_id) == q.correct_index
        )
        total = len(pack.questions)
        score = correct / total if total else 0.0
        delta = 0.25 if score >= 0.8 else (-0.15 if score < 0.5 else 0.05)

        self.pacing_controller.update_mastery(submission.student_id, pack.topic_id, delta)
        decision = self.pacing_controller.decide_tier(submission.student_id, pack.topic_id)

        feedback = (
            "Awesome job! Pip the Owl is doing a happy dance!"
            if score >= 0.8
            else "Great effort! Let's try a fun story analogy next time."
        )
        return AssessmentResult(
            student_id=submission.student_id,
            topic_id=pack.topic_id,
            correct_count=correct,
            total_questions=total,
            score=round(score, 2),
            feedback=feedback,
            next_recommended_tier=decision.recommended_tier,
        )
