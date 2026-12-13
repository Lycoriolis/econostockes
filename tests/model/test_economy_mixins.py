"""`Economy` is assembled from subsystem mixins. A method defined in two of them would resolve
by the order of `Economy`'s bases and silently shadow the other, so no name may be defined
twice across `Economy` and its mixins."""

from collections import defaultdict

from econostockes.economy import Economy


def _defined_names(cls) -> set[str]:
    return {name for name in vars(cls) if not (name.startswith("__") and name.endswith("__"))}


def test_no_name_is_defined_in_two_classes():
    where = defaultdict(list)
    for cls in Economy.__mro__:
        if cls is object:
            continue
        for name in _defined_names(cls):
            where[name].append(cls.__name__)
    clashes = {name: owners for name, owners in where.items() if len(owners) > 1}
    assert not clashes, f"defined in more than one class of Economy: {clashes}"


def test_every_base_is_a_subsystem_mixin():
    for cls in Economy.__bases__:
        assert cls.__name__.endswith("Mixin")
        assert cls.__module__.startswith("econostockes._economy_")
        assert "__init__" not in vars(cls)  # state is set up by `Economy.__init__` alone


# The allowed bases of `Economy`, in order: a new part is added here in the commit that adds it.
ALLOWED_BASES = (
    "_CapitalMixin",
    "_PublicFinanceMixin",
    "_SurvivalMixin",
    "_CreditMixin",
    "_BankingMixin",
    "_RecordMixin",
    "_FirmsMixin",
    "_PolicyMixin",
    "_SystemsMixin",
    "_LabourMixin",
    "_MarketMixin",
)


def test_bases_are_the_allowed_parts():
    assert tuple(cls.__name__ for cls in Economy.__bases__) == ALLOWED_BASES
