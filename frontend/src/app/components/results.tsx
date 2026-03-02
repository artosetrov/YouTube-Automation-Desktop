"use client";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import type { ProcessResponse } from "@/lib/api";

type ResultsProps = {
  data: ProcessResponse;
  title: string;
  description: string;
  tags: string[];
  onTitleChange: (v: string) => void;
  onDescriptionChange: (v: string) => void;
  onTagsChange: (v: string[]) => void;
  onUpload: () => void;
  isUploading: boolean;
};

export const Results = ({
  data,
  title,
  description,
  tags,
  onTitleChange,
  onDescriptionChange,
  onTagsChange,
  onUpload,
  isUploading,
}: ResultsProps) => {
  const tagsStr = tags.join(", ");
  const handleTagsInput = (value: string) => {
    const list = value
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    onTagsChange(list);
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Результаты</CardTitle>
        <CardDescription>
          Video ID: {data.video_id}. Файлы: {data.srt_ru_path}, {data.srt_en_path}
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <div className="grid gap-2">
          <Label htmlFor="result-title">Заголовок</Label>
          <Input
            id="result-title"
            value={title}
            onChange={(e) => onTitleChange(e.target.value)}
            className="font-medium"
            aria-label="Заголовок"
          />
        </div>
        <div className="grid gap-2">
          <Label htmlFor="result-description">Описание</Label>
          <Textarea
            id="result-description"
            value={description}
            onChange={(e) => onDescriptionChange(e.target.value)}
            rows={6}
            className="resize-y"
            aria-label="Описание"
          />
        </div>
        <div className="grid gap-2">
          <Label htmlFor="result-tags">Теги (через запятую)</Label>
          <Input
            id="result-tags"
            value={tagsStr}
            onChange={(e) => handleTagsInput(e.target.value)}
            placeholder="tag1, tag2, tag3"
            aria-label="Теги"
          />
        </div>
        <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
          <span>SRT RU: {data.srt_ru_path}</span>
          <span>SRT EN: {data.srt_en_path}</span>
          <span>Metadata: {data.metadata_dir}</span>
        </div>
        {data.drive_links?.video_folder && (
          <div className="rounded-lg border border-border bg-muted/30 p-3 text-sm">
            <p className="mb-1 font-medium">Google Drive</p>
            <a
              href={data.drive_links.video_folder}
              target="_blank"
              rel="noopener noreferrer"
              className="text-primary underline hover:no-underline"
            >
              Открыть папку с файлами
            </a>
          </div>
        )}
        <Button
          type="button"
          onClick={onUpload}
          disabled={isUploading || data.uploaded}
        >
          {data.uploaded
            ? "Загружено"
            : isUploading
              ? "Загрузка на YouTube…"
              : "Загрузить на YouTube"}
        </Button>
      </CardContent>
    </Card>
  );
};
