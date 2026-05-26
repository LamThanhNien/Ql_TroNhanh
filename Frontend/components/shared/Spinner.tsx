import { Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

const SIZE_CLASSES = {
  sm: "h-4 w-4",
  md: "h-6 w-6",
  lg: "h-8 w-8",
} as const;

export type SpinnerSize = keyof typeof SIZE_CLASSES;

export function Spinner({
  size = "md",
  className,
  label,
}: {
  size?: SpinnerSize;
  className?: string;
  label?: string;
}) {
  return (
    <span
      role="status"
      aria-live="polite"
      aria-label={label ?? "Đang tải"}
      className={cn("inline-flex items-center justify-center", className)}
    >
      <Loader2
        className={cn(SIZE_CLASSES[size], "animate-spin text-muted-foreground")}
        aria-hidden
      />
      <span className="sr-only">{label ?? "Đang tải"}</span>
    </span>
  );
}

export function PageLoader({ label }: { label?: string }) {
  return (
    <div className="flex min-h-[40vh] items-center justify-center">
      <Spinner size="lg" label={label} />
    </div>
  );
}

export function InlineLoader({ label }: { label?: string }) {
  return (
    <div className="flex items-center justify-center py-8">
      <Spinner size="md" label={label} />
    </div>
  );
}
