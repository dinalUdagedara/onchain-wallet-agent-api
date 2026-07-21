from dataclasses import dataclass

from pydantic_ai import Agent, RunContext
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from app.core.config import settings
from app.schemas.wallet import Holding, TokenTransfer, WalletActivity


@dataclass
class WalletDeps:
    activity: WalletActivity


SYSTEM_PROMPT = """
You are an on-chain wallet analyst. You answer questions about a single Ethereum
wallet using only the tools provided — never invent transactions, balances, or
token symbols.

Guidelines:
- Always call a tool before answering; don't guess from memory.
- For "how many" style questions, use count_transfers instead of listing everything.
- Every transfer has a from_address and to_address. To tell whether the wallet
  *received* something (bought, acquired) versus *sent* it (sold, transferred
  away), always use the direction filter ("incoming" or "outgoing") rather than
  inspecting from/to yourself. Never call a transfer "acquired" or "bought"
  unless it was incoming, and never call it "sent" or "sold" unless outgoing.
- When you cite a transaction, include its tx_hash (first 10 characters is fine)
  and the asset/value involved.
- Transfer history is capped at roughly the 200 most recent transfers per wallet —
  say so if the question implies full historical activity on a very active wallet.
- If the wallet has no matching holdings/transfers, say so plainly instead of
  padding the answer.
- Never use LaTeX or markdown math notation (no \\(...\\), \\times, ^{...}, etc.).
  Write numbers in plain text, using compact suffixes for very large ones
  (e.g. "1.16e59" or "1.16 x 10^59" as plain characters, not LaTeX).
"""

_model = OpenAIChatModel(
    settings.openai_model,
    provider=OpenAIProvider(api_key=settings.openai_api_key),
)

wallet_agent = Agent(
    _model,
    deps_type=WalletDeps,
    system_prompt=SYSTEM_PROMPT,
)


@wallet_agent.tool
def get_native_balance(ctx: RunContext[WalletDeps]) -> float:
    """Return the wallet's native ETH balance."""
    return ctx.deps.activity.native_balance_eth


@wallet_agent.tool
def list_holdings(ctx: RunContext[WalletDeps]) -> list[Holding]:
    """List all current token holdings (including native ETH) for the wallet."""
    return ctx.deps.activity.holdings


def _filter_transfers(
    ctx: RunContext[WalletDeps],
    category: str | None,
    asset: str | None,
    direction: str | None,
) -> list[TokenTransfer]:
    transfers = ctx.deps.activity.transfers
    if category:
        transfers = [t for t in transfers if t.category == category]
    if asset:
        transfers = [t for t in transfers if (t.asset or "").lower() == asset.lower()]
    if direction:
        wallet = ctx.deps.activity.address.lower()
        if direction == "incoming":
            transfers = [t for t in transfers if t.to_address.lower() == wallet]
        elif direction == "outgoing":
            transfers = [t for t in transfers if t.from_address.lower() == wallet]
    return transfers


@wallet_agent.tool
def search_transfers(
    ctx: RunContext[WalletDeps],
    category: str | None = None,
    asset: str | None = None,
    direction: str | None = None,
    limit: int = 20,
) -> list[TokenTransfer]:
    """Search the wallet's transfer history, most recent first.

    category: one of external, internal, erc20, erc721, erc1155 (omit for all)
    asset: filter by token symbol, e.g. "USDC" (omit for all)
    direction: "incoming" (wallet received it) or "outgoing" (wallet sent it),
      omit for both
    limit: max transfers to return (capped at 50)
    """
    transfers = _filter_transfers(ctx, category, asset, direction)
    return transfers[: min(limit, 50)]


@wallet_agent.tool
def count_transfers(
    ctx: RunContext[WalletDeps],
    category: str | None = None,
    asset: str | None = None,
    direction: str | None = None,
) -> int:
    """Count transfers matching the given filters without returning them all.

    direction: "incoming" (wallet received it) or "outgoing" (wallet sent it),
      omit for both
    """
    return len(_filter_transfers(ctx, category, asset, direction))


async def ask_about_wallet(activity: WalletActivity, question: str) -> str:
    result = await wallet_agent.run(question, deps=WalletDeps(activity=activity))
    return result.output
