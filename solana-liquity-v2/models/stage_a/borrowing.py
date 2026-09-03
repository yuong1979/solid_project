from dataclasses import dataclass


@dataclass
class BorrowResult:
    xusd_minted: float = 0.0
    collateral_added: float = 0.0
    fee_paid: float = 0.0


class BorrowingMechanism:
    """Placeholder — no behavioral assumptions encoded yet.

    The eventual Stage A model will define when/how borrowing occurs:
    who borrows, collateral ratios, interest rates, minting response to
    above-peg XUSD demand. For now this is a no-op scaffold.
    """

    name = "placeholder"

    def try_borrow(self, xusd_demand: float, **kwargs) -> BorrowResult:
        return BorrowResult()
