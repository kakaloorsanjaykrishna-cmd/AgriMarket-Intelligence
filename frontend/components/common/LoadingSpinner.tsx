
import { LoaderCircle } from "lucide-react";

interface LoadingSpinnerProps {
  message?: string;
  size?: number;
  fullPage?: boolean;
}

export default function LoadingSpinner({
  message = "Loading...",
  size = 28,
  fullPage = false,
}: LoadingSpinnerProps) {
  return (
    <div
      className={`common-loading ${
        fullPage ? "common-loading-fullpage" : ""
      }`}
      role="status"
      aria-live="polite"
    >
      <LoaderCircle
        size={size}
        className="common-spinner-icon"
      />

      <span>{message}</span>
    </div>
  );
}
