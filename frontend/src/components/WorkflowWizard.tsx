import { useState } from "react";
import { startWorkflow, nextWorkflowStep } from "../api/client";
import type { WorkflowStartResponse, WorkflowNextResponse } from "../types";

type WizardState =
  | { status: "idle" }
  | { status: "started"; data: WorkflowStartResponse }
  | { status: "in_progress"; sessionId: string; data: WorkflowNextResponse }
  | { status: "completed"; data: WorkflowNextResponse };

export default function WorkflowWizard() {
  const [state, setState] = useState<WizardState>({ status: "idle" });
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<
    Array<{ question: string; answer: string; followUp?: string }>
  >([]);

  const handleStart = async () => {
    setLoading(true);
    setError(null);
    setHistory([]);

    try {
      const data = await startWorkflow();
      setState({ status: "started", data });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start workflow");
    } finally {
      setLoading(false);
    }
  };

  const handleAnswer = async () => {
    if (!answer.trim()) return;

    const sessionId =
      state.status === "started"
        ? state.data.session_id
        : state.status === "in_progress"
          ? state.sessionId
          : "";

    const currentQuestion =
      state.status === "started"
        ? state.data.question
        : state.status === "in_progress"
          ? (state.data.question ?? "")
          : "";

    setLoading(true);
    setError(null);

    try {
      const data = await nextWorkflowStep(sessionId, answer);

      setHistory((prev) => [
        ...prev,
        {
          question: currentQuestion,
          answer: answer,
          followUp: data.ai_follow_up ?? undefined,
        },
      ]);

      setAnswer("");

      if (data.status === "completed") {
        setState({ status: "completed", data });
      } else {
        setState({ status: "in_progress", sessionId, data });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit answer");
    } finally {
      setLoading(false);
    }
  };

  const totalSteps =
    state.status === "started"
      ? state.data.total_steps
      : state.status === "in_progress"
        ? state.data.total_steps
        : state.status === "completed"
          ? state.data.total_steps
          : 4;

  const currentStep =
    state.status === "started"
      ? 0
      : state.status === "in_progress"
        ? state.data.current_step
        : state.status === "completed"
          ? totalSteps
          : 0;

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-900">Home-Buying Workflow</h2>
      <p className="text-sm text-gray-500 mt-1 mb-6">
        Step through a personalized questionnaire to get a tailored action plan.
      </p>

      {/* Progress Bar */}
      {state.status !== "idle" && (
        <div className="flex items-center gap-3 mb-6">
          <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-orange-500 rounded-full transition-all duration-400"
              style={{ width: `${(currentStep / totalSteps) * 100}%` }}
            />
          </div>
          <span className="text-xs text-gray-500 whitespace-nowrap">
            Step {Math.min(currentStep + 1, totalSteps)} of {totalSteps}
          </span>
        </div>
      )}

      {/* Idle — Start Button */}
      {state.status === "idle" && (
        <div className="text-center py-16">
          <p className="text-gray-400 text-sm mb-6">
            Answer 4 questions and get a personalized home-buying plan.
          </p>
          <button
            onClick={handleStart}
            className="px-8 py-4 rounded-xl bg-orange-500 hover:bg-orange-600 text-white font-semibold text-lg transition-colors disabled:opacity-50 cursor-pointer"
            disabled={loading}
          >
            {loading ? "Starting..." : "Start Workflow"}
          </button>
        </div>
      )}

      {/* History */}
      <div className="space-y-3">
        {history.map((h, i) => (
          <div key={i} className="p-4 bg-gray-50 rounded-xl border-l-3 border-orange-400">
            <div className="text-xs text-gray-400 mb-1">{h.question}</div>
            <div className="text-sm font-semibold text-gray-800">{h.answer}</div>
            {h.followUp && (
              <div className="text-sm text-green-600 mt-2 italic">{h.followUp}</div>
            )}
          </div>
        ))}
      </div>

      {/* Current Question */}
      {(state.status === "started" || state.status === "in_progress") && (
        <div className="p-5 bg-orange-50 rounded-xl border border-orange-200 mt-4">
          <h3 className="text-base font-semibold text-orange-900 mb-3">
            {state.status === "started"
              ? state.data.question
              : state.data.question}
          </h3>

          {/* Example answers */}
          <div className="flex flex-wrap gap-2 mb-4">
            {(state.status === "started"
              ? state.data.examples
              : state.data.examples ?? []
            ).map((ex, i) => (
              <button
                key={i}
                onClick={() => setAnswer(ex)}
                className="px-3 py-1.5 rounded-full border border-orange-300 bg-white text-xs text-orange-600 hover:bg-orange-50 cursor-pointer transition-colors"
              >
                {ex}
              </button>
            ))}
          </div>

          <div className="flex gap-3">
            <input
              type="text"
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleAnswer()}
              placeholder="Type your answer..."
              className="flex-1 px-4 py-2.5 rounded-xl border border-gray-300 text-sm focus:outline-none focus:ring-2 focus:ring-orange-500 bg-white"
              disabled={loading}
            />
            <button
              onClick={handleAnswer}
              className="px-5 py-2.5 rounded-xl bg-orange-500 hover:bg-orange-600 text-white font-semibold text-sm transition-colors disabled:opacity-50 cursor-pointer"
              disabled={loading || !answer.trim()}
            >
              {loading ? "..." : "Next"}
            </button>
          </div>
        </div>
      )}

      {/* Completed — Action Plan */}
      {state.status === "completed" && state.data.action_plan && (
        <div className="p-6 bg-green-50 rounded-xl border border-green-200 mt-4">
          <h3 className="text-lg font-bold text-green-800 mb-4">
            Your Personalized Action Plan
          </h3>
          <ol className="list-decimal pl-5 space-y-2">
            {state.data.action_plan.map((step, i) => (
              <li key={i} className="text-sm leading-relaxed text-green-700">
                {step}
              </li>
            ))}
          </ol>
          <button
            onClick={handleStart}
            className="mt-4 px-5 py-2 rounded-xl border border-green-400 bg-white text-green-700 font-semibold text-sm hover:bg-green-50 cursor-pointer transition-colors"
          >
            Start Over
          </button>
        </div>
      )}

      {error && (
        <div className="p-3 bg-red-50 text-red-600 rounded-xl mt-4 text-sm">{error}</div>
      )}
    </div>
  );
}
