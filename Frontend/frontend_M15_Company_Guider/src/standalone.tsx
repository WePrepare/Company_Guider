/**
 * M15 running alone on :5215.
 *
 * Same routes and components as the shell mounts — this file only supplies the
 * providers the shell would otherwise own, so that debugging this module in
 * isolation exercises the real code rather than a special build.
 *
 * ── The route table, and the line that was deleted from it ──────────────────
 *     <Route path="*" element={<Navigate to="/companies" replace />} />
 *
 * That single line was responsible for four of the failures in the UI review.
 * `/` never rendered anything — the app opened on a search box for one feature
 * out of nineteen. `/m01` … `/m19` silently became the company search, so
 * eighteen modules with written specifications, reserved ports and a registry
 * entry each appeared not to exist. A mistyped address rewrote itself, so the
 * student never learnt they had mistyped. And a 404 was indistinguishable from
 * a working page.
 *
 * A catch-all redirect looks tidy and is the opposite: it converts every
 * unknown state into a confident wrong answer.
 */

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { MODULES, ensureSession } from "@ai/core";

import { HandoffPage } from "./components/HandoffPage";
import { HomePage } from "./components/HomePage";
import { ModuleStubPage, NotFoundPage } from "./components/NotFoundPage";
import { m15Routes } from "./routes";
// One stylesheet, on purpose: theme.css imports @ai/core/styles.css itself so
// Tailwind sees a single entry graph and generates utilities from both token
// sets. Importing them separately here silently drops half the utilities.
import "./ui/theme.css";

// Alone there is no sign-in screen — that is Platform_Shell's. With nobody
// signed in, this browser is a student of its own, as M15 always made it: one
// person per browser is what keeps "helpful" one vote each. Staff open it with
// `?as=placement_officer` (`@ai/core`'s session, v0.12.0).
ensureSession({ role: "student", subject: crypto.randomUUID() });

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
          {/* This module's own front page; the shell has its own (see routes.tsx). */}
          <Route index element={<HomePage />} />
          {m15Routes}
          {/* The practice handoffs (§6.10) belong to M06/M05/M16. These routes
              exist HERE and not in `m15Routes` on purpose: inside the platform
              shell those modules own these paths, and a module claiming a
              sibling's route is how a shell breaks. Standalone, they answer
              with a page that names the module instead of a blank screen. */}
          <Route path="/mock" element={<HandoffPage />} />
          <Route path="/practice" element={<HandoffPage />} />
          <Route path="/plan" element={<HandoffPage />} />

          {/*
            Every module except this one, so a link from the home page always
            lands somewhere that explains itself.

            It used to generate routes for PLANNED_MODULES only, which was
            right while M15 was the sole live module and wrong the moment core
            0.7.1 corrected the registry: M01, M02 and M13 became `live`, their
            paths became the SHELL's (/resume, /jd, /score), and standalone M15
            has no route for any of them — so the home page linked three
            working modules straight into a 404 reading "there is nothing at
            this address", which is both false and the exact silent-misdirection
            this file deleted a catch-all redirect to avoid.

            `ModuleStubPage` tells the two cases apart: not built yet, versus
            built and running somewhere this app is not.

            Not `path="/:moduleId"` with a lookup inside: React Router ranks a
            static segment above a dynamic one, so it would have worked — and it
            would also have claimed every other single-segment address in the
            app. And not `path="/m:moduleNum"`, which React Router rejects
            outright: a dynamic segment has to be a WHOLE path segment.
          */}
          {MODULES.filter((module) => module.id !== "M15").map((module) => (
            <Route
              key={module.id}
              path={module.path}
              element={<ModuleStubPage id={module.id} />}
            />
          ))}

          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
