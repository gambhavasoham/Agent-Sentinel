
import {
  ShieldCheck,
  LayoutDashboard,
  Activity,
  AlertTriangle,
  Search,
  Settings
} from "lucide-react";

function Sidebar() {
  //console.log("SIDEBAR RENDERED"); //

  return (
    <aside className="sidebar">
      <h2 className="logo">
        <ShieldCheck size={27} />
        AgentSentinel
      </h2>

      <p className="menu-title">MONITORING</p>

      <nav>
        <a className="active" href="#overview">
          <LayoutDashboard size={19} />
          Overview
        </a>

        <a href="#activities">
          <Activity size={19} />
          Activities
        </a>

        <a href="#alerts">
          <AlertTriangle size={19} />
          Security Alerts
        </a>

        <a href="#analysis">
          <Search size={19} />
          Agent Analysis
        </a>

        <p className="menu-title">SYSTEM</p>

        <a href="#settings">
          <Settings size={19} />
          Settings
        </a>
      </nav>

      <div className="sidebar-status">
        <span className="status-dot"></span>
        Monitoring Active
      </div>
    </aside>
  );
}

export default Sidebar;
