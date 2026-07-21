from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    alchemy_api_key: str
    alchemy_network: str = "eth-mainnet"
    environment: str = "development"

    openai_api_key: str
    openai_model: str = "gpt-4o-mini"

    @property
    def alchemy_rpc_url(self) -> str:
        return f"https://{self.alchemy_network}.g.alchemy.com/v2/{self.alchemy_api_key}"


settings = Settings()
