import { apiClient } from "./client";
import type {
  EducationCreatePayload,
  EducationRecord,
  HealthResponse,
  StudentProfile,
  StudentProfileUpdatePayload,
  TokenResponse,
  User,
} from "../types/auth";

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>("/health");
  return data;
}

export async function registerUser(payload: {
  email: string;
  password: string;
  full_name: string;
}): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/auth/register", payload);
  return data;
}

export async function loginUser(payload: {
  email: string;
  password: string;
}): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/auth/login", payload);
  return data;
}

export async function fetchMe(): Promise<User> {
  const { data } = await apiClient.get<User>("/auth/me");
  return data;
}

export async function fetchMyProfile(): Promise<StudentProfile> {
  const { data } = await apiClient.get<StudentProfile>("/students/me/profile");
  return data;
}

export async function updateMyProfile(
  payload: StudentProfileUpdatePayload
): Promise<StudentProfile> {
  const { data } = await apiClient.put<StudentProfile>("/students/me/profile", payload);
  return data;
}

export async function addEducationRecord(
  payload: EducationCreatePayload
): Promise<EducationRecord> {
  const { data } = await apiClient.post<EducationRecord>("/students/me/education", payload);
  return data;
}
