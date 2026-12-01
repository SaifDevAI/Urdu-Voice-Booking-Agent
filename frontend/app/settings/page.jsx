"use client";

import { useCallback, useEffect, useState } from "react";
import Card from "../../components/Card";
import Loader from "../../components/Loader";
import { useAuth } from "../../hooks/useAuth";
import { apiFetch } from "../../lib/api";

export default function SettingsPage() {
  const { token, user, loading: authLoading, authFetch } = useAuth({
    redirectIfUnauth: true,
  });

  const [health, setHealth] = useState(null);
  const [users, setUsers] = useState([]);
  const [adminMessage, setAdminMessage] = useState("");
  const [adminError, setAdminError] = useState("");
  const [busy, setBusy] = useState(false);

  const loadSettings = useCallback(async () => {
    try {
      const h = await apiFetch("/health");
      setHealth(h);
    } catch {
      setHealth(null);
    }

    if (token && user?.role === "admin") {
      try {
        const res = await authFetch("/admin/users?limit=20&skip=0");
        setUsers(res.items || []);
      } catch (err) {
        setAdminError(err.message || "Failed to load admin user list.");
      }
    }
  }, [token, user, authFetch]);

  useEffect(() => {
    if (token) loadSettings();
  }, [token, loadSettings]);

  async function handleReloadClients() {
    setBusy(true);
    setAdminMessage("");
    setAdminError("");
    try {
      const res = await authFetch("/admin/reload-model", { method: "POST" });
      setAdminMessage(
        `Reloaded clients (model=${res.model_version}, gemini=${res.gemini_configured}, elevenlabs=${res.elevenlabs_configured}).`
      );
      await loadSettings();
    } catch (err) {
      setAdminError(err.message || "Failed to reload model clients.");
    } finally {
      setBusy(false);
    }
  }

  async function handleToggleRole(u) {
    const nextRole = u.role === "admin" ? "user" : "admin";
    setBusy(true);
    setAdminError("");
    try {
      await authFetch(`/admin/users/${u.id}/role`, {
        method: "PUT",
        body: JSON.stringify({ role: nextRole }),
      });
      await loadSettings();
    } catch (err) {
      setAdminError(err.message || "Role update failed.");
    } finally {
      setBusy(false);
    }
  }

  if (authLoading || !token) {
    return <Loader text="Checking authentication..." />;
  }

  return (
    <div className="stack">
      <h1>Account &amp; System Settings</h1>

      <div className="grid-2">
        <Card title="Profile" subtitle="Authenticated user session">
          <p>
            <strong>Name:</strong> {user?.name}
          </p>
          <p>
            <strong>Email:</strong> {user?.email}
          </p>
          <p>
            <strong>Role:</strong> <span className="badge">{user?.role}</span>
          </p>
        </Card>

        <Card title="API Integration Status" subtitle="Read from backend /health (keys stay in .env)">
          {health ? (
            <div className="stack">
              <p>
                <strong>Gemini LLM:</strong>{" "}
                <span className="badge">
                  {health.gemini_configured ? "Configured" : "Not configured (GEMINI_API_KEY)"}
                </span>
              </p>
              <p>
                <strong>ElevenLabs Voice:</strong>{" "}
                <span className="badge">
                  {health.elevenlabs_configured
                    ? "Configured"
                    : "Not configured (ELEVENLABS_API_KEY / ELEVENLABS_VOICE_ID)"}
                </span>
              </p>
              <p className="card-subtitle">Active Model: {health.model_version}</p>
            </div>
          ) : (
            <div className="alert alert-error">Backend health endpoint unreachable.</div>
          )}
        </Card>
      </div>

      {user?.role === "admin" && (
        <Card
          title="Admin Controls"
          subtitle="Role-restricted actions (POST /admin/reload-model & PUT /admin/users/{id}/role)"
          actions={
            <button
              type="button"
              className="btn btn-sm"
              disabled={busy}
              onClick={handleReloadClients}
            >
              Reload API Clients
            </button>
          }
        >
          {adminMessage && (
            <div className="alert alert-success" style={{ marginBottom: 12 }}>
              {adminMessage}
            </div>
          )}
          {adminError && (
            <div className="alert alert-error" style={{ marginBottom: 12 }}>
              {adminError}
            </div>
          )}

          {users.length === 0 ? (
            <div className="alert">No users found.</div>
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td>{u.name}</td>
                      <td>{u.email}</td>
                      <td>
                        <span className="badge">{u.role}</span>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={busy || u.id === user.id}
                          onClick={() => handleToggleRole(u)}
                        >
                          Make {u.role === "admin" ? "user" : "admin"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
