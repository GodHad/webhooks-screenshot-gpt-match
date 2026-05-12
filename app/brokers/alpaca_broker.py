from app.brokers.base import BaseBroker
from app.config import Settings
from app.schemas import OrderRequest, OrderResponse


class AlpacaBroker(BaseBroker):
    name = "alpaca"

    def __init__(self, settings: Settings):
        self.settings = settings

    async def place_order(self, order: OrderRequest) -> OrderResponse:
        # TODO: Implement Alpaca order placement using ALPACA_API_KEY and ALPACA_API_SECRET.
        return OrderResponse(
            broker=self.name,
            order_id=None,
            status="not_implemented",
            raw_response={"message": "Alpaca broker adapter is a skeleton", "order": order.model_dump(mode="json")},
        )

