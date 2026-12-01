import { X } from "lucide-react";

export default function ErrorAlert({ message, variant = "error", onDismiss }) {
  if (!message) return null;
  const cls = variant === "success" ? "alert alert-success" : "alert alert-error";

  return (
    <div className={cls} role="alert">
      <span>{message}</span>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="btn-ghost"
          aria-label="Dismiss alert"
          style={{ padding: 2 }}
        >
          <X size={16} />
        </button>
      )}
    </div>
  );
}
