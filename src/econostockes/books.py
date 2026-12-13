"""Reserves at the central bank: each payment between accounts posts payer bank -> payee bank
(stage 3 plan A, layer 1; spec section 5, settlement).

Banks are numbered 0 .. B - 1 and the central bank (CB) is `cb` = B. The CB holds the
treasury when it is there (`BankingConfig.treasury_at_cb`), the coins spent this month and
not yet cleared, and it is where issued coins come from and withdrawn coins go. A payment
inside one bank (the CB included), or of 0 coins, posts nothing. Under gross settlement
(`net=False`) a posting moves reserves at once: the payer bank's reserves fall by the coins
and the payee bank's rise, the CB's side being implicit. Under net settlement (`net=True`,
`BankingConfig.clearing_enabled`) it is recorded instead in a (B + 1) x (B + 1) clearing
ledger, payer row, payee column, and `settle()` (step 17c, after the month's last payment)
moves each bank's net position, column sum - row sum, into its reserves and clears the
ledger. The positions sum to 0 over the banks and the CB, so both modes end the month with the
same reserves. Each bank keeps R + L = D + A + E exactly (`gaps`) at once under gross
settlement and after `settle()` under net: R reserves, L loans, D deposits, A central-bank
advances, E equity.

In either mode the books count the month's postings (from `start_month`): each bank's and the
CB's net position, inflow - outflow (`month_positions`; `month_outflow(b)` is minus bank b's),
and `month_gross`, the coins posted between two different banks. Clearing posts the coins it
moves, so a capitalist's revenue counts as CB -> owner, net of the revenue tax, and the tax as
CB -> treasury (nothing when the treasury is at the CB).

`move` moves reserves now in either mode and is not a payment (not counted): the facility's
postings after settlement use it (ruling S3).
"""

import numpy as np

from .bank import Bank


def _coins(value: int) -> int:
    if value < 0:
        raise ValueError(f"coins must be >= 0, got {value}")
    return int(value)


def _check_index(name: str, index: int, cb: int) -> None:
    if not 0 <= index <= cb:
        raise ValueError(f"{name} bank index must be in [0, {cb}], got {index}")


class BankBooks:
    """The banks' reserves, moved by postings between banks (index `cb` is the CB), gross or
    through a clearing ledger settled net (`net`)."""

    def __init__(self, banks: list[Bank], net: bool = False) -> None:
        self.banks = banks
        self.cb = len(banks)
        self.net = net
        self._ledger = np.zeros((self.cb + 1, self.cb + 1), dtype=np.int64)
        self.start_month()

    def start_month(self) -> None:
        """Zero the month's counts of postings (`month_positions`, `month_gross`)."""
        self._position = [0] * (self.cb + 1)
        self.month_gross = 0

    def post(self, payer: int, payee: int, coins: int) -> None:
        """A payment of `coins` from an account at bank `payer` to one at bank `payee`; both
        indices in [0, `cb`] (ValueError otherwise)."""
        payer, payee = int(payer), int(payee)
        _check_index("payer", payer, self.cb)
        _check_index("payee", payee, self.cb)
        coins = _coins(coins)
        if payer == payee or coins == 0:
            return
        self._position[payer] -= coins
        self._position[payee] += coins
        self.month_gross += coins
        if self.net:
            self._ledger[payer, payee] += coins
        else:
            self.move(payer, payee, coins)

    def move(self, payer: int, payee: int, coins: int) -> None:
        """Move `coins` of reserves from `payer` to `payee` now (the CB side is implicit)."""
        payer, payee = int(payer), int(payee)
        _check_index("payer", payer, self.cb)
        _check_index("payee", payee, self.cb)
        coins = _coins(coins)
        if payer != self.cb:
            self.banks[payer].reserves -= coins
        if payee != self.cb:
            self.banks[payee].reserves += coins

    def post_many(self, payers, payees, coins) -> None:
        """The array form of `post`; scalars broadcast against arrays."""
        payers, payees, coins = np.broadcast_arrays(
            np.asarray(payers, dtype=np.int64), np.asarray(payees, dtype=np.int64),
            np.asarray(coins, dtype=np.int64),
        )
        for name, index in (("payer", payers), ("payee", payees)):
            bad = (index < 0) | (index > self.cb)
            if bad.any():
                _check_index(name, int(index[bad][0]), self.cb)
        if (coins < 0).any():
            raise ValueError(f"coins must be >= 0, got {int(coins.min())}")
        live = (payers != payees) & (coins != 0)
        if not live.any():
            return
        payers, payees, coins = payers[live], payees[live], coins[live]
        change = np.zeros(self.cb + 1, dtype=np.int64)
        np.add.at(change, payees, coins)
        np.subtract.at(change, payers, coins)
        for b in np.flatnonzero(change).tolist():
            self._position[b] += int(change[b])
        self.month_gross += int(coins.sum())
        if self.net:
            np.add.at(self._ledger, (payers, payees), coins)
            return
        for b in np.flatnonzero(change[: self.cb]).tolist():
            self.banks[b].reserves += int(change[b])

    def settle(self) -> np.ndarray:
        """Net the ledger into reserves: return each bank's and the CB's net position (length
        B + 1, column sum - row sum, summing to 0), move the banks' into their reserves and
        clear the ledger. Under gross settlement nothing is pending: all zeros."""
        ledger = self._ledger
        net = ledger.sum(axis=0) - ledger.sum(axis=1)
        for b in np.flatnonzero(net[: self.cb]).tolist():
            self.banks[b].reserves += int(net[b])
        ledger[:] = 0
        return net

    def pending(self) -> int:
        """Coins waiting in the clearing ledger (0 right after `settle`)."""
        return int(self._ledger.sum())

    def month_positions(self) -> np.ndarray:
        """This month's net position of each bank and the CB from its postings, inflow -
        outflow (length B + 1, summing to 0), whatever the settlement mode."""
        return np.array(self._position, dtype=np.int64)

    def month_outflow(self, b: int) -> int:
        """Bank b's net reserve loss from this month's payments so far, the same under gross
        and net settlement (settled or not)."""
        return -self._position[b]

    def gaps(self, deposits) -> np.ndarray:
        """Per bank R + L - D - A - E, D the bank's deposits; 0 when the books are right."""
        return np.array(
            [bank.book_gap(int(d)) for bank, d in zip(self.banks, deposits, strict=True)], dtype=np.int64
        )
