import { Navigate, Route, Routes } from "react-router-dom";

import { Home } from "./Home";
import { ModuleIndex } from "./ModuleIndex";
import { ModulePlaceholder } from "@ai/core";
import { MODULES } from "@ai/core";
import { m15Routes } from "@ai/m15-company-guider";

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/modules" element={<ModuleIndex />} />

      {/* M15 — Company Guider (built) */}
      {m15Routes}

      {/* Every other module resolves to an honest placeholder rather than a
          dead link. Replace these as each module lands. */}
      {MODULES.filter((m) => !m.live).map((m) => (
        <Route
          key={m.id}
          path={m.path}
          element={<ModulePlaceholder id={m.id} name={m.name} />}
        />
      ))}

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
