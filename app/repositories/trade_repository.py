from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Trade
from app.schemas import OrderRequest, OrderResponse
from app.utils.time import utc_day_bounds, utc_now


class TradeRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_trade(self, signal_id: int, order: OrderRequest, response: OrderResponse) -> Trade:
        trade = Trade(
            signal_id=signal_id,
            symbol=order.symbol,
            side=order.side.value,
            quantity=order.quantity,
            entry_price=order.entry_price,
            stop_loss=order.stop_loss,
            take_profit=order.take_profit,
            broker=response.broker,
            broker_order_id=response.order_id,
            status=response.status,
            broker_response=response.raw_response,
        )
        self.db.add(trade)
        await self.db.flush()
        return trade

    async def count_trades_today(self) -> int:
        start, end = utc_day_bounds()
        result = await self.db.execute(select(func.count(Trade.id)).where(Trade.created_at.between(start, end)))
        return int(result.scalar_one())

    async def daily_realized_loss(self) -> float:
        start, end = utc_day_bounds()
        result = await self.db.execute(
            select(func.coalesce(func.sum(Trade.realized_pnl), 0)).where(
                Trade.created_at.between(start, end),
                Trade.realized_pnl < 0,
            )
        )
        return abs(float(result.scalar_one()))

    async def latest_trade_for_symbol(self, symbol: str) -> Trade | None:
        result = await self.db.execute(
            select(Trade).where(Trade.symbol == symbol.upper()).order_by(Trade.created_at.desc()).limit(1)
        )
        return result.scalar_one_or_none()

    async def within_cooldown(self, symbol: str, cooldown_seconds: int) -> bool:
        latest = await self.latest_trade_for_symbol(symbol)
        if not latest:
            return False
        cutoff = utc_now() - timedelta(seconds=cooldown_seconds)
        created_at = latest.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=cutoff.tzinfo)
        return created_at >= cutoff

