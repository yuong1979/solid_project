from dataclasses import dataclass


@dataclass
class RedeemResult:
    xusd_burned: float = 0.0
    asset_received: float = 0.0
    fee_paid: float = 0.0


class RedemptionMechanism:
    """Placeholder — no behavioral assumptions encoded yet.

    The eventual Stage A model will define when/how redemptions occur:
    latency, ordering, capacity, gas constraints, and the Liquity V2
    rate-ordered selection logic. For now this is a no-op scaffold.
    """

    name = "placeholder"

    def try_redeem(self, xusd_amount: float, **kwargs) -> RedeemResult:
        return RedeemResult()
