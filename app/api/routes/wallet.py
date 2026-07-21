from fastapi import APIRouter, HTTPException

from app.schemas.wallet import WalletActivity
from app.services.normalizer import build_wallet_activity

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get("/{address}/activity", response_model=WalletActivity)
async def get_wallet_activity(address: str) -> WalletActivity:
    if not address.startswith("0x") or len(address) != 42:
        raise HTTPException(status_code=400, detail="Invalid Ethereum address")
    try:
        return await build_wallet_activity(address)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
