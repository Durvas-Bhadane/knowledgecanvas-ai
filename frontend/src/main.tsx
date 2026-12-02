import React, { useState, useEffect } from "react";
import ReactDOM from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Link,
  Outlet,
  useNavigate,
} from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  LayoutDashboard,
  WandSparkles,
  BookOpen,
  Images,
  History,
  Settings2,
  FlaskConical,
  Shield,
  Sun,
  Moon,
  LogOut,
  Menu,
} from "lucide-react";
import { AuthProvider, AuthPage, Protected, useAuth } from "./auth";
import { post } from "./api";
import { Dashboard, Settings, Evaluation, Landing } from "./pages";
import { KnowledgePage, KnowledgeDetail } from "./knowledge";
import { Studio, HistoryDetail } from "./studio";
import { Gallery } from "./gallery";
import { ErrorBox, useAction } from "./ui";
import "./styles.css";
import { AdminPanel } from "./admin";
const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 10000 } },
});
function Layout() {
  const { user, reload } = useAuth();
  const navigate = useNavigate();
  const action = useAction();
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState(localStorage.getItem("theme") || "dark");
  useEffect(() => {
    const update = () => setTheme(localStorage.getItem("theme") || "dark");
    window.addEventListener("themechange", update);
    return () => window.removeEventListener("themechange", update);
  }, []);
  document.documentElement.dataset.theme = theme;
  const items = [
    ["/app", "Overview", LayoutDashboard],
    ["/app/studio", "Creative studio", WandSparkles],
    ["/app/knowledge", "Knowledge library", BookOpen],
    ["/app/gallery", "Gallery", Images],
    ["/app/history", "History", History],
    ["/app/evaluation", "Evaluation", FlaskConical],
    ["/app/settings", "Settings", Settings2],
  ] as const;
  return (
    <div className="app-shell">
      <aside className={open ? "sidebar open" : "sidebar"}>
        <Link className="brand" to="/app">
          ◈ KnowledgeCanvas <span>AI</span>
        </Link>
        <div className="workspace-tag">
          <span className="avatar">{user?.name?.[0] || "K"}</span>
          <div>
            <strong>Personal workspace</strong>
            <small>{user?.name}</small>
          </div>
        </div>
        <nav aria-label="Main navigation">
          {items.map(([path, label, Icon]) => (
            <NavLink
              end={path === "/app"}
              onClick={() => setOpen(false)}
              key={path}
              to={path}
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
          {user?.role === "admin" && (
            <NavLink to="/app/admin">
              <Shield size={18} />
              Administration
            </NavLink>
          )}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-note">
            <span>CREATIVITY WITH CONTEXT</span>
            <p>
              Your knowledge.
              <br />A new perspective.
            </p>
          </div>
          <button
            className="subtle"
            onClick={() => {
              const next = theme === "dark" ? "light" : "dark";
              setTheme(next);
              localStorage.setItem("theme", next);
            }}
          >
            {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}{" "}
            {theme === "dark" ? "Light" : "Dark"} theme
          </button>
          <button
            className="subtle"
            disabled={action.busy}
            onClick={() =>
              action.run(async () => {
                await post("/auth/logout");
                queryClient.clear();
                await reload();
                navigate("/login");
              })
            }
          >
            <LogOut size={17} /> Sign out
          </button>
          <ErrorBox error={action.error} />
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <button
            className="mobile-menu"
            aria-label="Toggle navigation"
            onClick={() => setOpen((v) => !v)}
          >
            <Menu size={20} />
          </button>
          <span>
            Workspace <span className="muted">/ KnowledgeCanvas AI</span>
          </span>
          <span className="row">
            <span className="status-dot" /> Private workspace{" "}
            <span className="avatar small">{user?.name?.[0] || "K"}</span>
          </span>
        </header>
        <main className="workspace-content">
          <Outlet />
        </main>
        <footer className="app-footer">
          KnowledgeCanvas AI <span>Turn knowledge into visuals.</span>
        </footer>
      </div>
    </div>
  );
}
export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/login" element={<AuthPage />} />
            <Route path="/register" element={<AuthPage registering />} />
            <Route
              path="/app"
              element={
                <Protected>
                  <Layout />
                </Protected>
              }
            >
              <Route index element={<Dashboard />} />
              <Route path="studio" element={<Studio />} />
              <Route path="knowledge" element={<KnowledgePage />} />
              <Route path="knowledge/:id" element={<KnowledgeDetail />} />
              <Route path="gallery" element={<Gallery />} />
              <Route path="history" element={<Gallery history />} />
              <Route path="history/:id" element={<HistoryDetail />} />
              <Route path="settings" element={<Settings />} />
              <Route path="evaluation" element={<Evaluation />} />
              <Route path="admin" element={<AdminPanel />} />
            </Route>
            <Route
              path="*"
              element={
                <div className="empty">
                  <h1>Page not found</h1>
                  <Link to="/">Return home</Link>
                </div>
              }
            />
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
