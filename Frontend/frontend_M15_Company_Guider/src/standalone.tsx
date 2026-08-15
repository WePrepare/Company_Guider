/**
 * M15 running alone on :5215.
 *
 * Same routes and components as the shell mounts — this file only supplies the
 * providers the shell would otherwise own, so that debugging this module in
 * isolation exercises the real code rather than a special build.
 */

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { HandoffPage } from "./components/HandoffPage";
import { m15Routes } from "./routes";
// One stylesheet, on purpose: theme.css imports @ai/core/styles.css itself so
// Tailwind sees a single entry graph and generates utilities from both token
// sets. Importing them separately here silently drops half the utilities.
import "./ui/theme.css";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 60_000, retry: 1, refetchOnWindowFocus: false },
  },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          {m15Routes}
          {/* The practice handoffs (§6.10) belong to M06/M05/M16. These routes
              exist HERE and not in `m15Routes` on purpose: inside the platform
              shell those modules own these paths, and a module claiming a
              sibling's route is how a shell breaks. Standalone, they answer
              with a page that names the module instead of a blank screen. */}
          <Route path="/mock" element={<HandoffPage />} />
          <Route path="/practice" element={<HandoffPage />} />
          <Route path="/plan" element={<HandoffPage />} />
          <Route path="*" element={<Navigate to="/companies" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
