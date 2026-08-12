import { Link } from "react-router-dom";
import { Layout } from "@ai/core";
import { LIVE_MODULES } from "@ai/core";

export function Home() {
  return (
    <Layout>
      <section className="rounded-lg border border-line bg-surface-raised p-6">
        <p className="text-xs font-semibold tracking-wide text-brand uppercase">
          Placement preparation
        </p>
        <h1 className="mt-1 text-2xl font-semibold text-ink">
          Know what the drive actually looks like.
        </h1>
        <p className="mt-2 max-w-2xl text-ink-soft">
          Not a WhatsApp forward, not a five-year-old blog. Company briefs built
          from your own seniors' post-drive reports and the company's official
          material — where <strong>every fact shows its source and its date</strong>,
          and anything we are unsure about says so.
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          <Link
            to="/companies"
            className="rounded bg-brand px-4 py-2 text-sm font-medium text-white"
          >
            Find a company
          </Link>
          <Link
            to="/modules"
            className="rounded border border-line px-4 py-2 text-sm font-medium text-ink hover:border-brand"
          >
            See all modules
          </Link>
        </div>
      </section>

      <section className="mt-6">
        <h2 className="mb-2 text-sm font-semibold tracking-wide text-ink-soft uppercase">
          Available now
        </h2>
        <div className="grid gap-3 sm:grid-cols-2">
          {LIVE_MODULES.map((m) => (
            <Link
              key={m.id}
              to={m.path}
              className="rounded-lg border border-line bg-surface-raised p-4 hover:border-brand"
            >
              <p className="text-xs text-ink-faint">{m.id}</p>
              <p className="font-medium text-ink">{m.name}</p>
              <p className="mt-1 text-sm text-ink-soft">{m.blurb}</p>
            </Link>
          ))}
        </div>
      </section>

      <section className="mt-6 rounded-lg border border-line p-4">
        <h2 className="font-semibold text-ink">Three promises</h2>
        <ul className="mt-2 space-y-2 text-sm text-ink-soft">
          <li>
            <strong className="text-ink">You are never confused about what is happening.</strong>{" "}
            Every wait has a name and an honest estimate.
          </li>
          <li>
            <strong className="text-ink">A missing input is never a low score.</strong>{" "}
            No camera, no mic, no GitHub — that narrows what we measure, never
            what you are worth. We say “not measured”, never zero.
          </li>
          <li>
            <strong className="text-ink">Every number traces to something you did.</strong>{" "}
            If we cannot show you the evidence, we do not show you the number.
          </li>
        </ul>
      </section>
    </Layout>
  );
}
