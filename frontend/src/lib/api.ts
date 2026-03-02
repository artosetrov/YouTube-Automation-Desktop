import { supabase } from "@/lib/supabase/client";

const API_BASE = "/api";

async function getAuthHeaders(): Promise<Record<string, string>> {
  const {
    data: { session },
  } = await supabase.auth.getSession();
  const token = session?.access_token ?? null;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export type Settings = {
  anthropic_api_key: string;
  google_drive_folder_id: string;
  google_client_id: string;
  google_client_secret: string;
};

export type ProcessResponse = {
  video_id: string;
  title: string;
  description: string;
  tags: string[];
  srt_ru_path: string;
  srt_en_path: string;
  metadata_dir: string;
  uploaded: boolean;
  drive_links?: { video_folder?: string; srt_ru?: string; srt_en?: string } | null;
};

export const fetchSettings = async (): Promise<Settings> => {
  const headers = await getAuthHeaders();
  const res = await fetch(`${API_BASE}/settings`, { headers });
  if (!res.ok) throw new Error("Failed to load settings");
  return res.json();
};

export const saveSettings = async (settings: Settings): Promise<Settings> => {
  const headers = { "Content-Type": "application/json", ...(await getAuthHeaders()) };
  const res = await fetch(`${API_BASE}/settings`, {
    method: "PUT",
    headers,
    body: JSON.stringify(settings),
  });
  if (!res.ok) throw new Error("Failed to save settings");
  return res.json();
};

export type ProcessStartResponse = { job_id: string };

export const processVideo = async (videoUrl: string): Promise<ProcessStartResponse> => {
  const headers = { "Content-Type": "application/json", ...(await getAuthHeaders()) };
  const res = await fetch(`${API_BASE}/process`, {
    method: "POST",
    headers,
    body: JSON.stringify({ video_url: videoUrl }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    const d = err.detail;
    const msg = Array.isArray(d)
      ? d.map((x: { msg?: string }) => x.msg ?? String(x)).join(", ")
      : typeof d === "string"
        ? d
        : "Process failed";
    throw new Error(msg);
  }
  return res.json();
};

export type JobStatus = "pending" | "processing" | "completed" | "failed";

export type Job = {
  id: string;
  user_id: string;
  video_url: string;
  video_id: string | null;
  status: JobStatus;
  error: string | null;
  result: ProcessResponse | null;
  created_at: string;
  updated_at: string;
};

export const getJob = async (jobId: string): Promise<Job> => {
  const headers = await getAuthHeaders();
  const res = await fetch(`${API_BASE}/jobs/${jobId}`, { headers });
  if (!res.ok) throw new Error("Failed to get job");
  return res.json();
};

export type YouTubeStatus = {
  credentials_uploaded: boolean;
  token_exists: boolean;
};

export const fetchYouTubeStatus = async (): Promise<YouTubeStatus> => {
  const headers = await getAuthHeaders();
  const res = await fetch(`${API_BASE}/youtube-status`, { headers });
  if (!res.ok) throw new Error("Failed to load YouTube status");
  return res.json();
};

export const uploadCredentials = async (file: File): Promise<{ status: string }> => {
  const authHeaders = await getAuthHeaders();
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE}/upload-credentials`, {
    method: "POST",
    headers: authHeaders,
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    const detail = err.detail ?? "Upload failed";
    throw new Error(typeof detail === "string" ? detail : String(detail));
  }
  return res.json();
};

export const uploadToYouTube = async (
  videoId: string,
  payload: {
    title?: string;
    description?: string;
    tags?: string[];
    project_output_dir?: string;
    job_id?: string | null;
  }
): Promise<{ status: string; video_id: string }> => {
  const headers = { "Content-Type": "application/json", ...(await getAuthHeaders()) };
  const body: Record<string, unknown> = { video_id: videoId, ...payload };
  if (payload.job_id != null) body.job_id = payload.job_id;
  const res = await fetch(`${API_BASE}/process/upload`, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    const d = err.detail;
    const msg = Array.isArray(d)
      ? d.map((x: { msg?: string }) => x.msg ?? String(x)).join(", ")
      : typeof d === "string"
        ? d
        : "Upload failed";
    throw new Error(msg);
  }
  return res.json();
};
