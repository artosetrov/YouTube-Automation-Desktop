"use client";

export const Progress = ({ message }: { message: string }) => {
  return (
    <div
      className="flex items-center gap-3 rounded-lg border bg-muted/50 px-4 py-3 text-sm"
      role="status"
      aria-live="polite"
    >
      <span className="inline-block h-2 w-2 animate-pulse rounded-full bg-primary" />
      {message}
    </div>
  );
};
