from typing import Any

import httpx

from app.core.config import settings


class AlchemyClient:
    def __init__(self) -> None:
        self._url = settings.alchemy_rpc_url

    async def _rpc(self, method: str, params: list[Any]) -> Any:
        payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(self._url, json=payload)
            response.raise_for_status()
            body = response.json()
            if "error" in body:
                raise RuntimeError(f"Alchemy RPC error: {body['error']}")
            return body["result"]

    async def get_native_balance_wei(self, address: str) -> int:
        result = await self._rpc("eth_getBalance", [address, "latest"])
        return int(result, 16)

    async def get_token_balances(self, address: str) -> list[dict]:
        result = await self._rpc("alchemy_getTokenBalances", [address, "erc20"])
        return result.get("tokenBalances", [])

    async def get_token_metadata(self, contract_address: str) -> dict:
        return await self._rpc("alchemy_getTokenMetadata", [contract_address])

    async def get_asset_transfers(
        self, address: str, direction: str, max_count: str = "0x64"
    ) -> list[dict]:
        """direction: 'fromAddress' or 'toAddress'"""
        params = [
            {
                direction: address,
                "category": ["external", "internal", "erc20", "erc721", "erc1155"],
                "withMetadata": True,
                "excludeZeroValue": True,
                "maxCount": max_count,
            }
        ]
        result = await self._rpc("alchemy_getAssetTransfers", params)
        return result.get("transfers", [])


alchemy_client = AlchemyClient()
