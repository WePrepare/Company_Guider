/**
 * The submission form — the moat (M15 §2.4).
 *
 * It must take three minutes. Structured fields so it is machine-usable on
 * submission, anonymous by default, and the free-text boxes are the part
 * juniors actually read, so they are prominent rather than buried.
 *
 * ── Why this screen was rebuilt, not tweaked ────────────────────────────────
 * It read as a page from a different application, and it was the one screen
 * that imported none of `Section`, `Panel`, `Btn`, `Empty` or `Stat`:
 *
 *   · `text-xl` heading where every other page has `text-title`
 *   · `rounded` (4px) where the app has 6px and 10px
 *   · four hand-rolled `<button className>`s instead of `Btn`
 *   · `bg-surface-raised` on every field — a token used four times in
 *     `@ai/core` and DEFINED NOWHERE, so Tailwind never generated the utility
 *     and the entire form had no field backgrounds, distinguishable from the
 *     page only by a 1.26:1 border
 *   · 22px topic chips and 28px Likert buttons, in a form whose §8 paragraph
 *     says "thumb-optimised with large chips" and against a 44px WCAG minimum
 *   · `<AppShell>` with no `sections` and no `context` — so arriving here from
 *     a company page threw away the company name, the report count and all six
 *     section links, at the exact moment the student is being asked for a favour
 *   · two of the four declared rating aspects were never rendered, so
 *     `mentorship` and `work_life` posted as permanent `null` while the
 *     experiences screen aggregated a "How it felt" panel over them
 *   · no validation, no unsaved-work guard, and on success it navigated away
 *     with no confirmation that anything had been recorded
 *   · and the heading asked for "Two minutes?" while the rail, the CTA and
 *     `ReportClaim` all said three
 *
 * Everything above is fixed here. The one that is not cosmetic is the last but
 * one: a student who fills in a three-minute form and gets silently bounced to
 * a page that looks unchanged has no way to know it worked, and the rational
 * response is to submit again.
 */

import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import { useCompanyPage, useSubmitExperience } from "../api";
import {
  ROUND_LABEL,
  type Outcome,
  type RoundKind,
  type SubmittedRoundIn,
  OUTCOME_LABEL,
} from "../types";
import { AppShell } from "../ui/AppShell";
import {
  CheckboxRow,
  Chip,
  Field,
  LikertRow,
  SelectInput,
  TextArea,
  TextInput,
} from "../ui/fields";
import { Icon } from "../ui/Icon";
import { Btn, BtnLink, Callout, Panel, Section } from "../ui/primitives";
import { companyRailContext, companySections } from "./CompanyShell";
import { localCandidateId } from "./candidate";

const ROUND_KINDS: RoundKind[] = [
  "online_test",
  "written_test",
  "coding",
  "technical",
  "hr",
  "gd",
  "managerial",
  "aptitude",
];

const OUTCOMES: Outcome[] = [
  "selected",
  "rejected_r1",
  "rejected_r2",
  "rejected_r3",
  "rejected_hr",
  "withdrew",
  "result_pending",
];

const COMMON_TOPICS = [
  "arrays", "strings", "recursion", "patterns", "trees", "graphs", "dp",
  "dbms", "sql", "os", "cn", "oop", "aptitude", "projects", "hr",
];

/**
 * All four, in the order the experiences screen aggregates them.
 *
 * The state declared four and the form rendered two, so `mentorship` and
 * `work_life` were posted as `null` on every submission ever made — and
 * `ExperiencesPage` then showed a "How it felt" panel averaging aspects the
 * form could not collect. Two aspects that can never have data is not a
 * smaller form, it is a broken aggregate.
 */
const RATING_ASPECTS = [
  ["interviewer_behaviour", "Interviewer behaviour", "rude", "respectful"],
  ["mentorship", "Sense of mentorship", "none", "strong"],
  ["work_life", "What they said about hours", "worrying", "reasonable"],
  ["overall", "Overall experience", "bad", "great"],
] as const;

type RatingKey = (typeof RATING_ASPECTS)[number][0];

