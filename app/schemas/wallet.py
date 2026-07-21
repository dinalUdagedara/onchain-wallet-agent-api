from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class TransferCategory(str, Enum):
    external = "external"
    internal = "internal"
    erc20 = "erc20"
    erc721 = "erc721"
    erc1155 = "erc1155"


class TokenTransfer(BaseModel):
    tx_hash: str
    timestamp: datetime | None
    from_address: str
    to_address: str
    category: TransferCategory
    asset: str | None = None
    contract_address: str | None = None
    token_id: str | None = None
    value: float | None = None


class Holding(BaseModel):
    contract_address: str | None = None
    symbol: str | None = None
    balance: float
    is_native: bool = False


class WalletActivity(BaseModel):
    address: str
    native_balance_eth: float
    holdings: list[Holding]
    transfers: list[TokenTransfer]
    fetched_at: datetime
