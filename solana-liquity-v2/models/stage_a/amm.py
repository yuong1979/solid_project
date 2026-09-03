import math


class ConstantProductAMM:
    def __init__(self, xusd_reserve: float, asset_reserve: float, fee_bps: int = 0):
        if xusd_reserve <= 0 or asset_reserve <= 0:
            raise ValueError("Initial reserves must be positive")
        if fee_bps < 0:
            raise ValueError("fee_bps must be non-negative")
        self.xusd_reserve = float(xusd_reserve)
        self.asset_reserve = float(asset_reserve)
        self.fee_bps = fee_bps
        self._k = self.xusd_reserve * self.asset_reserve
        self.total_fees_collected_xusd = 0.0
        self.total_fees_collected_asset = 0.0

    @property
    def k(self) -> float:
        return self._k

    def pool_price(self) -> float:
        return self.xusd_reserve / self.asset_reserve

    def swap_xusd_for_asset(self, xusd_in: float) -> float:
        if xusd_in <= 0:
            raise ValueError("xusd_in must be positive")
        fee = xusd_in * self.fee_bps / 10000
        xusd_after_fee = xusd_in - fee
        if xusd_after_fee <= 0:
            return 0.0
        new_xusd = self.xusd_reserve + xusd_after_fee
        new_asset = self._k / new_xusd
        asset_out = self.asset_reserve - new_asset
        if asset_out <= 0 or asset_out > self.asset_reserve:
            raise ValueError("Swap would exhaust asset reserve")
        self.xusd_reserve = self.xusd_reserve + xusd_in
        self.asset_reserve = new_asset
        self._k = self.xusd_reserve * self.asset_reserve
        if fee > 0:
            self.total_fees_collected_xusd += fee
        return asset_out

    def swap_asset_for_xusd(self, asset_in: float) -> float:
        if asset_in <= 0:
            raise ValueError("asset_in must be positive")
        fee = asset_in * self.fee_bps / 10000
        asset_after_fee = asset_in - fee
        if asset_after_fee <= 0:
            return 0.0
        new_asset = self.asset_reserve + asset_after_fee
        new_xusd = self._k / new_asset
        xusd_out = self.xusd_reserve - new_xusd
        if xusd_out <= 0 or xusd_out > self.xusd_reserve:
            raise ValueError("Swap would exhaust XUSD reserve")
        self.asset_reserve = self.asset_reserve + asset_in
        self.xusd_reserve = new_xusd
        self._k = self.xusd_reserve * self.asset_reserve
        if fee > 0:
            self.total_fees_collected_asset += fee
        return xusd_out
