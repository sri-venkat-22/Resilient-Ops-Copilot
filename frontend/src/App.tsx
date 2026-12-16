import { useEffect, useState, lazy, Suspense } from "react";
import { NavLink, Routes, Route, useLocation, Link } from "react-router-dom";
import {
  Activity,
  BookOpen,
  Boxes,
  BrainCircuit,
  ChartNoAxesCombined,
  ChevronRight,
  FlaskConical,
  History,
  Inbox,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  PanelLeft,
  ScanSearch,
  Settings,
  ShieldCheck,
  Sun,
  Workflow,
  Wrench,
  FileCode2,
  GitCompare,
  ArrowRight,
  LockKeyhole,
  UserRound,
  Eye,
  EyeOff,
  Network,
  type LucideIcon,
} from "lucide-react";
import { api, reset, useUI, useModels, type User } from "./api/client";
import { Button, State } from "./components/shared";
import { Dashboard, Catalog, HistoryPage, Books } from "./features/catalog";
import { Configure, SettingsPage } from "./features/config";
const Live = lazy(() => import("./features/live"));
const Intelligence = lazy(() => import("./features/intelligence"));
const Bench = lazy(() => import("./features/bench"));
const sections: [string, [string, string, LucideIcon][]][] = [
  ["Overview", [["", "Dashboard", LayoutDashboard]]],
  [
    "Simulation",
    [
      ["scenarios", "Scenario catalog", Boxes],
      ["live", "Live simulation", Activity],
      ["history", "Run history", History],
    ],
  ],
  [
    "Operations",
    [
      ["queue", "Incident queue", Inbox],
      ["approvals", "Approvals", ShieldCheck],
      ["runbooks", "Runbooks", BookOpen],
    ],
  ],
  [
    "AI intelligence",
    [
      ["inspector", "AI inspector", ScanSearch],
      ["prompts", "Prompt explorer", FileCode2],
      ["memory", "Agent memory", BrainCircuit],
      ["comparison", "Model comparison", GitCompare],
    ],
  ],
  [
    "Observability",
    [
      ["traces", "Execution traces", Workflow],
      ["tools", "Tool calls", Wrench],
      ["faults", "Fault injection", FlaskConical],
      ["evaluations", "Evaluations", ChartNoAxesCombined],
    ],
  ],
];
function Brand() {
  return (
    <div className="brand">
      <svg width="34" height="36" viewBox="0 0 36 36" fill="none" aria-hidden>
        <path
          fill="#365bec"
          d="m18 0 16 9v17l-6 3.5V12.7L18 7 8 12.7V24l10 5.6 5-3V34l-5 2L2 27V9Z"
        />
        <path fill="#608fff" d="m18 11 6.3 3.6v7.2L18 25.5l-6.3-3.7v-7.2z" />
      </svg>
      <span>
        Resilient Ops <em>Copilot</em>
      </span>
    </div>
  );
}
async function identify(optional = false) {
  const previous = useUI.getState().user;
  const user = await api<User | null>(
    "/sessions/current" + (optional ? "?optional=true" : ""),
  );
  if (useUI.getState().user !== previous || previous?.csrf === user?.csrf)
    return;
  if (previous) reset();
  useUI.setState({ user });
}
function Login() {
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [visible, show] = useState(false);
  return (
    <div className="login">
      <div className="sign">
        <Brand />
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            setBusy(true);
            setError("");
            try {
              await api(
                "/sessions",
                Object.fromEntries(new FormData(e.currentTarget)),
              );
              await identify();
            } catch (err) {
              setError((err as Error).message);
              setBusy(false);
            }
          }}
        >
          <h1>Sign in</h1>
          <p>Access your incident simulation workspace.</p>
          <label>
            Username
            <div className="field">
              <UserRound />
              <input
                name="username"
                required
                autoComplete="username"
                placeholder="Enter username"
              />
            </div>
          </label>
          <label>
            Password
            <div className="field">
              <LockKeyhole />
              <input
                name="password"
                type={visible ? "text" : "password"}
                required
                autoComplete="current-password"
                placeholder="Enter password"
              />
              <button
                className="icon"
                aria-label={visible ? "Hide password" : "Show password"}
                type="button"
                onClick={() => show(!visible)}
              >
                {visible ? <EyeOff /> : <Eye />}
              </button>
            </div>
          </label>
          {error && <p role="alert">{error}</p>}
          <Button disabled={busy}>
            {busy ? "Signing in…" : "Sign in"}
            <ArrowRight />
          </Button>
        </form>
        <small>
          <ShieldCheck />
          Local workspace • Synthetic settlement data
        </small>
      </div>
      <div className="blueprint">
        <div className="scene">
          <div className="inline-flex items-center gap-2">
            <Network /> Settlement operations
          </div>
          <h2>
            From incident alert
            <br />
            to verified recovery.
          </h2>
          <svg
            viewBox="0 0 520 310"
            width="100%"
            role="img"
            aria-label="Settlement file investigation, approval and verification"
          >
            <defs>
              <pattern
                id="dots"
                width="16"
                height="16"
                patternUnits="userSpaceOnUse"
              >
                <circle cx="1" cy="1" r=".9" fill="#8eafff" opacity=".38" />
              </pattern>
            </defs>
            <rect width="520" height="310" fill="url(#dots)" />
            {[-90, 0, 90].map((offset, i) => (
              <g key={i}>
                <path
                  stroke="#779aff"
                  strokeWidth="1.6"
                  strokeDasharray="5 5"
                  fill="none"
                  d={
                    "M 48 " +
                    (155 + offset) +
                    " H108 Q128 " +
                    (155 + offset) +
                    " 128 " +
                    (155 + offset * 0.75) +
                    " V" +
                    (155 + offset * 0.25) +
                    " Q128 155 156 155 H216"
                  }
                />
                <rect
                  x="14"
                  y={131 + offset}
                  width="48"
                  height="48"
                  rx="10"
                  fill="#183376"
                  stroke="#6a90ff"
                />
                <g transform={"translate(26 " + (143 + offset) + ")"}>
                  {i === 0 ? <FileCode2 /> : i === 1 ? <Boxes /> : <Activity />}
                </g>
              </g>
            ))}
            <path
              d="M275 155H452"
              stroke="#79b7ff"
              strokeWidth="2"
              strokeDasharray="5 5"
            />
            {[33, 18, 3, -12].map((offset, i) => (
              <path
                key={i}
                transform={"translate(0 " + offset + ")"}
                d="M239 92l72 42v11l-72 42-72-42v-11z"
                fill={["#193a95", "#2149bf", "#315bf0", "#537fff"][i]}
                stroke="#93bbff"
                strokeWidth="1.4"
              />
            ))}
            <path
              d="M211 119l27-16 28 16-28 16z"
              fill="none"
              stroke="white"
              strokeWidth="3"
            />
            <path
              d="M211 129l27 16 28-16"
              fill="none"
              stroke="white"
              strokeWidth="3"
            />
            <circle cx="365" cy="155" r="24" fill="#2148a3" stroke="#89b3ff" />
            <g transform="translate(353 143)">
              <UserRound />
            </g>
            <circle cx="466" cy="155" r="29" fill="#124b69" stroke="#66f3d2" />
            <g transform="translate(454 143)">
              <ShieldCheck color="#66f3d2" />
            </g>
            {["Investigate", "Approve", "Verify"].map((x, i) => (
              <text
                key={x}
                x={[239, 365, 466][i]}
                y="252"
                textAnchor="middle"
                fill="#d3e1ff"
                fontSize="14"
              >
                {x}
              </text>
            ))}
          </svg>
          <p>
            Simulate settlement failures, inspect the agent’s evidence and
            review recovery actions before they run.
          </p>
        </div>
      </div>
    </div>
  );
}
function Shell() {
  const { user, dark, mini, menu, launch } = useUI(),
    location = useLocation(),
    path = location.pathname.split("/")[1];
  const [section, links] = sections.find(([, items]) =>
    items.some(([id]) => id === path),
  ) || ["Workspace", []];
  const name = links.find(([id]) => id === path)?.[1] || "Settings";
  const models = useModels();
  const toggle = () =>
    window.innerWidth <= 900
      ? useUI.setState({ menu: !menu })
      : useUI.setState({ mini: !mini });
  const [error, setError] = useState("");
  useEffect(() => {
    useUI.setState({ menu: false });
    window.scrollTo(0, 0);
    document.title = name + " | Resilient Ops";
  }, [location.pathname, name]);
  return (
    <div className={"shell " + (mini ? "mini " : "") + (menu ? "menu" : "")}>
      {menu && (
        <button
          aria-label="Close navigation"
          className="overlay"
          onClick={toggle}
        />
      )}
      <aside>
        <Link to="/">
          <Brand />
        </Link>
        <nav>
          {sections.map(([group, items]) => (
            <div key={group}>
              <small>{group}</small>
              {items.map(([id, label, Icon]) => (
                <NavLink title={label} to={"/" + id} key={id}>
                  <Icon />
                  {label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="bottom">
          <NavLink to="/settings" title="Settings">
            <Settings /> Settings
          </NavLink>
          <div className="identity">
            <span>{user?.username.slice(0, 2).toUpperCase()}</span>
            <div>
              {user?.username}
              <p>{user?.role}</p>
            </div>
            <button
              className="icon"
              aria-label="Sign out"
              title="Sign out"
              onClick={async () => {
                try {
                  await api(
                    "/sessions/current",
                    undefined,
                    undefined,
                    "DELETE",
                  );
                  reset();
                } catch {
                  setError("Sign out failed. Check your connection.");
                }
              }}
            >
              <LogOut />
            </button>
          </div>
        </div>
      </aside>
      <div className="work">
        <header>
          <button
            className="icon"
            aria-label="Toggle navigation"
            onClick={toggle}
          >
            {menu ? <Menu /> : <PanelLeft />}
          </button>
          <div className="crumb">
            {section}
            <ChevronRight />
            {name}
          </div>
          <Link to="/settings" className="health">
            <i className={models.isSuccess ? "ok" : ""} />
            API <i className={models.data?.online ? "ok" : ""} />
            Ollama
          </Link>
          <button
            className="icon"
            aria-label="Switch theme"
            onClick={() => {
              localStorage.theme = dark ? "light" : "dark";
              useUI.setState({ dark: !dark });
            }}
          >
            {dark ? <Sun /> : <Moon />}
          </button>
        </header>
        <main>
          {error && <p role="alert">{error}</p>}
          <Suspense fallback={<State />}>
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/scenarios" element={<Catalog />} />
              <Route path="/runbooks" element={<Books />} />
              {["history", "queue", "approvals"].map((id) => (
                <Route
                  key={id}
                  path={id}
                  element={<HistoryPage key={id} mode={id} />}
                />
              ))}
              {["live", "tools", "traces"].map((id) => (
                <Route
                  key={id}
                  path={id + "/:rid?"}
                  element={<Live key={location.pathname} mode={id} />}
                />
              ))}
              {["inspector", "prompts", "memory"].map((id) => (
                <Route
                  key={id}
                  path={id + "/:rid?"}
                  element={<Intelligence key={location.pathname} mode={id} />}
                />
              ))}
              {["evaluations", "comparison"].map((id) => (
                <Route
                  key={id}
                  path={id + "/:job?"}
                  element={
                    <Bench
                      key={location.pathname}
                      compare={id === "comparison"}
                    />
                  }
                />
              ))}
              <Route path="faults" element={<SettingsPage faults />} />
              <Route path="settings" element={<SettingsPage />} />
              <Route
                path="*"
                element={<Link to="/">Return to dashboard</Link>}
              />
            </Routes>
            {launch && <Configure id={launch} />}
          </Suspense>
        </main>
      </div>
    </div>
  );
}
export default function App() {
  const { user, dark } = useUI();
  const [ready, setReady] = useState(false);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);
  useEffect(() => {
    const refresh = () => {
      identify(true)
        .catch(() => {})
        .finally(() => setReady(true));
    };
    refresh();
    window.addEventListener("focus", refresh);
    return () => window.removeEventListener("focus", refresh);
  }, []);
  return !ready ? <State /> : user ? <Shell key={user.csrf} /> : <Login />;
}
