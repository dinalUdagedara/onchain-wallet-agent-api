import asyncio
from datetime import datetime, timezone

from app.schemas.wallet import Holding, TokenTransfer, TransferCategory, WalletActivity
from app.services.alchemy_client import alchemy_client

WEI_PER_ETH = 10**18


def _parse_timestamp(raw: dict) -> datetime | None:
    metadata = raw.get("metadata") or {}
    block_timestamp = metadata.get("blockTimestamp")
    if not block_timestamp:
        return None
    return datetime.fromisoformat(block_timestamp.replace("Z", "+00:00"))


def _normalize_token_id(raw: dict) -> str | None:
    raw_token_id = raw.get("tokenId") or raw.get("erc721TokenId")
    if not raw_token_id:
        return None
    return str(int(raw_token_id, 16))


def _normalize_transfer(raw: dict) -> TokenTransfer:
    return TokenTransfer(
        tx_hash=raw["hash"],
        timestamp=_parse_timestamp(raw),
        from_address=raw["from"],
        to_address=raw["to"] or "",
        category=TransferCategory(raw["category"]),
        asset=raw.get("asset"),
        contract_address=(raw.get("rawContract") or {}).get("address"),
        token_id=_normalize_token_id(raw),
        value=raw.get("value"),
    )


async def _normalize_holdings(address: str) -> list[Holding]:
    raw_balances = await alchemy_client.get_token_balances(address)
    non_zero = [b for b in raw_balances if int(b["tokenBalance"], 16) > 0]

    async def to_holding(balance: dict) -> Holding:
        contract_address = balance["contractAddress"]
        metadata = await alchemy_client.get_token_metadata(contract_address)
        decimals = metadata.get("decimals") or 18
        raw_balance = int(balance["tokenBalance"], 16)
        return Holding(
            contract_address=contract_address,
            symbol=metadata.get("symbol"),
            balance=raw_balance / (10**decimals),
            is_native=False,
        )

    return await asyncio.gather(*(to_holding(b) for b in non_zero))


async def build_wallet_activity(address: str) -> WalletActivity:
    balance_wei, sent_raw, received_raw, holdings = await asyncio.gather(
        alchemy_client.get_native_balance_wei(address),
        alchemy_client.get_asset_transfers(address, "fromAddress"),
        alchemy_client.get_asset_transfers(address, "toAddress"),
        _normalize_holdings(address),
    )

    transfers_by_hash: dict[str, TokenTransfer] = {}
    for raw in [*sent_raw, *received_raw]:
        transfer = _normalize_transfer(raw)
        transfers_by_hash[f"{transfer.tx_hash}:{transfer.token_id}:{transfer.asset}"] = transfer

    transfers = sorted(
        transfers_by_hash.values(),
        key=lambda t: t.timestamp or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )

    return WalletActivity(
        address=address,
        native_balance_eth=balance_wei / WEI_PER_ETH,
        holdings=[Holding(balance=balance_wei / WEI_PER_ETH, is_native=True), *holdings],
        transfers=transfers,
        fetched_at=datetime.now(timezone.utc),
    )
