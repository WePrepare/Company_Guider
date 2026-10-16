/**
 * Upstream health, for the person running the platform.
 *
 * ── Why this is separate from what a student sees ───────────────────────────
 * The company page already carries `degraded` — the list of features switched
 * off because an upstream module is down, in words, beside the section they
 * affect. That is the whole of what a STUDENT needs, and `DependencyAlert`
 * renders it well.
 *
 * `GET /v1/deps` is the other half and a different audience: which module,
 * which base URL, checked when, what the failure actually said. Putting that on
 * a student's page would be the same mistake as the port number and the
 * `start_company.bat` that used to appear on the error screen — technical
 * detail addressed to somebody who is not reading.
 *
 * It had no caller at all, so during a demo the only way to tell "M04 is down"
 * from "this student has no mastery data" was to curl the endpoint.
 */

import { relativeDays } from "@ai/core";

import { useDeps, useModelCalls, useRefreshPage } from "../api";
import { isStaff } from "../lib/staff";
import { staffSections } from "../nav";
import { AppShell } from "../ui/AppShell";
import { Icon } from "../ui/Icon";
import {
  Btn,
  BtnLink,
  Callout,
  Empty,
  Panel,
  Pill,
  Section,
  SkeletonRows,
  Stat,
  StatRail,
} from "../ui/primitives";

