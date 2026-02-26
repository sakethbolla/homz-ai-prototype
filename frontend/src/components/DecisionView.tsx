import { useState } from "react";
import { getDecision } from "../api/client";
import type { DecideResponse } from "../types";

export default function DecisionView() {
  const [query, setQuery] = useState("");
  const [budget, setBudget] = useState("");
  const [city, setCity] = useState("");
  const [timeline, setTimeline] = useState("");
  const [result, setResult] = useState<DecideResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const data = await getDecision({
        query,
        monthly_budget: budget ? parseFloat(budget) : undefined,
        city: city || undefined,
        timeline: timeline || undefined,
      });
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-900">Buy vs. Rent</h2>
      <p className="text-sm text-gray-500 mt-1 mb-6">
        AI-powered chain-of-thought analysis to help you decide.
      </p>

      <form onSubmit={handleSubmit} className="mb-6 space-y-3">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder='e.g., "Should I buy or rent in Austin with a $3K/month budget?"'
          className="w-full px-4 py-3 rounded-xl border border-gray-300 text-sm focus:outline-none focus:ring-2 focus:ring-orange-500 focus:border-orange-500 bg-white"
        />
        <div className="flex gap-3">
          <input
            type="number"
            value={budget}
            onChange={(e) => setBudget(e.target.value)}
            placeholder="Monthly budget ($)"
            className="flex-1 px-3 py-2.5 rounded-xl border border-gray-300 text-sm focus:outline-none focus:ring-2 focus:ring-orange-500 bg-white"
          />
          <input
            type="text"
            value={city}
            onChange={(e) => setCity(e.target.value)}
            placeholder="City"
            className="flex-1 px-3 py-2.5 rounded-xl border border-gray-300 text-sm focus:outline-none focus:ring-2 focus:ring-orange-500 bg-white"
          />
          <input
            type="text"
            value={timeline}
            onChange={(e) => setTimeline(e.target.value)}
            placeholder="Timeline (e.g. 3-5 years)"
            className="flex-1 px-3 py-2.5 rounded-xl border border-gray-300 text-sm focus:outline-none focus:ring-2 focus:ring-orange-500 bg-white"
          />
          <button
            type="submit"
            className="px-6 py-2.5 rounded-xl bg-orange-500 hover:bg-orange-600 text-white font-semibold text-sm transition-colors disabled:opacity-50 whitespace-nowrap cursor-pointer"
            disabled={loading}
          >
            {loading ? "Analyzing..." : "Analyze"}
          </button>
        </div>
      </form>

      {error && (
        <div className="p-3 bg-red-50 text-red-600 rounded-xl mb-4 text-sm">{error}</div>
      )}

      {result && (
        <div className="space-y-4">
          {/* Recommendation Card */}
          <div
            className={`p-5 rounded-xl border-2 ${
              result.recommendation === "buy"
                ? "border-green-400 bg-green-50/30"
                : "border-amber-400 bg-amber-50/30"
            }`}
          >
            <div className="flex justify-between items-center mb-3">
              <span className="text-sm font-semibold text-gray-700">Recommendation</span>
              <span
                className={`px-4 py-1.5 rounded-full font-bold text-sm ${
                  result.recommendation === "buy"
                    ? "bg-green-100 text-green-700"
                    : "bg-amber-100 text-amber-700"
                }`}
              >
                {result.recommendation.toUpperCase()}
              </span>
            </div>
            <div className="flex items-center gap-3 mb-3">
              <span className="text-xs text-gray-500">Confidence:</span>
              <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className="h-full bg-orange-500 rounded-full transition-all duration-500"
                  style={{ width: `${result.confidence * 100}%` }}
                />
              </div>
              <span className="text-xs font-semibold text-gray-700">
                {Math.round(result.confidence * 100)}%
              </span>
            </div>
            <p className="text-sm leading-relaxed text-gray-700">{result.summary}</p>
          </div>

          {/* Comparison Table */}
          {result.factors.length > 0 && (
            <div>
              <h3 className="text-base font-semibold text-gray-900 mb-3">Factor Comparison</h3>
              <div className="overflow-hidden rounded-xl border border-gray-200">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50">
                      <th className="text-left px-4 py-3 font-semibold text-gray-600">Factor</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-600">Buy</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-600">Rent</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-600">Favors</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.factors.map((f, i) => (
                      <tr key={i} className="border-t border-gray-100">
                        <td className="px-4 py-3 text-gray-700">{f.name}</td>
                        <td className="px-4 py-3 text-gray-600">{f.buy_value}</td>
                        <td className="px-4 py-3 text-gray-600">{f.rent_value}</td>
                        <td className="px-4 py-3">
                          <span
                            className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                              f.favors === "buy"
                                ? "bg-green-100 text-green-700"
                                : f.favors === "rent"
                                  ? "bg-amber-100 text-amber-700"
                                  : "bg-gray-100 text-gray-500"
                            }`}
                          >
                            {f.favors}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Reasoning Steps */}
          {result.reasoning_steps.length > 0 && (
            <div className="p-5 bg-gray-50 rounded-xl">
              <h3 className="text-base font-semibold text-gray-900 mb-3">Chain-of-Thought Reasoning</h3>
              <ol className="list-decimal pl-5 space-y-1.5">
                {result.reasoning_steps.map((step, i) => (
                  <li key={i} className="text-sm leading-relaxed text-gray-600">
                    {step}
                  </li>
                ))}
              </ol>
            </div>
          )}

          {/* Caveats */}
          {result.caveats.length > 0 && (
            <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl">
              <h4 className="text-sm font-semibold text-amber-800 mb-2">Important Caveats</h4>
              <ul className="list-disc pl-5 space-y-1">
                {result.caveats.map((c, i) => (
                  <li key={i} className="text-sm text-amber-700">{c}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
