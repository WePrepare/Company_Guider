import { Link } from "react-router-dom";
import { Layout } from "@ai/core";
import { MODULES } from "@ai/core";

export function ModuleIndex() {
  return (
    <Layout>
      <h1 className="text-xl font-semibold text-ink">All modules</h1>
      <p className="mt-1 text-sm text-ink-soft">
        Nineteen modules, built in phase order. Ports for each are reserved in{" "}
        <code>PORTS.txt</code>; specs are in <code>plan_in_depth/</code>.
      </p>

      <div className="mt-4 overflow-x-auto">
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-line text-left text-xs tracking-wide text-ink-soft uppercase">
              <th className="py-2 pr-3">Module</th>
              <th className="py-2 pr-3">What it does</th>
              <th className="py-2 pr-3">Phase</th>
              <th className="py-2 pr-3">Owner</th>
              <th className="py-2">Status</th>
            </tr>
          </thead>
          <tbody>
            {MODULES.map((m) => (
              <tr key={m.id} className="border-b border-line/60">
                <td className="py-2 pr-3 whitespace-nowrap">
                  <Link to={m.path} className="text-brand hover:underline">
                    {m.id} {m.name}
                  </Link>
                </td>
                <td className="py-2 pr-3 text-ink-soft">{m.blurb}</td>
                <td className="tabular py-2 pr-3 text-ink-soft">{m.phase}</td>
                <td className="py-2 pr-3 text-ink-soft">{m.owner}</td>
                <td className="py-2">
                  {m.live ? (
                    <span className="rounded-full border border-confirmed/30 bg-confirmed-soft px-2 py-0.5 text-xs text-confirmed">
                      built
                    </span>
                  ) : (
                    <span className="rounded-full border border-line px-2 py-0.5 text-xs text-ink-faint">
                      planned
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Layout>
  );
}
