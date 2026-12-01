import { NavLink } from "react-router-dom";
import { CheckSquare, FolderKanban, LayoutDashboard, LogOut, X } from "lucide-react";

export default function Sidebar({ isOpen, onClose, onLogout }) {
  const linkClass = ({ isActive }) => `nav-link${isActive ? " active" : ""}`;

  return (
    <aside className={`sidebar${isOpen ? " open" : ""}`} aria-label="Main navigation">
      <div className="sidebar-brand" style={{ justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <div className="sidebar-brand-mark">A</div>
          <div>
            <div className="sidebar-brand-text">ARTH PM</div>
            <span className="sidebar-brand-sub">PBAC Workspace</span>
          </div>
        </div>
        <button
          type="button"
          className="mobile-menu-btn"
          style={{ color: "#fff", borderColor: "rgba(255,255,255,0.2)" }}
          onClick={onClose}
          aria-label="Close navigation"
        >
          <X size={16} />
        </button>
      </div>

      <nav className="sidebar-nav">
        <NavLink to="/dashboard" className={linkClass} onClick={onClose}>
          <LayoutDashboard size={18} />
          <span>Dashboard</span>
        </NavLink>
        <NavLink to="/projects" className={linkClass} onClick={onClose}>
          <FolderKanban size={18} />
          <span>Projects</span>
        </NavLink>
        <NavLink to="/tasks" className={linkClass} onClick={onClose}>
          <CheckSquare size={18} />
          <span>My Tasks</span>
        </NavLink>
      </nav>

      <div className="sidebar-footer">
        <button
          type="button"
          className="nav-link"
          style={{ width: "100%", border: "none", background: "transparent", textAlign: "left" }}
          onClick={onLogout}
        >
          <LogOut size={18} />
          <span>Logout</span>
        </button>
      </div>
    </aside>
  );
}
