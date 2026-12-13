"""Plan B pre-flight S6: the books arm's fingerprint, pinned before plan B changed any code."""

import pytest
from fingerprint_util import books_fingerprints

# survival_economy(0, capital=books arm, ...), 36 months, at 2a7f195 (code of 970eba1).
# recomputed after the logic review's wear carry (finding 3.1, 2026-12-09)
BOOKS_FINGERPRINT_09ca88c = "159e43dad2792899e47e1a8774cea001837cb71900766fa44cca1db525716c89"


@pytest.mark.slow
def test_books_arm_fingerprint_unchanged():
    assert books_fingerprints()[-1] == BOOKS_FINGERPRINT_09ca88c


# The `books_owner` arm (books switches + working_owner), 36 months, seed 0, computed after
# task 2 fix round 1 (pre-flight S6): task 3 checks it is unchanged with `firm_types` off.
# recomputed after Wave 2 audit fixes (_vacancy_step two-pass, solo job-to-job, _end_books_firm flows)
# recomputed after the logic review's wear carry (finding 3.1, 2026-12-09)
BOOKS_OWNER_FINGERPRINT = "c018bcc08a07d83aef63d9828f220a8c509ab95896ba99e8dfd660f5f7e6fae0"


@pytest.mark.slow
def test_books_owner_arm_fingerprint_unchanged():
    assert books_fingerprints(working_owner=True)[-1] == BOOKS_OWNER_FINGERPRINT


# The `types` arm (books switches + working_owner + firm_types), 36 months, seed 0, computed
# after task 3 fix round 1 (pre-flight S6): task 4 checks it is unchanged with `learning_exit` off.
# recomputed after Wave 2 audit fixes
# recomputed after the logic review's wear carry (finding 3.1, 2026-12-09)
# recomputed after the logic review's bail-in cut of books-firm cash (finding 3.3, 2026-12-09):
# the arm's one such cut, 1 coin in month 27, now comes out of undrawn profit
TYPES_FINGERPRINT = "d230028600f6a78815714981218823108ce04ad0e2fd93d62a0674916fdbbf96"


@pytest.mark.slow
def test_types_arm_fingerprint_unchanged():
    assert books_fingerprints(working_owner=True, firm_types=True)[-1] == TYPES_FINGERPRINT


# The `learning` arm (the `types` switches + learning_exit), 36 months, seed 0, computed after
# task 4 fix round 3 (ruling T4 deflator and R0 fallback; pre-flight S6): later tasks check it is unchanged with their switches off.
# recomputed after task 6 fix round 1 (spec Amendment 3: the exit test's one valuation)
# recomputed after the final fix wave (spec Amendment 4: pre-tax v, labour-force u)
# recomputed after Wave 2 audit fixes
# recomputed after the logic review's wear carry (finding 3.1, 2026-12-09)
LEARNING_FINGERPRINT = "81cdc877b43c7436e132e83dedcd4e1d5a743a3a46a553857bddb0b5c11aa844"


@pytest.mark.slow
def test_learning_arm_fingerprint_unchanged():
    assert books_fingerprints(working_owner=True, firm_types=True,
                              learning_exit=True)[-1] == LEARNING_FINGERPRINT


# The `customers` arm (the `learning` switches + customer_capital), 36 months, seed 0, computed
# on the task 5 code (pre-flight S6): later tasks check it is unchanged with their switches off.
# recomputed after task 6 fix round 1 (spec Amendment 3)
# recomputed after the final fix wave (spec Amendment 4: pre-tax v, labour-force u)
# recomputed after Wave 2 audit fixes
# recomputed after the logic review's wear carry (finding 3.1, 2026-12-09)
CUSTOMERS_FINGERPRINT = "583e52df4b50123bd0e5d5d54f13ca07e6d1fcd6c01ac0bc118945aae085989c"


# The `founding` arm (the `customers` switches + occupational_founding), 36 months, seed 0,
# computed on the task 6 code (pre-flight S6).
# recomputed after task 6 fix round 1 (spec Amendment 3)
# recomputed after the final fix wave (spec Amendment 4: pre-tax v, labour-force u)
# recomputed after Wave 2 audit fixes
# recomputed after the logic review's wear carry (finding 3.1, 2026-12-09)
FOUNDING_FINGERPRINT = "047b43d8742f69f3336ccebbd5346d17da9a06b74fbeb713ee6988c4d7e2507b"