export function OpsPage() {
  const staff = isStaff();
  const deps = useDeps(staff);
  // Optional: /ops?company=<id> gives the reassemble button something to act on.
  const params = new URLSearchParams(window.location.search);
  const companyId = params.get("company") ?? undefined;
  const refresh = useRefreshPage(companyId);
  const calls = useModelCalls(50, staff);

  if (!staff) {
    return (
      <AppShell>
        <header>
          <p className="rule-label">Operations</p>
          <h1 className="mt-2 text-title font-semibold text-ink">This screen is for staff.</h1>
          <p className="measure mt-3 text-read text-pretty text-ink-soft">
            Which upstream modules are answering, and when they were last checked. If a feature
            is switched off, the company page itself already says so in words — that is the
            version written for you.
          </p>
        </header>
        <div className="mt-6">
          <BtnLink to="/companies" icon="search">
            Find a company
          </BtnLink>
        </div>
      </AppShell>
    );
  }

  const rows = deps.data ?? [];
  const down = rows.filter((d) => !d.available);
  const requiredDown = down.filter((d) => d.required);

  return (
    <AppShell sections={staffSections()}>
      <header>
        <p className="rule-label">Operations</p>
        <h1 className="mt-2 text-display font-semibold text-balance text-ink">
          What company pages rely on
        </h1>
        <p className="measure mt-3 text-read text-pretty text-ink-soft">
          Refreshed every 30 seconds. A module being down never fails a page — it narrows what
          the page can say, and the page says which part and why.
        </p>
      </header>

      {deps.isLoading ? (
        <div className="mt-10">
          <SkeletonRows rows={3} />
        </div>
      ) : deps.isError ? (
        <div className="mt-10 max-w-2xl">
          <Callout tone="warn" title="The health check itself did not answer.">
            <p className="mt-0.5">
              That is the company service itself, not one it relies on — while it is down,
              nothing on this screen can be trusted.
            </p>
          </Callout>
        </div>
      ) : (
        <>
          <div className="mt-8">
            <StatRail>
              <Stat value={rows.length} label="modules checked" sub="declared dependencies" />
              <Stat
                value={rows.length - down.length}
                label="answering"
                sub={down.length === 0 ? "all of them" : "of the ones declared"}
              />
              <Stat
                value={down.length}
                label="not answering"
                sub={down.length ? "features narrowed" : "nothing degraded"}
              />
              <Stat
                value={requiredDown.length}
                label="required and down"
                sub={requiredDown.length ? "this one hurts" : "none"}
              />
            </StatRail>
          </div>

          <div className="mt-10 space-y-10">
            <Section title="Dependencies" icon="layers" meta={`${rows.length} declared`}>
              {rows.length === 0 ? (
                <Empty title="No dependencies declared" icon="layers">
                  <p>Company pages are built from their own records and rely on nothing else.</p>
                </Empty>
              ) : (
                <Panel className="divide-y divide-hairline">
                  {rows.map((d) => (
                    <div key={d.module_id} className="px-4 py-3">
                      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
                        <span className="font-medium text-ink">
                          {d.name}
                        </span>
                        <Pill
                          tone={d.available ? "confirmed" : d.required ? "contested" : "reported"}
                          icon={d.available ? "checkCircle" : "slash"}
                        >
                          {d.available ? "answering" : "no answer"}
                        </Pill>
                        {d.required && <Pill tone="neutral">required</Pill>}
                        <span className="provenance ml-auto">{d.base_url}</span>
                      </div>
                      {!d.available && (
                        <p className="mt-1.5 text-sm text-ink-soft">
                          <strong className="font-medium text-ink">Without it:</strong>{" "}
                          {d.on_missing || "the page narrows rather than fails."}
                        </p>
                      )}
                      {(d.reason || d.detail) && (
                        <p className="provenance mt-1">{d.detail || d.reason}</p>
                      )}
                    </div>
                  ))}
                </Panel>
              )}
            </Section>

            {/*
              §11 sets a per-operation budget in rupees, and the backend's own
              docblock says it twice: "a budget you cannot measure is a wish."
              It was unmeasurable from the product — the endpoint had no caller,
              so the only way to see what generation cost was to query the
              table.
            */}
            <Section
              title="What generation has cost"
              icon="sparkles"
              meta={calls.data ? `last ${calls.data.length} calls` : undefined}
            >
              {calls.isLoading ? (
                <SkeletonRows rows={2} />
              ) : !calls.data || calls.data.length === 0 ? (
                <Empty title="No model calls recorded" icon="sparkles">
                  <p>
                    The module generates exactly one thing a student reads — the talking-point
                    angle. Nothing has been generated yet, which costs nothing and is a
                    perfectly good state.
                  </p>
                </Empty>
              ) : (
                <>
                  <StatRail>
                    <Stat
                      value={`₹${calls.data.reduce((n, c) => n + c.cost_inr, 0).toFixed(2)}`}
                      label="spent"
                      sub={`over ${calls.data.length} calls`}
                    />
                    <Stat
                      value={calls.data.filter((c) => !c.ok).length}
                      label="failed"
                      sub={calls.data.some((c) => !c.ok) ? "see the reason" : "none"}
                    />
                    <Stat
                      value={calls.data.reduce((n, c) => n + c.cached_in, 0).toLocaleString()}
                      label="cached tokens in"
                      sub={
                        calls.data.reduce((n, c) => n + c.cached_in, 0) === 0
                          ? "cache doing nothing"
                          : "the cache is working"
                      }
                    />
                    <Stat
                      value={`${Math.round(
                        calls.data.reduce((n, c) => n + c.latency_ms, 0) / calls.data.length,
                      )} ms`}
                      label="mean latency"
                      sub="per call"
                    />
                  </StatRail>

                  {/* The one number worth an alarm. A prompt cache fails
                      silently by design of the API, so zero cached tokens
                      across a run of calls is the only symptom there is. */}
                  {calls.data.length > 3 &&
                    calls.data.reduce((n, c) => n + c.cached_in, 0) === 0 && (
                      <div className="mt-4">
                        <Callout tone="warn" icon="alert" title="Nothing is hitting the prompt cache.">
                          <p className="mt-0.5">
                            {calls.data.length} calls and zero cached input tokens. A cache that
                            has stopped working fails silently — the only symptom is the bill.
                          </p>
                        </Callout>
                      </div>
                    )}

                  <Panel className="mt-4 overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="border-b border-line">
                          {["when", "job", "model", "in / out", "cached", "cost", "took", ""].map(
                            (h) => (
                              <th key={h} className="rule-label px-3 py-2 font-semibold">
                                {h}
                              </th>
                            ),
                          )}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-hairline">
                        {calls.data.slice(0, 20).map((c) => (
                          <tr key={c.id}>
                            <td className="provenance px-3 py-2 whitespace-nowrap">
                              {relativeDays(c.created_at)}
                            </td>
                            <td className="px-3 py-2 text-xs text-ink">{c.job}</td>
                            <td className="provenance px-3 py-2">{c.model || "—"}</td>
                            <td className="provenance px-3 py-2 whitespace-nowrap" data-numeric>
                              {c.tokens_in} / {c.tokens_out}
                            </td>
                            <td className="provenance px-3 py-2" data-numeric>
                              {c.cached_in}
                            </td>
                            <td className="provenance px-3 py-2 whitespace-nowrap" data-numeric>
                              ₹{c.cost_inr.toFixed(3)}
                            </td>
                            <td className="provenance px-3 py-2" data-numeric>
                              {c.latency_ms} ms
                            </td>
                            <td className="px-3 py-2">
                              {c.ok ? (
                                <Pill tone="confirmed" icon="check">
                                  ok
                                </Pill>
                              ) : (
                                <Pill tone="contested" icon="alert">
                                  {c.reason || "failed"}
                                </Pill>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </Panel>
                  {calls.data.length > 20 && (
                    <p className="provenance mt-2">
                      showing the 20 most recent of {calls.data.length}
                    </p>
                  )}
                </>
              )}
            </Section>

            <Section title="Reassemble a company page" icon="refresh">
              <p className="measure text-sm text-ink-soft">
                The page is assembled and cached. After curating sources or resolving a report,
                this is how you see the result without waiting for the next scheduled run.
              </p>
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <Btn
                  icon="refresh"
                  disabled={!companyId || refresh.isPending}
                  onClick={() => refresh.mutate()}
                >
                  {refresh.isPending ? "Reassembling…" : "Reassemble now"}
                </Btn>
                <span className="provenance">
                  {companyId ? (
                    <>company {companyId.slice(0, 8)}</>
                  ) : (
                    <>open this screen as /ops?company=&lt;id&gt; to target one</>
                  )}
                </span>
              </div>
              <div aria-live="polite" className="mt-3">
                {refresh.isSuccess && (
                  <p className="flex items-center gap-1.5 text-sm text-confirmed">
                    <Icon name="checkCircle" size={15} />
                    Reassembled — the cached page for this company is now the fresh one.
                  </p>
                )}
                {refresh.isError && (
                  <p className="flex items-center gap-1.5 text-sm text-contested">
                    <Icon name="alert" size={15} />
                    That didn't run. Nothing changed.
                  </p>
                )}
              </div>
            </Section>
          </div>
        </>
      )}
    </AppShell>
  );
}
