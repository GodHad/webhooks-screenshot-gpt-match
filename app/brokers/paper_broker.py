from uuid import uuid4

from app.brokers.base import BaseBroker
from app.schemas import OrderRequest, OrderResponse


class PaperBroker(BaseBroker):
    name = "paper"

    async def place_order(self, order: OrderRequest) -> OrderResponse:
        order_id = f"paper-{uuid4()}"
        return OrderResponse(
            broker=self.name,
            order_id=order_id,
            status="filled",
            raw_response={"paper": True, "order": order.model_dump(mode="json"), "order_id": order_id},
        )

