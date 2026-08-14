/**
 * M15 — Company Guider · routes.
 *
 * Spec: plan_in_depth/M15_Company_Guider.md §8 (UI specification)
 *
 * Flat rather than nested. Every company screen fetches the same cached page
 * response, so nesting would buy layout sharing we already get from
 * `CompanyShell` while costing direct linkability — and "here is the Zoho
 * process" is the message a senior actually sends.
 */

import { Route } from "react-router-dom";

import { CompanyPageView } from "./components/CompanyPageView";
import { CompanySearchPage } from "./components/CompanySearchPage";
import { ExperiencesPage } from "./components/ExperiencesPage";
import { OfficialSourcesPage } from "./components/OfficialSourcesPage";
import { PrepPage } from "./components/PrepPage";
import { QuestionsPage } from "./components/QuestionsPage";
import { SubmissionFormPage } from "./components/SubmissionFormPage";

export const m15Routes = (
  <Route key="m15">
    <Route path="/companies" element={<CompanySearchPage />} />
    <Route path="/companies/:companyId" element={<CompanyPageView />} />
    <Route path="/companies/:companyId/questions" element={<QuestionsPage />} />
    <Route path="/companies/:companyId/prep" element={<PrepPage />} />
    <Route path="/companies/:companyId/experiences" element={<ExperiencesPage />} />
    <Route path="/companies/:companyId/submit" element={<SubmissionFormPage />} />
    <Route path="/companies/:companyId/sources" element={<OfficialSourcesPage />} />
  </Route>
);
