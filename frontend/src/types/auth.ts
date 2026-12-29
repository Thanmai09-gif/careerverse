export interface HealthResponse {
  status: "ok" | "degraded";
  app: string;
  environment: string;
  database: "connected" | "unreachable";
  phase: string;
}

export interface User {
  id: string;
  email: string;
  role: "student" | "admin";
  is_active: boolean;
  full_name: string | null;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in_minutes: number;
  user: User;
}

export interface EducationRecord {
  id: string;
  degree: string;
  branch: string;
  institution: string;
  gpa_value: number;
  gpa_scale: number;
  graduation_year: number;
}

export interface StudentProfile {
  id: string;
  user_id: string;
  full_name: string;
  bio: string | null;
  career_goal: string | null;
  programming_languages: string[];
  preferred_industries: string[];
  preferred_locations: string[];
  projects_json: Array<{ title: string; description: string; tech_stack: string[] }>;
  certifications_json: Array<{ name: string; issuer: string; year?: number | null }>;
  interests_riasec: Record<string, number>;
  profile_completion_pct: number;
  education_records: EducationRecord[];
  updated_at: string;
}

export interface StudentProfileUpdatePayload {
  full_name?: string;
  bio?: string | null;
  career_goal?: string | null;
  programming_languages?: string[];
  preferred_industries?: string[];
  preferred_locations?: string[];
}

export interface EducationCreatePayload {
  degree: string;
  branch: string;
  institution: string;
  gpa_value: number;
  gpa_scale: number;
  graduation_year: number;
}
