from app.brokers.alpaca_broker import AlpacaBroker
from app.brokers.base import BaseBroker
from app.brokers.binance_broker import BinanceBroker
from app.brokers.paper_broker import PaperBroker
from app.config import Settings


def broker_factory(settings: Settings) -> BaseBroker:
    broker_type = settings.broker_type.lower()
    if broker_type == "paper":
        return PaperBroker()
    if broker_type == "binance":
        return BinanceBroker(settings)
    if broker_type == "alpaca":
        return AlpacaBroker(settings)
    raise ValueError(f"Unsupported BROKER_TYPE: {settings.broker_type}")

