"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  fetchSettings,
  fetchYouTubeStatus,
  getJob,
  processVideo,
  saveSettings,
  uploadToYouTube,
  type ProcessResponse,
  type Settings,
  type YouTubeStatus,
} from "@/lib/api";
import { useAuth } from "./components/auth-guard";
import { ProjectForm } from "./components/project-form";
import { Progress } from "./components/progress";
import { Results } from "./components/results";

const POLL_INTERVAL_MS = 3000;

export default function Home() {
  const { isAuthenticated } = useAuth();
  const [settings, setSettings] = useState<Settings>({
    anthropic_api_key: "",
    google_drive_folder_id: "",
    google_client_id: "",
    google_client_secret: "",
  });
  const [youtubeStatus, setYoutubeStatus] = useState<YouTubeStatus>({
    credentials_uploaded: false,
    token_exists: false,
  });
  const [saveSettingsLoading, setSaveSettingsLoading] = useState(false);
  const [videoUrl, setVideoUrl] = useState("");
  const [isProcessing, setIsProcessing] = useState(false);
  const [processError, setProcessError] = useState<string | null>(null);
  const [result, setResult] = useState<ProcessResponse | null>(null);
  const [currentJobId, setCurrentJobId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editTags, setEditTags] = useState<string[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const loadSettings = useCallback(async () => {
    try {
      const data = await fetchSettings();
      setSettings(data);
    } catch {
      setProcessError("Не удалось загрузить настройки");
    }
  }, []);

  const loadYouTubeStatus = useCallback(async () => {
    try {
      const data = await fetchYouTubeStatus();
      setYoutubeStatus(data);
    } catch {
      setYoutubeStatus({ credentials_uploaded: false, token_exists: false });
    }
  }, []);

  useEffect(() => {
    if (!isAuthenticated) return;
    loadSettings();
    loadYouTubeStatus();
  }, [isAuthenticated, loadSettings, loadYouTubeStatus]);

  const handleSaveSettings = async () => {
    setSaveSettingsLoading(true);
    setProcessError(null);
    try {
      const updated = await saveSettings(settings);
      setSettings(updated);
    } catch (e) {
      setProcessError(e instanceof Error ? e.message : "Ошибка сохранения");
    } finally {
      setSaveSettingsLoading(false);
    }
  };

  const handleProcess = async () => {
    setProcessError(null);
    setResult(null);
    setCurrentJobId(null);
    setIsProcessing(true);
    try {
      const { job_id } = await processVideo(videoUrl);
      setCurrentJobId(job_id);
      const poll = async () => {
        try {
          const job = await getJob(job_id);
          if (job.status === "completed" && job.result) {
            if (pollRef.current) {
              clearInterval(pollRef.current);
              pollRef.current = null;
            }
            const r = job.result as ProcessResponse;
            setResult({ ...r, uploaded: false });
            setEditTitle(r.title);
            setEditDescription(r.description);
            setEditTags(r.tags);
            setIsProcessing(false);
          } else if (job.status === "failed") {
            if (pollRef.current) {
              clearInterval(pollRef.current);
              pollRef.current = null;
            }
            setProcessError(job.error || "Ошибка обработки");
            setIsProcessing(false);
          }
        } catch {
          // keep polling
        }
      };
      await poll();
      pollRef.current = setInterval(poll, POLL_INTERVAL_MS);
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Ошибка обработки";
      setProcessError(Array.isArray(msg) ? msg.join(", ") : msg);
      setIsProcessing(false);
    }
  };

  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  const handleUpload = async () => {
    if (!result) return;
    setIsUploading(true);
    setProcessError(null);
    try {
      await uploadToYouTube(result.video_id, {
        title: editTitle,
        description: editDescription,
        tags: editTags,
        job_id: currentJobId,
      });
      setResult((prev) => (prev ? { ...prev, uploaded: true } : null));
    } catch (e) {
      setProcessError(e instanceof Error ? e.message : "Ошибка загрузки");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background font-sans">
      <main className="mx-auto max-w-2xl px-4 py-8">
        <h1 className="mb-8 text-2xl font-semibold tracking-tight">
          YouTube Automation — Metadata & Subtitles
        </h1>

        {processError && (
          <div
            className="mb-4 rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive"
            role="alert"
          >
            {processError}
          </div>
        )}

        <ProjectForm
          settings={settings}
          onSettingsChange={setSettings}
          onSaveSettings={handleSaveSettings}
          youtubeStatus={youtubeStatus}
          onRefreshYouTubeStatus={loadYouTubeStatus}
          videoUrl={videoUrl}
          onVideoUrlChange={setVideoUrl}
          onProcess={handleProcess}
          isProcessing={isProcessing}
          saveSettingsLoading={saveSettingsLoading}
        />

        {isProcessing && <Progress message="Получение транскрипта, обработка Claude, сохранение файлов…" />}

        {result && !isProcessing && (
          <div className="mt-6">
            <Results
              data={result}
              title={editTitle}
              description={editDescription}
              tags={editTags}
              onTitleChange={setEditTitle}
              onDescriptionChange={setEditDescription}
              onTagsChange={setEditTags}
              onUpload={handleUpload}
              isUploading={isUploading}
            />
          </div>
        )}
      </main>
    </div>
  );
}
