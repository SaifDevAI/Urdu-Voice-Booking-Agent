"use client";

import Link from "next/link";
import { useAuth } from "../hooks/useAuth";

export default function Navbar() {
  const { token, user, logout } = useAuth();

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link href="/" className="brand">
          Urdu Voice Booking Agent
        </Link>

        <nav className="nav-links" aria-label="Primary Navigation">
          <Link href="/">Home</Link>
          <Link href="/docs">Docs</Link>
          <Link href="/leaderboard">Leaderboard</Link>
          {token ? (
            <>
              <Link href="/dashboard">Dashboard</Link>
              <Link href="/bookings">Bookings</Link>
              <Link href="/voice">Voice Agent</Link>
              <Link href="/metrics">Metrics</Link>
              <Link href="/settings">Settings</Link>
              <button type="button" onClick={logout} className="btn btn-secondary btn-sm">
                Logout {user?.name ? `(${user.name.split(" ")[0]})` : ""}
              </button>
            </>
          ) : (
            <>
              <Link href="/login">Login</Link>
              <Link href="/register" className="btn btn-sm">
                Register
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
