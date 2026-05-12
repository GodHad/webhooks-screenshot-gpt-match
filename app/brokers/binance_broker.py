from app.brokers.base import BaseBroker
from app.config import Settings
from app.schemas import OrderRequest, OrderResponse


class BinanceBroker(BaseBroker):
    name = "binance"

    def __init__(self, settings: Settings):
        self.settings = settings

    async def place_order(self, order: OrderRequest) -> OrderResponse:
        # TODO: Implement signed Binance order placement with configured API keys.
        return OrderResponse(
            broker=self.name,
            order_id=None,
            status="not_implemented",
            raw_response={"message": "Binance broker adapter is a skeleton", "order": order.model_dump(mode="json")},
        )

