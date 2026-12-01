import { LogOut, Menu } from "lucide-react";

export default function Navbar({ user, onToggleSidebar, onLogout }) {
  const initial = (user?.name || "U").charAt(0).toUpperCase();

  return (
    <header className="topbar">
      <div className="topbar-left">
        <button
          type="button"
          className="mobile-menu-btn"
          onClick={onToggleSidebar}
          aria-label="Toggle navigation menu"
        >
          <Menu size={18} />
        </button>
        <span style={{ fontWeight: 600, fontSize: "0.95rem", color: "var(--text-muted)" }}>
          Project Management Platform
        </span>
      </div>

      <div className="topbar-user">
        <div className="user-chip">
          <div className="user-avatar" aria-hidden="true">
            {initial}
          </div>
          <div>
            <div style={{ fontWeight: 600, lineHeight: 1.2 }}>{user?.name}</div>
            <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
              {user?.email}
            </div>
          </div>
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={onLogout}>
          <LogOut size={15} />
          <span>Logout</span>
        </button>
      </div>
    </header>
  );
}
