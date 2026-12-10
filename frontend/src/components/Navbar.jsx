
import { Bell, Search, ShieldCheck } from "lucide-react";

function Navbar() {
  return (
    <div className="navbar">
      <div className="nav-left">
        <ShieldCheck size={22} color="#38bdf8" />
        <span>AgentSentinel Monitoring</span>
      </div>

      <div className="nav-right">
        <div className="search-box">
          <Search size={17} />
          <span>Security Dashboard</span>
        </div>

        <Bell size={20} color="#94a3b8" />

        <span className="admin-label">Admin</span>
      </div>
    </div>
  );
}

export default Navbar;
