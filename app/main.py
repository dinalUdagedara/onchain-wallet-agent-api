from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.wallet import router as wallet_router

app = FastAPI(title="On-Chain Wallet Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(wallet_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
