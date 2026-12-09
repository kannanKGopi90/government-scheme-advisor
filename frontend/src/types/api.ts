export type UserRole = "citizen" | "admin";

export interface User {
  id: string;
  email: string;
  role: UserRole;
  is_active: boolean;
}

export interface AuthResponse {
  user: User;
  access_token: string;
  token_type: string;
}

export interface UserProfile {
  user_id: string;
  name: string;
  age: number | null;
  gender: string | null;
  occupation: string | null;
  state: string | null;
  annual_income: number | null;
  category: string | null;
  updated_at: string;
}

export interface ProfileUpdatePayload {
  name?: string;
  age?: number | null;
  gender?: string | null;
  occupation?: string | null;
  state?: string | null;
  annual_income?: number | null;
  category?: string | null;
}

export interface Scheme {
  id: string;
  slug: string;
  title: string;
  ministry: string | null;
  level: "central" | "state";
  state: string | null;
  eligible_categories: string[];
  eligible_occupations: string[];
  max_income: number | null;
  min_age: number | null;
  max_age: number | null;
  official_url: string | null;
  is_active: boolean;
}

export interface SchemeListResponse {
  items: Scheme[];
  total: number;
  page: number;
  limit: number;
}
