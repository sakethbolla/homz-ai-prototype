/**
 * TypeScript interfaces for API request/response types.
 *
 * Teaching: TypeScript interfaces define the SHAPE of data.
 * They don't exist at runtime (JavaScript has no types) —
 * they're erased during compilation. But they give you:
 * 1. Autocomplete in your IDE
 * 2. Compile-time error checking (catch bugs before running)
 * 3. Documentation (you can see what fields an API returns)
 *
 * These mirror the Pydantic models in the backend.
 * Keeping frontend types in sync with backend models is critical —
 * if they drift apart, you'll get runtime errors.
 */

// --- Search ---

export interface SearchRequest {
  query: string;
}

export interface PropertyResult {
  property: {
    name: string;
    price: number;
    bedrooms: number;
    sqft: number;
    year_built: number;
    description: string;
  };
  neighborhood: {
    name: string;
    city: string;
    walkability: number;
    crime_rate: string;
  };
  schools: Array<{ name: string; rating: number }>;
  amenities: Array<{ name: string; type: string }>;
  agent?: {
    name: string;
    rating: number;
    specialization: string;
  };
}

export interface SearchResponse {
  query: string;
  extracted_filters: Record<string, unknown>;
  results: PropertyResult[];
  summary: string;
  result_count: number;
}

// --- Decide ---

export interface DecideRequest {
  query: string;
  monthly_budget?: number;
  city?: string;
  timeline?: string;
}

export interface DecisionFactor {
  name: string;
  buy_value: string;
  rent_value: string;
  favors: "buy" | "rent" | "neutral";
}

export interface DecideResponse {
  query: string;
  recommendation: string;
  confidence: number;
  factors: DecisionFactor[];
  reasoning_steps: string[];
  summary: string;
  caveats: string[];
}

// --- Workflow ---

export interface WorkflowStartResponse {
  session_id: string;
  current_step: number;
  total_steps: number;
  step_name: string;
  question: string;
  examples: string[];
}

export interface WorkflowNextResponse {
  session_id: string;
  current_step: number;
  total_steps: number;
  status: "in_progress" | "completed";
  step_name?: string;
  question?: string;
  examples?: string[];
  ai_follow_up?: string;
  action_plan?: string[];
  collected_data?: Record<string, string>;
}

