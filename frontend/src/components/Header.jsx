import React from 'react';
import { Activity, Sparkles, CheckCircle2 } from 'lucide-react';

export default function Header() {
  return (
    <header className="app-header glass-panel">
      <div className="header-logo">
        <div className="logo-icon">
          <Activity size={20} />
        </div>
        <div>
          <h1 className="logo-text">AuraCRM</h1>
        </div>
      </div>
      <div className="header-actions">
        <div className="status-badge">
          <Sparkles size={14} className="animate-pulse" />
          <span>LangGraph AI Agent Online</span>
          <CheckCircle2 size={12} style={{ marginLeft: 4 }} />
        </div>
      </div>
    </header>
  );
}
