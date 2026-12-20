
import { AlertCircle, RefreshCw } from "lucide-react";

interface ErrorMessageProps {
  message: string;
  onRetry?: () => void;
  title?: string;
}

export default function ErrorMessage({
  message,
  onRetry,
  title = "Something went wrong",
}: ErrorMessageProps) {
  return (
    <div className="common-error-message" role="alert">
      <div className="common-error-icon">
        <AlertCircle size={23} />
      </div>

      <div className="common-error-content">
        <h3>{title}</h3>
        <p>{message}</p>

        {onRetry && (
          <button
            type="button"
            className="common-error-retry"
            onClick={onRetry}
          >
            <RefreshCw size={14} />
            Try again
          </button>
        )}
      </div>
    </div>
  );
}
