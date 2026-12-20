import { useEffect, useState } from "react";
import "./Header.css";

export default function Header() {
  const [status, setStatus] = useState("Connecting");

  useEffect(() => {
    const controller = new AbortController();
    fetch("/health", { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("Health check failed");
        return response.json();
      })
      .then((health) => setStatus(health.chat_configured ? "Online" : "Chat unavailable"))
      .catch(() => {
        if (!controller.signal.aborted) setStatus("Offline");
      });
    return () => controller.abort();
  }, []);

  return (
    <header className="header">
      <div className="header-left">
        <div className="logo-icon">
          <span className="logo-symbol">✦</span>
        </div>

        <div className="logo-text">
          <h1>Nyra AI</h1>
          <p>Your Intelligent Assistant</p>
        </div>
      </div>

      <div className="header-right">
        <div className={status === "Online" ? "status-badge" : "status-badge status-unavailable"} role="status">
          <span className="online-dot" aria-hidden="true"></span>
          <span className="status-text">{status}</span>
        </div>
      </div>
    </header>
  );
}
