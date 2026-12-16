import { createRoot } from "react-dom/client";
import { HashRouter } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import "@fontsource-variable/manrope/index.css";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@xyflow/react/dist/style.css";
import "./style.css";
import { cache } from "./api/client";
import App from "./App";
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <HashRouter>
      <App />
    </HashRouter>
  </QueryClientProvider>,
);
