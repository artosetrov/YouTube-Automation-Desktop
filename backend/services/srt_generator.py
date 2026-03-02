from pathlib import Path


def _format_srt_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def segments_to_srt(segments: list[dict]) -> str:
    lines = []
    for i, seg in enumerate(segments, 1):
        start = seg["start"]
        end = start + seg.get("duration", 0)
        text = seg.get("text", "").strip().replace("\n", " ")
        lines.append(str(i))
        lines.append(f"{_format_srt_time(start)} --> {_format_srt_time(end)}")
        lines.append(text)
        lines.append("")
    return "\n".join(lines).strip()


def write_srt_files(
    output_dir: Path,
    transcript_ru: list[dict],
    transcript_en: list[dict],
) -> tuple[Path, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    path_ru = output_dir / "subtitles_ru.srt"
    path_en = output_dir / "subtitles_en.srt"

    path_ru.write_text(segments_to_srt(transcript_ru), encoding="utf-8")
    path_en.write_text(segments_to_srt(transcript_en), encoding="utf-8")

    return path_ru, path_en
