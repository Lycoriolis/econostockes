"""One variable, one role (design §11) over the evidence of the flux-ladder fits."""

import numpy as np

def identify_roles(fits, threshold: float, *, winner_share: float, variables=None) -> dict:
    """One variable, one role (§11) over the contender evidence of `fits`.

    `variables` maps a contender name to the economic variable behind it (default: itself), so
    one variable offered in two slots can be caught. A contender with bagged inclusion below
    `threshold` is "empty". A variable included at or above it in two or more slots keeps one
    role only if the same slot carries the larger effect in at least `winner_share` of the bags
    in which any of them is selected, and in every era (era effects come from the same model
    as the bags); the winner is then "identified" and the other slots' contenders "excluded";
    otherwise all of them are "not identified". An era in which no slot carries any effect, or
    two slots tie at the top, has no winner (None), so that slot does not win every era. A slot is
    "filled" (with its identified contenders), "not identified", or "empty". Each contender
    must come from one fit only.
    """
    variables = dict(variables or {})
    evidence = [(f, ev) for f, fit in enumerate(fits) for ev in fit.contenders.values()]
    names = [ev.name for _, ev in evidence]
    if len(set(names)) != len(names):
        raise ValueError("a contender appears in more than one fit")
    by_var: dict[str, list] = {}
    for f, ev in evidence:
        by_var.setdefault(variables.get(ev.name, ev.name), []).append((f, ev))

    contenders, var_out = {}, {}
    for var, items in by_var.items():
        strong = [(f, ev) for f, ev in items if ev.inclusion >= threshold]
        slots = sorted({ev.slot for _, ev in strong})
        verdicts = {ev.name: "empty" for _, ev in items}
        role, share, era_winners = None, None, []
        if len(slots) == 1:
            role = slots[0]
            verdicts.update({ev.name: "identified" for _, ev in strong})
        elif len(slots) > 1:
            role, share, era_winners = _winner(strong)
            if (role is not None and share >= winner_share
                    and all(w == role for w in era_winners)):
                for _, ev in strong:
                    verdicts[ev.name] = "identified" if ev.slot == role else "excluded"
            else:
                role = None
                verdicts.update({ev.name: "not identified" for _, ev in strong})
        verdict = ("not identified" if len(slots) > 1 and role is None
                   else "identified" if role is not None else "empty")
        var_out[var] = {"verdict": verdict, "role": role, "slots_included": slots,
                        "winner_share": share, "era_winners": era_winners,
                        "contenders": [ev.name for _, ev in items]}
        for _, ev in items:
            contenders[ev.name] = {
                "variable": var, "slot": ev.slot, "verdict": verdicts[ev.name],
                "inclusion": ev.inclusion, "coefficient": ev.coefficient, "effect": ev.effect,
                "era_signs": [int(np.sign(c)) for c in ev.era_coefficients], "era_t": ev.era_t}

    slots_out: dict[str, dict] = {}
    for name, info in contenders.items():
        entry = slots_out.setdefault(info["slot"], {"identified": [], "verdict": "empty"})
        if info["verdict"] == "identified":
            entry["identified"].append(name)
    for slot, entry in slots_out.items():
        states = {c["verdict"] for c in contenders.values() if c["slot"] == slot}
        entry["verdict"] = ("filled" if entry["identified"] else
                            "not identified" if "not identified" in states else "empty")
    return {"threshold": float(threshold), "winner_share": float(winner_share),
            "contenders": contenders, "variables": var_out, "slots": slots_out}


def _winner(strong):
    """Slot with the larger effect per bag (same fit only) and per era."""
    fits = {f for f, _ in strong}
    if len(fits) != 1:
        return None, 0.0, []
    bag_slots = []
    n_bags = min(len(ev.bag_effects) for _, ev in strong)
    for b in range(n_bags):
        live = [(ev.bag_effects[b], ev.slot) for _, ev in strong if ev.bag_coefficients[b] != 0]
        if live:
            bag_slots.append(max(live)[1])
    if not bag_slots:
        return None, 0.0, []
    counts = {s: bag_slots.count(s) for s in set(bag_slots)}
    role = max(counts, key=counts.get)
    n_eras = min(len(ev.era_effects) for _, ev in strong)
    era_winners = [_era_winner([(ev.era_effects[e], ev.slot) for _, ev in strong])
                   for e in range(n_eras)]
    return role, counts[role] / len(bag_slots), era_winners


def _era_winner(effects) -> str | None:
    """The slot with the largest era effect; None (no winner) when no slot carries any effect
    or two slots tie at the top, so that era never confirms a role by the order of slot names."""
    top = max(e for e, _ in effects)
    leaders = {slot for e, slot in effects if e == top}
    return leaders.pop() if top > 0 and len(leaders) == 1 else None
