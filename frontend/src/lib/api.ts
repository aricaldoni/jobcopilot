/**
 * API client for the JobCopilot FastAPI backend.
 *
 * During development, uses X-User-Id header for auth.
 * When P2 (Google OAuth + JWT) ships, swap to Bearer token.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Temporary dev user ID — will be replaced by JWT auth (P2)
const DEV_USER_ID = process.env.NEXT_PUBLIC_DEV_USER_ID || "";

// ---------- Types ----------

export interface FitAnalysis {
  score: "STRONG" | "MODERATE" | "WEAK" | "INSUFFICIENT";
  summary: string;
  strengths: string[];
  gaps: string[];
}

export interface JobAnalysisResponse {
  sufficient: boolean;
  language: "es" | "en" | "pt";
  company: string;
  jobTitle: string;
  fit: FitAnalysis;
  cv: string;
  coverLetter: string;
}

export interface BaseCVRead {
  id: string;
  content: string;
  is_active: boolean;
  created_at: string;
}

export interface ApplicationListItem {
  id: string;
  company: string;
  job_title: string;
  job_url: string | null;
  fit_score: string;
  language: string;
  sufficient: boolean;
  application_date: string;
  created_at: string;
}

export interface ApplicationDetail extends ApplicationListItem {
  job_description: string;
  fit_summary: string | null;
  fit_strengths: string[];
  fit_gaps: string[];
  tailored_cv: string | null;
  cover_letter: string | null;
  claude_input_tokens: number | null;
  claude_output_tokens: number | null;
  updated_at: string;
}

export interface UserRead {
  id: string;
  email: string;
  name: string;
  professional_name: string | null;
  picture_url: string | null;
  preferred_language: string | null;
  created_at: string;
}

// ---------- Helpers ----------

function headers(): HeadersInit {
  return {
    "Content-Type": "application/json",
    "X-User-Id": DEV_USER_ID,
  };
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `API error ${res.status}`);
  }
  return res.json();
}

// ---------- Analysis ----------

export async function analyzeJob(
  jobDescription: string,
  url?: string
): Promise<JobAnalysisResponse> {
  const res = await fetch(`${API_BASE}/analysis/analyze`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ job_description: jobDescription, url: url || null }),
  });
  return handleResponse<JobAnalysisResponse>(res);
}

// ---------- Base CVs ----------

export async function listBaseCVs(): Promise<BaseCVRead[]> {
  const res = await fetch(`${API_BASE}/base-cvs`, { headers: headers() });
  return handleResponse<BaseCVRead[]>(res);
}

export async function createBaseCV(content: string): Promise<BaseCVRead> {
  const res = await fetch(`${API_BASE}/base-cvs`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ content }),
  });
  return handleResponse<BaseCVRead>(res);
}

// ---------- Applications (History) ----------

export async function listApplications(
  limit = 50,
  offset = 0
): Promise<ApplicationListItem[]> {
  const res = await fetch(
    `${API_BASE}/applications?limit=${limit}&offset=${offset}`,
    { headers: headers() }
  );
  return handleResponse<ApplicationListItem[]>(res);
}

export async function getApplication(id: string): Promise<ApplicationDetail> {
  const res = await fetch(`${API_BASE}/applications/${id}`, {
    headers: headers(),
  });
  return handleResponse<ApplicationDetail>(res);
}

// ---------- User ----------

export async function getMe(): Promise<UserRead> {
  const res = await fetch(`${API_BASE}/users/me`, { headers: headers() });
  return handleResponse<UserRead>(res);
}

export async function updateMe(
  data: Partial<Pick<UserRead, "professional_name" | "preferred_language">>
): Promise<UserRead> {
  const res = await fetch(`${API_BASE}/users/me`, {
    method: "PATCH",
    headers: headers(),
    body: JSON.stringify(data),
  });
  return handleResponse<UserRead>(res);
}
