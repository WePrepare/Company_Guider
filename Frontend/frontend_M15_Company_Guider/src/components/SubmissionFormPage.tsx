/**
 * The submission form — the moat (M15 §2.4).
 *
 * It must take three minutes. Structured fields so it is machine-usable on
 * submission, anonymous by default, and the free-text boxes are the part
 * juniors actually read, so they are prominent rather than buried.
 */

import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { AppShell } from "../ui/AppShell";
import { useSubmitExperience } from "../api";
import { ROUND_LABEL, type Outcome, type RoundKind, type SubmittedRoundIn } from "../types";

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

function candidateId(): string {
  const KEY = "ai-interviewer.candidate-id";
  let id = localStorage.getItem(KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(KEY, id);
  }
  return id;
}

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

export function SubmissionFormPage() {
  const { companyId } = useParams<{ companyId: string }>();
  const navigate = useNavigate();
  const submit = useSubmitExperience(companyId ?? "");

  const [rounds, setRounds] = useState<SubmittedRoundIn[]>([emptyRound(1)]);
  const [driveDate, setDriveDate] = useState(new Date().toISOString().slice(0, 10));
  const [campus, setCampus] = useState("");
  const [outcome, setOutcome] = useState<Outcome>("result_pending");
  const [narrative, setNarrative] = useState("");
  const [tip, setTip] = useState("");
  const [anonymous, setAnonymous] = useState(true);
  const [ratings, setRatings] = useState({
    interviewer_behaviour: null as number | null,
    mentorship: null as number | null,
    work_life: null as number | null,
    overall: null as number | null,
  });

  function updateRound(i: number, patch: Partial<SubmittedRoundIn>) {
    setRounds((rs) => rs.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  }

  function toggleTopic(i: number, topic: string) {
    const current = rounds[i].topics;
    updateRound(i, {
      topics: current.includes(topic)
        ? current.filter((t) => t !== topic)
        : [...current, topic],
    });
  }

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!companyId) return;
    submit.mutate(
      {
        candidate_id: candidateId(),
        company_id: companyId,
        drive_variant_id: null,
        drive_id: null,
        drive_date: driveDate,
        campus,
        anonymous,
        rounds,
        outcome,
        package_offered_lpa: null,
        narrative: narrative.trim() || null,
        tip: tip.trim() || null,
        ratings,
      },
      { onSuccess: () => navigate(`/companies/${companyId}`) },
    );
  }

  const field =
    "w-full rounded border border-line bg-surface-raised px-2 py-1.5 text-sm text-ink";

  return (
    <AppShell>
      <Link to={`/companies/${companyId}`} className="text-sm text-brand hover:underline">
        ← back to the company page
      </Link>

      <h1 className="mt-2 text-xl font-semibold text-ink">You gave this drive. Two minutes?</h1>
      <p className="mt-1 text-sm text-ink-soft">
        Your batchmates get this next year, and it unlocks the full pack for you
        right now. Posted anonymously unless you say otherwise.
      </p>

      <form onSubmit={onSubmit} className="mt-5 space-y-5">
        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label htmlFor="drive-date" className="text-sm font-medium text-ink">
              When was the drive?
            </label>
            <input
              id="drive-date"
              type="date"
              value={driveDate}
              onChange={(e) => setDriveDate(e.target.value)}
              required
              className={`mt-1 ${field}`}
            />
          </div>
          <div>
            <label htmlFor="campus" className="text-sm font-medium text-ink">
              Campus
            </label>
            <input
              id="campus"
              value={campus}
              onChange={(e) => setCampus(e.target.value)}
              placeholder="Coimbatore"
              className={`mt-1 ${field}`}
            />
          </div>
        </div>

        {/* rounds */}
        <fieldset className="space-y-3">
          <legend className="text-sm font-medium text-ink">
            How many rounds did you have?
          </legend>
          {rounds.map((round, i) => (
            <div key={i} className="rounded-lg border border-line p-3">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-ink">Round {round.index}</p>
                {rounds.length > 1 && (
                  <button
                    type="button"
                    onClick={() => setRounds((rs) => rs.filter((_, j) => j !== i))}
                    className="text-xs text-ink-faint underline"
                  >
                    remove
                  </button>
                )}
              </div>

              <div className="mt-2 grid gap-2 sm:grid-cols-3">
                <label className="text-xs text-ink-soft">
                  Type
                  <select
                    value={round.kind}
                    onChange={(e) => updateRound(i, { kind: e.target.value as RoundKind })}
                    className={`mt-0.5 ${field}`}
                  >
                    {ROUND_KINDS.map((k) => (
                      <option key={k} value={k}>
                        {ROUND_LABEL[k]}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="text-xs text-ink-soft">
                  Minutes
                  <input
                    type="number"
                    min={1}
                    value={round.duration_min ?? ""}
                    onChange={(e) =>
                      updateRound(i, {
                        duration_min: e.target.value ? Number(e.target.value) : null,
                      })
                    }
                    className={`mt-0.5 ${field}`}
                  />
                </label>
                <label className="text-xs text-ink-soft">
                  Difficulty
                  <select
                    value={round.difficulty}
                    onChange={(e) =>
                      updateRound(i, {
                        difficulty: e.target.value as SubmittedRoundIn["difficulty"],
                      })
                    }
                    className={`mt-0.5 ${field}`}
                  >
                    <option value="easy">easy</option>
                    <option value="medium">medium</option>
                    <option value="hard">hard</option>
                  </select>
                </label>
              </div>

              <p className="mt-2 text-xs text-ink-soft">Topics (tap all that came up)</p>
              <div className="mt-1 flex flex-wrap gap-1">
                {COMMON_TOPICS.map((t) => (
                  <button
                    key={t}
                    type="button"
                    onClick={() => toggleTopic(i, t)}
                    aria-pressed={round.topics.includes(t)}
                    className={`rounded-full border px-2 py-0.5 text-xs ${
                      round.topics.includes(t)
                        ? "border-brand bg-brand text-white"
                        : "border-line text-ink-soft hover:border-brand"
                    }`}
                  >
                    {t}
                  </button>
                ))}
              </div>

              <label className="mt-2 block text-xs text-ink-soft">
                Questions you remember (one per line)
                <textarea
                  rows={2}
                  value={round.remembered_questions.join("\n")}
                  onChange={(e) =>
                    updateRound(i, {
                      remembered_questions: e.target.value.split("\n").filter(Boolean),
                    })
                  }
                  className={`mt-0.5 ${field}`}
                />
              </label>
            </div>
          ))}

          <button
            type="button"
            onClick={() => setRounds((rs) => [...rs, emptyRound(rs.length + 1)])}
            className="rounded border border-line px-3 py-1.5 text-sm hover:border-brand"
          >
            + Add round {rounds.length + 1}
          </button>
        </fieldset>

        <div>
          <label htmlFor="outcome" className="text-sm font-medium text-ink">
            Outcome
          </label>
          <select
            id="outcome"
            value={outcome}
            onChange={(e) => setOutcome(e.target.value as Outcome)}
            className={`mt-1 ${field}`}
          >
            {OUTCOMES.map((o) => (
              <option key={o} value={o}>
                {o.replace(/_/g, " ")}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="narrative" className="text-sm font-medium text-ink">
            What surprised you?
          </label>
          <p className="text-xs text-ink-soft">
            This is the part juniors actually read. It is shown word for word.
          </p>
          <textarea
            id="narrative"
            rows={3}
            value={narrative}
            onChange={(e) => setNarrative(e.target.value)}
            placeholder="Technical round was almost entirely my project. Barely any DSA."
            className={`mt-1 ${field}`}
          />
        </div>

        <div>
          <label htmlFor="tip" className="text-sm font-medium text-ink">
            One tip for juniors
          </label>
          <textarea
            id="tip"
            rows={2}
            value={tip}
            onChange={(e) => setTip(e.target.value)}
            placeholder="Practise writing code on paper."
            className={`mt-1 ${field}`}
          />
        </div>

        <fieldset>
          <legend className="text-sm font-medium text-ink">
            Optional — ten seconds, and it saves us guessing
          </legend>
          <div className="mt-2 space-y-2">
            {(
              [
                ["interviewer_behaviour", "Interviewer behaviour"],
                ["overall", "Overall experience"],
              ] as const
            ).map(([key, label]) => (
              <div key={key} className="flex items-center gap-2">
                <span className="w-44 text-sm text-ink-soft">{label}</span>
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    type="button"
                    aria-pressed={ratings[key] === n}
                    aria-label={`${label}: ${n} out of 5`}
                    onClick={() => setRatings((r) => ({ ...r, [key]: n }))}
                    className={`h-7 w-7 rounded border text-xs ${
                      ratings[key] === n
                        ? "border-brand bg-brand text-white"
                        : "border-line text-ink-soft hover:border-brand"
                    }`}
                  >
                    {n}
                  </button>
                ))}
                <button
                  type="button"
                  onClick={() => setRatings((r) => ({ ...r, [key]: null }))}
                  className="text-xs text-ink-faint underline"
                >
                  skip
                </button>
              </div>
            ))}
          </div>
        </fieldset>

        <label className="flex items-center gap-2 text-sm text-ink">
          <input
            type="checkbox"
            checked={anonymous}
            onChange={(e) => setAnonymous(e.target.checked)}
          />
          Post anonymously
        </label>

        {submit.isError && (
          <p role="alert" className="rounded border border-contested/40 bg-contested-soft/40 p-2 text-sm">
            Could not submit. Is the backend running? Your answers are still here
            — press submit again.
          </p>
        )}

        <button
          type="submit"
          disabled={submit.isPending}
          className="rounded bg-brand px-5 py-2 font-medium text-white disabled:opacity-60"
        >
          {submit.isPending ? "Submitting…" : "Submit"}
        </button>
      </form>
    </AppShell>
  );
}
