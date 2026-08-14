"""M15 — Company Guider · official-source ingestion (§6.8).

Curated, not discovered. A human records five URLs per company, once, in about
five minutes. We deliberately do NOT build automated domain discovery: company
name to domain resolution fails on acquisitions, regional sites, .in vs .com,
the consulting arm vs the product arm, and plain name collisions — and every
one of those failures produces a page that is confidently about the wrong
company (§3.2.7).

The pipeline is:

    curated URL -> robots -> fetch -> extract -> VALIDATE -> claim + source

and the only part that is interesting is the validation. Everything downstream
of it already exists and is already safe: `verification.supports()` rejects any
official or web source whose `extraction_validated` is not True, that drops the
claim to `rejected`, and `build_fact_blocks` never renders a rejected claim.
So this package is not adding a safety mechanism — it is filling the hole in
one that was wired up from the first commit.
"""
