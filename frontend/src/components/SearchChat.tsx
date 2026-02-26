import { useState } from "react";
import { searchProperties } from "../api/client";
import type { SearchResponse, PropertyResult } from "../types";

export default function SearchChat() {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const data = await searchProperties({ query });
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-900">Property Search</h2>
      <p className="text-sm text-gray-500 mt-1 mb-6">
        Ask in natural language — the AI extracts filters, queries the graph database,
        and summarizes results.
      </p>

      {/* Search Form */}
      <form onSubmit={handleSubmit} className="flex gap-3 mb-6">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder='Try: "3-bed house under $500K in Austin near good schools"'
          className="flex-1 px-4 py-3 rounded-xl border border-gray-300 text-sm focus:outline-none focus:ring-2 focus:ring-orange-500 focus:border-orange-500 bg-white"
          disabled={loading}
        />
        <button
          type="submit"
          className="px-6 py-3 rounded-xl bg-orange-500 hover:bg-orange-600 text-white font-semibold text-sm transition-colors disabled:opacity-50 cursor-pointer"
          disabled={loading}
        >
          {loading ? "Searching..." : "Search"}
        </button>
      </form>

      {/* Error */}
      {error && (
        <div className="p-3 bg-red-50 text-red-600 rounded-xl mb-4 text-sm">
          {error}
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-4">
          {/* AI Summary */}
          <div className="p-5 bg-orange-50 rounded-xl border border-orange-200">
            <h3 className="text-sm font-semibold text-orange-800 mb-2">AI Summary</h3>
            <p className="text-sm leading-relaxed text-gray-700">{result.summary}</p>
          </div>

          {/* Extracted Filters */}
          <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
            <h4 className="text-xs font-semibold text-gray-500 mb-2 uppercase tracking-wide">
              Extracted Filters
            </h4>
            <pre className="text-xs bg-gray-100 p-3 rounded-lg overflow-auto">
              {JSON.stringify(result.extracted_filters, null, 2)}
            </pre>
          </div>

          {/* Property Cards */}
          <h3 className="text-base font-semibold text-gray-900">
            {result.result_count} Properties Found
          </h3>
          {result.results.map((item, index) => (
            <PropertyCard key={index} data={item} />
          ))}
        </div>
      )}
    </div>
  );
}

function PropertyCard({ data }: { data: PropertyResult }) {
  const { property, neighborhood, schools, amenities } = data;

  return (
    <div className="p-5 border border-gray-200 rounded-xl hover:shadow-md transition-shadow bg-white">
      <div className="flex justify-between items-start mb-2">
        <h4 className="text-base font-semibold text-gray-900">{property.name}</h4>
        <span className="text-lg font-bold text-orange-600">
          ${property.price.toLocaleString()}
        </span>
      </div>
      <p className="text-sm text-gray-500 mb-3">{property.description}</p>
      <div className="flex flex-wrap gap-3 text-xs text-gray-500 mb-3">
        <span className="px-2.5 py-1 bg-gray-100 rounded-full">{property.bedrooms} bed</span>
        <span className="px-2.5 py-1 bg-gray-100 rounded-full">{property.sqft.toLocaleString()} sqft</span>
        <span className="px-2.5 py-1 bg-gray-100 rounded-full">Built {property.year_built}</span>
        <span className="px-2.5 py-1 bg-gray-100 rounded-full">
          {neighborhood.name}, {neighborhood.city}
        </span>
        <span className="px-2.5 py-1 bg-gray-100 rounded-full">Walk: {neighborhood.walkability}</span>
      </div>
      {schools.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-2">
          {schools.map((s, i) => (
            <span key={i} className="px-2 py-0.5 bg-orange-50 rounded text-xs text-orange-700">
              {s.name} ({s.rating}/10)
            </span>
          ))}
        </div>
      )}
      {amenities.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {amenities.map((a, i) => (
            <span key={i} className="px-2 py-0.5 bg-green-50 rounded text-xs text-green-700">
              {a.name}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
