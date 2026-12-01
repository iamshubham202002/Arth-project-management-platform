export default function EmptyState({ title, description, action }) {
  return (
    <div className="empty-state card">
      <h3 style={{ color: "var(--text)", marginBottom: 6, fontSize: "1.05rem" }}>
        {title}
      </h3>
      {description && (
        <p style={{ marginBottom: action ? 16 : 0, fontSize: "0.92rem" }}>
          {description}
        </p>
      )}
      {action}
    </div>
  );
}
