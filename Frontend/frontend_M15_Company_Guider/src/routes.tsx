/**
 * M15 — Company Guider · routes.
 *
 * Spec: plan_in_depth/M15_Company_Guider.md §8 (UI specification)
 */

import { Route } from "react-router-dom";

import { CompanySearchPage } from "./components/CompanySearchPage";
import { CompanyPageView } from "./components/CompanyPageView";
import { SubmissionFormPage } from "./components/SubmissionFormPage";

export const m15Routes = (
  <Route key="m15">
    <Route path="/companies" element={<CompanySearchPage />} />
    <Route path="/companies/:companyId" element={<CompanyPageView />} />
    <Route path="/companies/:companyId/submit" element={<SubmissionFormPage />} />
  </Route>
);
