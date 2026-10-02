/**
 * M15 — Company Guider · routes.
 *
 * Spec: plan_in_depth/M15_Company_Guider.md §8 (UI specification)
 *
 * Flat rather than nested. Every company screen fetches the same cached page
 * response, so nesting would buy layout sharing we already get from
 * `CompanyShell` while costing direct linkability — and "here is the Zoho
 * process" is the message a senior actually sends.
 *
 * `/` is HERE and not in `standalone.tsx`, because a module that owns the
 * platform's only working feature should also own the page that says so, and
 * because the platform shell will want to mount the same home page rather than
 * write its own copy of the registry grid.
 */

import { Route } from "react-router-dom";

import { CompanyPageView } from "./components/CompanyPageView";
import { CompanySearchPage } from "./components/CompanySearchPage";
import { ExperiencesPage } from "./components/ExperiencesPage";
import { HomePage } from "./components/HomePage";
import { MySubmissionsPage } from "./components/MySubmissionsPage";
import { OpsPage } from "./components/OpsPage";
import { OfficialSourcesPage } from "./components/OfficialSourcesPage";
import { PrepPage } from "./components/PrepPage";
import { QuestionsPage } from "./components/QuestionsPage";
import { ReviewPage } from "./components/ReviewPage";
import { SubmissionFormPage } from "./components/SubmissionFormPage";
import { publishIdentity } from "./components/candidate";

// Every request says who is asking (M15's backend checks since 2026-10-02).
// Here, because both the shell and the standalone entry load this file.
publishIdentity();

export const m15Routes = (
  <Route key="m15">
    <Route index element={<HomePage />} />
    <Route path="/companies" element={<CompanySearchPage />} />
    <Route path="/companies/:companyId" element={<CompanyPageView />} />
    <Route path="/companies/:companyId/questions" element={<QuestionsPage />} />
    <Route path="/companies/:companyId/prep" element={<PrepPage />} />
    <Route path="/companies/:companyId/experiences" element={<ExperiencesPage />} />
    <Route path="/companies/:companyId/submit" element={<SubmissionFormPage />} />
    <Route path="/companies/:companyId/sources" element={<OfficialSourcesPage />} />

    {/* What this browser contributed, and how to take it back (§7, EC-15.13). */}
    <Route path="/me" element={<MySubmissionsPage />} />

    {/*
      The two staff screens. Routed for everyone and gated INSIDE the component
      rather than hidden from the router, so the address a reviewer bookmarks
      keeps working and a student who lands on one gets a sentence explaining
      what it is instead of a 404 that implies they mistyped.
    */}
    <Route path="/review" element={<ReviewPage />} />
    <Route path="/ops" element={<OpsPage />} />
  </Route>
);
