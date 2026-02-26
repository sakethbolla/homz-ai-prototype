/**
 * Typed API Client — all backend calls go through here.
 *
 * Teaching: Centralizing API calls in one file gives you:
 * 1. One place to set headers, handle errors, add auth tokens
 * 2. TypeScript generics enforce correct request/response types
 * 3. Components don't need to know about fetch(), URLs, or JSON parsing
 *
 * This is the frontend equivalent of the backend's service layer.
 */

import type {
  SearchRequest,
  SearchResponse,
  DecideRequest,
  DecideResponse,
  WorkflowStartResponse,
  WorkflowNextResponse,
} from "../types";

const API_BASE = "/api/v1";

/**
 * Teaching: This generic helper does three things every API call needs:
 * 1. Sets Content-Type header (tells the server we're sending JSON)
 * 2. Checks if the response is OK (throws if not)
 * 3. Parses the JSON response
 *
 * The generic type T means: "whatever type you pass, the return type matches."
 * So api<SearchResponse>(...) returns Promise<SearchResponse>
 */
async function api<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(
      (errorData as Record<string, string>).detail ||
        `API error: ${response.status}`
    );
  }

  return response.json() as Promise<T>;
}

// --- API Functions ---
// Each function wraps one backend endpoint with proper types.

export async function searchProperties(
  request: SearchRequest
): Promise<SearchResponse> {
  return api<SearchResponse>("/search", {
    method: "POST",
    body: JSON.stringify(request),
  });
}

export async function getDecision(
  request: DecideRequest
): Promise<DecideResponse> {
  return api<DecideResponse>("/decide", {
    method: "POST",
    body: JSON.stringify(request),
  });
}

export async function startWorkflow(): Promise<WorkflowStartResponse> {
  return api<WorkflowStartResponse>("/workflow/start", {
    method: "POST",
  });
}

export async function nextWorkflowStep(
  sessionId: string,
  answer: string
): Promise<WorkflowNextResponse> {
  return api<WorkflowNextResponse>(`/workflow/${sessionId}/next`, {
    method: "POST",
    body: JSON.stringify({ answer }),
  });
}

