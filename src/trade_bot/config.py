from enum import StrEnum

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Mode(StrEnum):
    DRY_RUN = "dry-run"
    TESTNET = "testnet"
    # LIVE = "live"  # TODO: TBD


class Timeframe(StrEnum):
    TF_1M = "1m"
    TF_3M = "3m"
    TF_5M = "5m"
    TF_15M = "15m"
    TF_30M = "30m"
    TF_1H = "1h"
    TF_2H = "2h"
    TF_4H = "4h"
    TF_6H = "6h"
    TF_12H = "12h"
    TF_1D = "1d"
    TF_1W = "1w"
    TF_1MO = "1M"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    mode: Mode = Mode.DRY_RUN
    bybit_api_key: SecretStr = SecretStr("")
    bybit_api_secret: SecretStr = SecretStr("")

    symbols: list[str]

    timeframe: Timeframe = Timeframe.TF_1H

    @field_validator("symbols")
    @classmethod
    def validate_symbols(cls, value: list[str]) -> list[str]:
        if len(value) == 0:
            raise ValueError(
                "Symbols must have at least one element. For example - BTC/USDT"
            )
        symbols: list[str] = list()
        for el in value:
            el = el.strip().upper()

            if len(el.split("/")) != 2:
                raise ValueError(f"Wrong format for symbol: {el}")

            base, quote = el.split("/")
            base, quote = base.strip(), quote.strip()
            if base == "" or quote == "":
                raise ValueError(f"Wrong format for symbol: {el}")

            if el not in symbols:
                symbols.append(f"{base}/{quote}")
        return symbols

    @model_validator(mode="after")
    def validate_api(self):
        if self.mode != Mode.DRY_RUN and (
            self.bybit_api_key.get_secret_value().strip() == ""
            or self.bybit_api_secret.get_secret_value().strip() == ""
        ):
            raise ValueError(
                f"For {self.mode} config must have BYBIT_API_KEY and BYBIT_API_SECRET"
            )
        return self

    def get_config_string(self) -> str:
        res = (
            f"MODE = {self.mode}\n"
            f"BYBIT_API_KEY = {
                self.bybit_api_key if self.bybit_api_key else 'NO KEY'
            }\n"
            f"BYBIT_API_SECRET = {
                self.bybit_api_secret if self.bybit_api_secret else 'NO SECRET'
            }\n"
            f"SYMBOLS = {','.join(self.symbols)}\n"
            f"TIMEFRAME = {self.timeframe}\n"
        )
        return res


if __name__ == "__main__":
    settings = Settings()
    print(settings.get_config_string())
