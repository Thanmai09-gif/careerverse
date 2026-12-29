import { apiClient } from "./client";

// --- Dashboard ---
export const fetchDashboard = async () => (await apiClient.get("/students/me/dashboard")).data;

// --- Engine 1: Career Intelligence ---
export const fetchCareerRoles = async () => (await apiClient.get("/career/roles")).data;
export const fetchCareerRoleDetail = async (id: string) =>
  (await apiClient.get(`/career/roles/${id}`)).data;
export const fetchAptitudeQuestions = async () =>
  (await apiClient.get("/career/aptitude/questions")).data;
export const fetchLatestAptitude = async () =>
  (await apiClient.get("/career/aptitude/latest")).data;
export const submitAptitude = async (answers: Record<string, number>) =>
  (await apiClient.post("/career/aptitude/submit", { answers })).data;
export const generateRecommendations = async (topN = 6) =>
  (await apiClient.post(`/career/recommendations/generate?top_n=${topN}`)).data;
export const fetchRecommendations = async () =>
  (await apiClient.get("/career/recommendations")).data;
export const fetchAssessments = async () => (await apiClient.get("/career/assessments")).data;
export const submitAssessment = async (id: string, answers: Record<string, number>) =>
  (await apiClient.post(`/career/assessments/${id}/submit`, { answers })).data;

// --- Engine 2: Competency & Skill Gaps ---
export const fetchSkillsTaxonomy = async () => (await apiClient.get("/competencies/skills")).data;
export const fetchMySkills = async () => (await apiClient.get("/competencies/my-skills")).data;
export const updateMySkills = async (
  items: Array<{ skill_id: string; reported_proficiency: number }>
) => (await apiClient.put("/competencies/my-skills", { items })).data;
export const extractSkillsText = async (text: string, saveAsEvidence: boolean) =>
  (
    await apiClient.post("/competencies/extract-skills", {
      text,
      save_as_project_evidence: saveAsEvidence,
    })
  ).data;
export const createGapReport = async (careerRoleId: string) =>
  (await apiClient.post("/competencies/gap-analysis", { career_role_id: careerRoleId })).data;
export const fetchLatestGapReport = async () =>
  (await apiClient.get("/competencies/gap-reports/latest")).data;
export const fetchCompetencyHeatmap = async () =>
  (await apiClient.get("/competencies/heatmap")).data;

// --- Engine 3: Adaptive AI Learning ---
export const fetchLearningStatus = async () => (await apiClient.get("/learning/status")).data;
export const fetchDocuments = async () => (await apiClient.get("/learning/documents")).data;
export const uploadDocument = async (file: File) => {
  const form = new FormData();
  form.append("file", file);
  return (
    await apiClient.post("/learning/documents/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
    })
  ).data;
};
export const deleteDocument = async (docId: string) =>
  apiClient.delete(`/learning/documents/${docId}`);
export const askRagTutor = async (payload: {
  question: string;
  document_id?: string | null;
  session_id?: string | null;
}) => (await apiClient.post("/learning/chat", payload)).data;
export const fetchQuizzes = async () => (await apiClient.get("/learning/quizzes")).data;
export const generateQuiz = async (payload: {
  document_id: string;
  num_questions: number;
  difficulty: string;
  skill_id?: string | null;
  topic_focus?: string | null;
}) => (await apiClient.post("/learning/quizzes/generate", payload)).data;
export const fetchQuizQuestions = async (quizId: string) =>
  (await apiClient.get(`/learning/quizzes/${quizId}`)).data;
export const submitQuiz = async (quizId: string, answers: Record<string, number>) =>
  (await apiClient.post(`/learning/quizzes/${quizId}/submit`, { answers })).data;
export const fetchLearningProgress = async () => (await apiClient.get("/learning/progress")).data;

// --- Engine 4: Industry Matching ---
export const fetchJobs = async (params?: { opportunity_type?: string; location?: string }) =>
  (await apiClient.get("/industry/jobs", { params })).data;
export const fetchJobDetail = async (jobId: string) =>
  (await apiClient.get(`/industry/jobs/${jobId}`)).data;
export const createJob = async (payload: Record<string, unknown>) =>
  (await apiClient.post("/industry/jobs", payload)).data;
export const matchJobs = async (payload: {
  w_req: number;
  w_pref: number;
  w_sem: number;
  opportunity_type?: string | null;
  location_filter?: string | null;
}) => (await apiClient.post("/industry/match", payload)).data;
export const toggleSaveJob = async (jobId: string) =>
  (await apiClient.post(`/industry/jobs/${jobId}/save`)).data;
export const fetchApplications = async () => (await apiClient.get("/industry/applications")).data;
export const upsertApplication = async (payload: {
  job_id: string;
  status: string;
  notes?: string;
}) => (await apiClient.post("/industry/applications", payload)).data;
export const patchApplication = async (
  appId: string,
  payload: { status?: string; notes?: string }
) => (await apiClient.patch(`/industry/applications/${appId}`, payload)).data;

// --- Admin ---
export const fetchAdminAnalytics = async () => (await apiClient.get("/admin/analytics")).data;
