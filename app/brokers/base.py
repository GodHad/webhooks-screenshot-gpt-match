from abc import ABC, abstractmethod

from app.schemas import OrderRequest, OrderResponse


class BaseBroker(ABC):
    name: str

    @abstractmethod
    async def place_order(self, order: OrderRequest) -> OrderResponse:
        ...

