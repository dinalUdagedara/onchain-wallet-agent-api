from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.schemas.wallet import WalletActivity
from app.services.agent import ask_about_wallet
from app.services.normalizer import build_wallet_activity

router = APIRouter(prefix="/wallet", tags=["wallet"])


def _validate_address(address: str) -> None:
    if not address.startswith("0x") or len(address) != 42:
        raise HTTPException(status_code=400, detail="Invalid Ethereum address")


@router.get("/{address}/activity", response_model=WalletActivity)
async def get_wallet_activity(address: str) -> WalletActivity:
    _validate_address(address)
    try:
        return await build_wallet_activity(address)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


@router.post("/{address}/ask", response_model=AskResponse)
async def ask_wallet(address: str, body: AskRequest) -> AskResponse:
    _validate_address(address)
    try:
        activity = await build_wallet_activity(address)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    answer = await ask_about_wallet(activity, body.question)
    return AskResponse(answer=answer)