function emptyRound(index: number): SubmittedRoundIn {
  return {
    index,
    kind: "technical",
    duration_min: null,
    topics: [],
    remembered_questions: [],
    difficulty: "medium",
    notes: null,
  };
}

/** Today, in the browser's own timezone. `toISOString()` is UTC and shows
 *  yesterday's date to anybody east of Greenwich after midnight UTC — which is
 *  all of India, every evening. */
function todayLocal(): string {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60_000;
  return new Date(now.getTime() - offset).toISOString().slice(0, 10);
}

export function SubmissionFormPage() {
  const { companyId } = useParams<{ companyId: string }>();
  const submit = useSubmitExperience(companyId ?? "");
  // Cached by react-query — the company page has almost always been fetched
  // already, because that is where every route into this form starts.
  const company = useCompanyPage(companyId);

  const [rounds, setRounds] = useState<SubmittedRoundIn[]>([emptyRound(1)]);
  const [driveDate, setDriveDate] = useState(todayLocal);
  const [campus, setCampus] = useState("");
  const [outcome, setOutcome] = useState<Outcome>("result_pending");
  const [narrative, setNarrative] = useState("");
  const [tip, setTip] = useState("");
  const [anonymous, setAnonymous] = useState(true);
  const [ratings, setRatings] = useState<Record<RatingKey, number | null>>({
    interviewer_behaviour: null,
    mentorship: null,
    work_life: null,
    overall: null,
  });
  const [dateError, setDateError] = useState<string | null>(null);
  // Only after a failed submit, so the form does not shout at somebody who has
  // not finished typing yet.
  const [showErrors, setShowErrors] = useState(false);

  const dirty =
    narrative.trim() !== "" ||
    tip.trim() !== "" ||
    campus.trim() !== "" ||
    rounds.length > 1 ||
    rounds.some((round) => round.topics.length > 0 || round.remembered_questions.length > 0) ||
    Object.values(ratings).some((value) => value !== null);

  /*
    The unsaved-work guard.

    Three minutes of typing, and a stray back-swipe on a phone or a closed tab
    threw all of it away silently. `beforeunload` is the only hook the platform
    gives for a real navigation, and it is deliberately NOT armed until there is
    something to lose — an unconditional guard trains people to dismiss it.
  */
  useEffect(() => {
    if (!dirty || submit.isSuccess) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty, submit.isSuccess]);

  function updateRound(i: number, patch: Partial<SubmittedRoundIn>) {
    setRounds((rs) => rs.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  }

  /**
   * Remove a round AND renumber the rest.
   *
   * `index` is posted to the backend as the round's position in the drive. The
   * old handler only filtered, so removing round 2 of 3 posted rounds numbered
   * 1 and 3 — a gap in a sequence that the assembly step reads as the process,
   * and a "Round 3" heading on the second card.
   */
  function removeRound(i: number) {
    setRounds((rs) =>
      rs.filter((_, j) => j !== i).map((round, position) => ({ ...round, index: position + 1 })),
    );
  }

  function toggleTopic(i: number, topic: string) {
    const current = rounds[i].topics;
    updateRound(i, {
      topics: current.includes(topic)
        ? current.filter((t) => t !== topic)
        : [...current, topic],
    });
  }

  function validate(): boolean {
    if (!driveDate) {
      setDateError("We need the date to know whether this drive is still current.");
      return false;
    }
    if (driveDate > todayLocal()) {
      setDateError("That date is in the future — this form is for drives you have already sat.");
      return false;
    }
    setDateError(null);
    return true;
  }

  function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setShowErrors(true);
    if (!companyId || !validate()) return;
    submit.mutate({
      candidate_id: localCandidateId(),
      company_id: companyId,
      drive_variant_id: null,
      drive_id: null,
      drive_date: driveDate,
      campus,
      anonymous,
      rounds: rounds.map((round) => ({
        ...round,
        // Trimmed and de-blanked HERE rather than in the change handler: doing
        // it on keystroke means `split -> filter(Boolean) -> join` eats the
        // newline the moment it is typed, so Enter appears to do nothing.
        remembered_questions: round.remembered_questions
          .map((line) => line.trim())
          .filter(Boolean),
      })),
      outcome,
      package_offered_lpa: null,
      narrative: narrative.trim() || null,
      tip: tip.trim() || null,
      ratings,
    });
  }

  /*
    Chrome, without a wrapper that can change identity.

    The rail keeps the company name, the report count and every section link —
    the old version passed `AppShell` no `sections` and no `context`, so arriving
    here from a company page threw all of that away at the exact moment the
    student is being asked for a three-minute favour.

    It renders `AppShell` DIRECTLY with values derived from the cached page,
    rather than switching between `<AppShell>` and `<CompanyShell>` as the fetch
    resolves. Swapping the wrapper changes the element type mid-edit, and React
    unmounts the subtree when a type changes: the student would lose focus, and
    every `useId` in the form would be reissued, while typing. Same reason the
    shell is not a component declared in this render body.
  */
  const railSections = company.data ? companySections(company.data) : undefined;
  const railContext = company.data ? companyRailContext(company.data) : undefined;
  const companyName = company.data?.company_name;
  const backTo = `/companies/${companyId}`;

  /* ---------------- the confirmation ---------------- */
  if (submit.isSuccess) {
    const accepted = submit.data;
    return (
      <AppShell sections={railSections} context={railContext}>
        <div className="measure">
          <p className="rule-label text-confirmed">Recorded</p>
          <h1 className="mt-2 flex items-start gap-3 text-title font-semibold text-ink">
            <Icon name="checkCircle" size={28} className="mt-0.5 text-confirmed" />
            Thank you — that is on record.
          </h1>
          <p className="mt-4 text-read text-pretty text-ink-soft">
            Your report{companyName ? ` for ${companyName}` : ""} is in the corpus. What you wrote
            in “what surprised you” is shown to juniors word for word, and the structured parts —
            the rounds, the topics, the outcome — are what turn into the facts on the company page.
          </p>

          {/* What happens NEXT, and what does not. A claim needs a second
              independent account before it is marked confirmed, so the page may
              not visibly change yet — saying so here is the difference between
              "it worked" and "did that do anything?" */}
          <div className="mt-6 space-y-3">
            <Callout tone="positive" icon="check" title="You have the full pack unlocked.">
              <p className="mt-0.5">
                Preparation, talking points and the practice handoffs are open on this company now.
              </p>
            </Callout>
            {accepted?.queued_for_review ? (
              <Callout tone="note" icon="clock" title="A person will read this one first.">
                <p className="mt-0.5">
                  Something in it needs a human look before it becomes a public fact — usually a
                  detail that disagrees with the reports already on file. Your narrative and tip
                  are unaffected.
                </p>
              </Callout>
            ) : (
              <Callout tone="note" icon="scales" title="One report is not yet a confirmed fact.">
                <p className="mt-0.5">
                  Anything only you have told us stays in the community tray until a second
                  student's account matches it. That is why the page may look the same for now —
                  it is the rule working, not a lost submission.
                </p>
              </Callout>
            )}
          </div>

          <div className="mt-8 flex flex-wrap gap-2">
            <BtnLink to={backTo} icon="building">
              Back to {companyName ?? "the company"}
            </BtnLink>
            <BtnLink to={`${backTo}/prep`} variant="secondary" icon="target">
              See your preparation
            </BtnLink>
          </div>
        </div>
      </AppShell>
    );
  }

  /* ---------------- the form ---------------- */
  return (
    <AppShell sections={railSections} context={railContext}>
      <header>
        <p className="rule-label">{companyName ?? "This company"}</p>
        <h1 className="mt-1.5 text-title font-semibold text-ink">
          You gave this drive. Three minutes?
        </h1>
        <p className="measure mt-3 text-read text-pretty text-ink-soft">
          Your batchmates get this next year, and it unlocks the full pack for you right now.
          Posted anonymously unless you say otherwise — we never show your name against a report
          you marked anonymous.
        </p>
      </header>

      <form onSubmit={onSubmit} className="mt-10 space-y-10" noValidate>
        <Section label="The basics" icon="calendar" title="When and where">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field
              label="When was the drive?"
              error={showErrors ? dateError : null}
              hint="Roughly is fine — it is what tells juniors whether this is still current."
            >
              {({ id, describedBy, invalid }) => (
                <TextInput
                  id={id}
                  aria-describedby={describedBy}
                  aria-invalid={invalid || undefined}
                  type="date"
                  max={todayLocal()}
                  value={driveDate}
                  onChange={(event) => setDriveDate(event.target.value)}
                  required
                />
              )}
            </Field>

            <Field label="Campus" optional hint="Cutoffs and process differ by campus.">
              {({ id, describedBy }) => (
                <TextInput
                  id={id}
                  aria-describedby={describedBy}
                  value={campus}
                  onChange={(event) => setCampus(event.target.value)}
                  placeholder="Coimbatore"
                />
              )}
            </Field>
          </div>

          <div className="mt-4 sm:max-w-xs">
            <Field label="How did it end?">
              {({ id }) => (
                <SelectInput
                  id={id}
                  value={outcome}
                  onChange={(event) => setOutcome(event.target.value as Outcome)}
                >
                  {OUTCOMES.map((value) => (
                    <option key={value} value={value}>
                      {OUTCOME_LABEL[value]}
                    </option>
                  ))}
                </SelectInput>
              )}
            </Field>
          </div>
        </Section>

        <Section
          label="The structure"
          icon="listChecks"
          title="Your rounds"
          meta={`${rounds.length} ${rounds.length === 1 ? "round" : "rounds"}`}
        >
          <p className="measure text-sm text-ink-soft">
            This is the part that becomes “the process” on the company page. A round you are
            unsure about is still worth adding — the page shows how many people reported each
            thing, so one uncertain account never reads as established.
          </p>

          <div className="mt-4 space-y-3">
            {rounds.map((round, i) => (
              <Panel key={i} className="p-4">
                <div className="flex items-center justify-between gap-3">
                  <h3 className="text-sm font-semibold text-ink">Round {round.index}</h3>
                  {rounds.length > 1 && (
                    <Btn
                      type="button"
                      variant="ghost"
                      size="sm"
                      icon="trash"
                      onClick={() => removeRound(i)}
                      aria-label={`Remove round ${round.index}`}
                    >
                      Remove
                    </Btn>
                  )}
                </div>

                <div className="mt-3 grid gap-3 sm:grid-cols-3">
                  <Field label="Type">
                    {({ id }) => (
                      <SelectInput
                        id={id}
                        value={round.kind}
                        onChange={(event) =>
                          updateRound(i, { kind: event.target.value as RoundKind })
                        }
                      >
                        {ROUND_KINDS.map((kind) => (
                          <option key={kind} value={kind}>
                            {ROUND_LABEL[kind]}
                          </option>
                        ))}
                      </SelectInput>
                    )}
                  </Field>

                  <Field label="Minutes" optional>
                    {({ id }) => (
                      <TextInput
                        id={id}
                        type="number"
                        min={1}
                        max={600}
                        inputMode="numeric"
                        value={round.duration_min ?? ""}
                        onChange={(event) =>
                          updateRound(i, {
                            duration_min: event.target.value ? Number(event.target.value) : null,
                          })
                        }
                        placeholder="45"
                      />
                    )}
                  </Field>

                  <Field label="How hard did it feel?">
                    {({ id }) => (
                      <SelectInput
                        id={id}
                        value={round.difficulty}
                        onChange={(event) =>
                          updateRound(i, {
                            difficulty: event.target.value as SubmittedRoundIn["difficulty"],
                          })
                        }
                      >
                        <option value="easy">Easy</option>
                        <option value="medium">Medium</option>
                        <option value="hard">Hard</option>
                      </SelectInput>
                    )}
                  </Field>
                </div>

                <fieldset className="mt-4">
                  <legend className="text-sm font-medium text-ink">
                    Topics that came up
                    <span className="ml-1.5 font-normal text-ink-faint">
                      tap all that apply
                    </span>
                  </legend>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {COMMON_TOPICS.map((topic) => (
                      <Chip
                        key={topic}
                        selected={round.topics.includes(topic)}
                        onClick={() => toggleTopic(i, topic)}
                      >
                        {topic}
                      </Chip>
                    ))}
                  </div>
                </fieldset>

                <div className="mt-4">
                  <Field
                    label="Questions you remember"
                    optional
                    hint="One per line. These are shown verbatim, with your report counted as one source."
                  >
                    {({ id, describedBy }) => (
                      <TextArea
                        id={id}
                        aria-describedby={describedBy}
                        rows={3}
                        value={round.remembered_questions.join("\n")}
                        onChange={(event) =>
                          updateRound(i, {
                            remembered_questions: event.target.value.split("\n"),
                          })
                        }
                        placeholder={"Reverse a linked list\nWhy did you use Redis in that project?"}
                      />
                    )}
                  </Field>
                </div>
              </Panel>
            ))}
          </div>

          <Btn
            type="button"
            variant="secondary"
            icon="plus"
            className="mt-3"
            onClick={() => setRounds((rs) => [...rs, emptyRound(rs.length + 1)])}
          >
            Add round {rounds.length + 1}
          </Btn>
        </Section>

        <Section
          label="The part juniors actually read"
          icon="quote"
          title="In your own words"
        >
          <div className="space-y-4">
            <Field
              label="What surprised you?"
              hint="Shown word for word — we never summarise this or turn it into a fact."
            >
              {({ id, describedBy }) => (
                <TextArea
                  id={id}
                  aria-describedby={describedBy}
                  rows={4}
                  value={narrative}
                  onChange={(event) => setNarrative(event.target.value)}
                  placeholder="Technical round was almost entirely my project. Barely any DSA."
                />
              )}
            </Field>

            <Field label="One tip for juniors" optional>
              {({ id }) => (
                <TextArea
                  id={id}
                  rows={2}
                  value={tip}
                  onChange={(event) => setTip(event.target.value)}
                  placeholder="Practise writing code on paper."
                />
              )}
            </Field>
          </div>
        </Section>

        <Section
          label="Ten seconds, and it saves us guessing"
          icon="scales"
          title="How it felt"
        >
          <p className="measure text-sm text-ink-soft">
            Averaged across everyone who reported this drive, and shown with the number of ratings
            behind it. This is why we never need to run sentiment analysis over what you wrote —
            aggregation is arithmetic, and you told us directly.
          </p>
          <Panel className="mt-4 px-4 py-1">
            {RATING_ASPECTS.map(([key, label, low, high]) => (
              <LikertRow
                key={key}
                label={label}
                low={low}
                high={high}
                value={ratings[key]}
                onChange={(next) => setRatings((current) => ({ ...current, [key]: next }))}
              />
            ))}
          </Panel>
        </Section>

        <Section label="Before you send" icon="shield" title="How this is attributed">
          <CheckboxRow
            checked={anonymous}
            onChange={setAnonymous}
            label="Post anonymously"
            hint="On by default. Anonymous reports count exactly the same towards a confirmed fact — the corroboration rule does not care about your name."
          />
        </Section>

        {submit.isError && (
          <Callout
            tone="contested"
            icon="alert"
            title="That didn't send, and nothing was lost."
          >
            <p className="mt-0.5">
              Every answer above is still here. Press submit again — this is almost always a
              connection that dropped rather than a problem with what you wrote.
            </p>
          </Callout>
        )}

        <div className="flex flex-wrap items-center gap-3 border-t border-line pt-6">
          <Btn type="submit" size="lg" disabled={submit.isPending} icon="send">
            {submit.isPending ? "Sending…" : "Add my report"}
          </Btn>
          <BtnLink to={backTo} variant="ghost" size="lg">
            Cancel
          </BtnLink>
          {dirty && !submit.isPending && (
            <span className="provenance">nothing is saved until you press add</span>
          )}
        </div>
      </form>
    </AppShell>
  );
}
