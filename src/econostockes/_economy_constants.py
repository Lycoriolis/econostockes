"""Shared constants for `Economy` and its subsystem mixins."""

REVENUE_RULES = ("output", "wright")
_N_FLOW_TYPES = 3
_REACH_MAX_DENOMINATOR = 1 << 20
# The two kinds of account that review their bank (layer 2): an agent's own money (capitalist
# heads' included) and a co-op's cash. State cash never reviews.
_AGENT_ACCOUNT, _COOP_ACCOUNT = 0, 1
_PAYOUT_HISTORY_MONTHS = 24  # ruling S10: the dividend cut compares two 12-month payouts
_CLASS_HAZARD_MONTHS = 12  # spec 4b-d: the class hazard's window
_YOUNG_FIRM_MONTHS = 12  # a firm under 12 months old is in the young class
_NO_LIMIT = 1 << 62  # the exposure room without a large-exposure cap (more than any book)
# The terms of the firm-cash identity (survival task 8, `Economy.firm_cash_gap`): this month's
# flows into and out of the capitalist firms' cash under `firm_books`. "draws" equals the sum
# of `_draws` (the owner's income); "equity_returned" is the part of a step-4 debt draw
# (`legal_form`) taken from the owner's equity stake, a return of capital, not income.
_CASH_IN = ("revenue", "borrowed", "equity", "injected", "refunds", "interest", "payouts")
_CASH_OUT = ("wages", "repaid", "invested", "draws", "creditors", "to_owner", "bail_in",
             "equity_returned")
# The kinds of separation (public finance, task 2; preflight N5, N6): only the first three give
# unemployment insurance.
SEPARATION_KINDS = ("layoff", "closure", "distress", "quit", "move", "coop", "founder", "death")
UI_KINDS = ("layoff", "closure", "distress")
# `_close_firm` causes that are distress exits (kind "distress"); every other cause is "closure".
_DISTRESS_CAUSES = ("distress_wage", "distress_loan")

POOL_TERMS = (
    "capitalist_revenue",
    "noncapitalist_revenue",
    "capitalist_wages",
    "owner_spending",
    "other_spending",
    "investment",
    "final_spending",
    "government_spending",
)
