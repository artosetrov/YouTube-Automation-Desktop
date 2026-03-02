"use client";

import { useEffect, useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { type Settings, type YouTubeStatus } from "@/lib/api";
import { supabase } from "@/lib/supabase/client";

type ProjectFormProps = {
  settings: Settings;
  onSettingsChange: (s: Settings) => void;
  onSaveSettings: () => Promise<void>;
  youtubeStatus: YouTubeStatus;
  onRefreshYouTubeStatus: () => Promise<void>;
  videoUrl: string;
  onVideoUrlChange: (url: string) => void;
  onProcess: () => void;
  isProcessing: boolean;
  saveSettingsLoading: boolean;
};

export const ProjectForm = ({
  settings,
  onSettingsChange,
  onSaveSettings,
  youtubeStatus,
  onRefreshYouTubeStatus,
  videoUrl,
  onVideoUrlChange,
  onProcess,
  isProcessing,
  saveSettingsLoading,
}: ProjectFormProps) => {
  const [showApiKey, setShowApiKey] = useState(false);
  const [showClientSecret, setShowClientSecret] = useState(false);
  const [youtubeConnecting, setYoutubeConnecting] = useState(false);

  useEffect(() => {
    const handleMessage = (e: MessageEvent) => {
      if (e.origin !== window.location.origin || e.data?.type !== "youtube-oauth-done") return;
      onRefreshYouTubeStatus();
    };
    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, [onRefreshYouTubeStatus]);

  const handleToggleApiKey = () => setShowApiKey((prev) => !prev);
  const handleToggleClientSecret = () => setShowClientSecret((prev) => !prev);

  const handleConnectYouTube = async () => {
    setYoutubeConnecting(true);
    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      const token = session?.access_token;
      if (!token) return;
      const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "";
      const url = `${apiBase}/api/auth/youtube?access_token=${encodeURIComponent(token)}`;
      window.open(url, "youtube-oauth", "width=600,height=700");
    } finally {
      setYoutubeConnecting(false);
    }
  };

  const handleSaveSettings = async () => {
    await onSaveSettings();
  };

  return (
    <div className="grid gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Настройки</CardTitle>
          <CardDescription>
            API-ключи и папка Google Drive для результатов. Сохраняются в вашем аккаунте.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <div className="grid gap-2">
            <Label htmlFor="anthropic-api-key">Anthropic API Key</Label>
            <div className="flex gap-2">
              <Input
                id="anthropic-api-key"
                type={showApiKey ? "text" : "password"}
                placeholder="sk-ant-..."
                value={settings.anthropic_api_key}
                onChange={(e) =>
                  onSettingsChange({ ...settings, anthropic_api_key: e.target.value })
                }
                aria-label="Anthropic API Key"
                autoComplete="off"
              />
              <Button
                type="button"
                variant="outline"
                size="icon"
                onClick={handleToggleApiKey}
                aria-label={showApiKey ? "Скрыть ключ" : "Показать ключ"}
                tabIndex={0}
              >
                {showApiKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </Button>
            </div>
            <p className="text-xs text-muted-foreground">
              Используется для генерации субтитров и метаданных через Claude
            </p>
          </div>
          <div className="grid gap-2 border-t pt-4">
            <Label htmlFor="google-drive-folder">ID папки Google Drive (необязательно)</Label>
            <Input
              id="google-drive-folder"
              type="text"
              placeholder="Или оставьте пустым — файлы в корне"
              value={settings.google_drive_folder_id}
              onChange={(e) =>
                onSettingsChange({ ...settings, google_drive_folder_id: e.target.value })
              }
              aria-label="ID папки Google Drive"
            />
            <p className="text-xs text-muted-foreground">
              Папка, в которой создаётся «YouTube Automation» с результатами
            </p>
          </div>
          <div className="grid gap-2 border-t pt-4">
            <Label htmlFor="google-client-id">Google Client ID</Label>
            <Input
              id="google-client-id"
              type="text"
              placeholder="123456789-xxxxx.apps.googleusercontent.com"
              value={settings.google_client_id}
              onChange={(e) =>
                onSettingsChange({ ...settings, google_client_id: e.target.value })
              }
              aria-label="Google Client ID"
              autoComplete="off"
            />
            <p className="text-xs text-muted-foreground">
              Из Google Cloud Console → OAuth 2.0 Client IDs
            </p>
          </div>
          <div className="grid gap-2">
            <Label htmlFor="google-client-secret">Google Client Secret</Label>
            <div className="flex gap-2">
              <Input
                id="google-client-secret"
                type={showClientSecret ? "text" : "password"}
                placeholder="GOCSPX-..."
                value={settings.google_client_secret}
                onChange={(e) =>
                  onSettingsChange({ ...settings, google_client_secret: e.target.value })
                }
                aria-label="Google Client Secret"
                autoComplete="off"
              />
              <Button
                type="button"
                variant="outline"
                size="icon"
                onClick={handleToggleClientSecret}
                aria-label={showClientSecret ? "Скрыть секрет" : "Показать секрет"}
                tabIndex={0}
              >
                {showClientSecret ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </Button>
            </div>
            <p className="text-xs text-muted-foreground">
              Секрет клиента OAuth. Нужен для подключения YouTube и Google Drive
            </p>
          </div>
          <div className="grid gap-2 border-t pt-4">
            <Label>YouTube</Label>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleConnectYouTube}
                disabled={youtubeConnecting || !youtubeStatus.credentials_uploaded}
                aria-label="Подключить YouTube"
              >
                {youtubeConnecting ? "Открываю…" : "Подключить YouTube"}
              </Button>
              <span
                className={`inline-flex items-center rounded-md px-2 py-1 text-xs font-medium ${
                  youtubeStatus.credentials_uploaded && youtubeStatus.token_exists
                    ? "bg-green-500/15 text-green-700 dark:text-green-400"
                    : youtubeStatus.credentials_uploaded
                      ? "bg-amber-500/15 text-amber-700 dark:text-amber-400"
                      : "bg-muted text-muted-foreground"
                }`}
                role="status"
              >
                {youtubeStatus.credentials_uploaded && youtubeStatus.token_exists
                  ? "Подключено"
                  : youtubeStatus.credentials_uploaded
                    ? "Нажмите «Подключить YouTube»"
                    : "Заполните Google Client ID и Secret выше"}
              </span>
            </div>
            <p className="text-xs text-muted-foreground">
              OAuth в браузере: войдите в Google и разрешите доступ к YouTube и Drive
            </p>
          </div>
          <Button
            type="button"
            variant="secondary"
            onClick={handleSaveSettings}
            disabled={saveSettingsLoading}
          >
            {saveSettingsLoading ? "Сохранение…" : "Сохранить настройки"}
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Обработка видео</CardTitle>
          <CardDescription>
            Вставьте ссылку на YouTube-видео. Будет получен транскрипт, сгенерированы субтитры
            RU/EN и SEO-метаданные, файлы загрузятся в Google Drive.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <div className="grid gap-2">
            <Label htmlFor="video-url">YouTube URL</Label>
            <Input
              id="video-url"
              type="url"
              placeholder="https://www.youtube.com/watch?v=..."
              value={videoUrl}
              onChange={(e) => onVideoUrlChange(e.target.value)}
              aria-label="Ссылка на видео"
            />
          </div>
          <Button
            type="button"
            onClick={onProcess}
            disabled={isProcessing || !videoUrl.trim()}
          >
            {isProcessing ? "Обработка…" : "Обработать"}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
};
