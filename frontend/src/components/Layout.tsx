import { NavLink, Outlet, useNavigate } from "react-router";

import { useAuth } from "../lib/auth-context";
import { Logo } from "./Logo";

const NAV = [
  { to: "/", label: "Home", end: true },
  { to: "/practice", label: "Practice" },
  { to: "/debate", label: "Debate" },
  { to: "/history", label: "History" },
];

export function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 btn-primary">
        Skip to content
      </a>
      <header className="sticky top-0 z-20 border-b border-line bg-surface/90 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-6xl items-center gap-6 px-4">
          <NavLink to="/" className="flex items-center gap-2 font-semibold text-ink" aria-label="SpeechForge home">
            <Logo />
            <span className="hidden sm:inline">SpeechForge</span>
          </NavLink>
          <nav aria-label="Main" className="flex items-center gap-1 overflow-x-auto">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                    isActive ? "bg-accent-soft text-accent-strong" : "text-muted hover:bg-sunken hover:text-ink"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <span className="hidden text-sm text-muted md:inline">{user?.display_name}</span>
            <button
              type="button"
              className="btn-ghost px-2 py-1"
              onClick={() => {
                logout();
                navigate("/login");
              }}
            >
              Sign out
            </button>
          </div>
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}
