export default function StatCard({ label, value, subtitle, icon: Icon, accent = "var(--primary)" }) {
  return (
    <div className="card" style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 12 }}>
      <div>
        <div style={{ fontSize: "0.84rem", color: "var(--text-muted)", fontWeight: 600 }}>
          {label}
        </div>
        <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: 4, lineHeight: 1.2 }}>
          {value}
        </div>
        {subtitle && (
          <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: 4 }}>
            {subtitle}
          </div>
        )}
      </div>
      {Icon && (
        <div
          style={{
            width: 40,
            height: 40,
            borderRadius: 10,
            background: "var(--surface-subtle)",
            color: accent,
            display: "grid",
            placeItems: "center",
            flexShrink: 0,
          }}
        >
          <Icon size={20} />
        </div>
      )}
    </div>
  );
}
