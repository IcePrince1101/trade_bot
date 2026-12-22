import secrets

import pytest
from pydantic import ValidationError

from trade_bot.config import Mode, Settings, Timeframe


@pytest.fixture(autouse=True)
def clear_env(monkeypatch):
    for name in [
        "MODE",
        "BYBIT_API_KEY",
        "BYBIT_API_SECRET",
        "SYMBOLS",
        "TIMEFRAME",
    ]:
        monkeypatch.delenv(name, raising=False)


@pytest.mark.parametrize(
    "mode, tf, exp_mode, exp_tf",
    [
        # modes
        ("testnet", "1h", Mode.TESTNET, Timeframe.TF_1H),
        ("dry-run", "1h", Mode.DRY_RUN, Timeframe.TF_1H),
        # timeframes
        ("testnet", "1m", Mode.TESTNET, Timeframe.TF_1M),
        ("testnet", "3m", Mode.TESTNET, Timeframe.TF_3M),
        ("testnet", "5m", Mode.TESTNET, Timeframe.TF_5M),
        ("testnet", "15m", Mode.TESTNET, Timeframe.TF_15M),
        ("testnet", "30m", Mode.TESTNET, Timeframe.TF_30M),
        ("testnet", "2h", Mode.TESTNET, Timeframe.TF_2H),
        ("testnet", "4h", Mode.TESTNET, Timeframe.TF_4H),
        ("testnet", "6h", Mode.TESTNET, Timeframe.TF_6H),
        ("testnet", "12h", Mode.TESTNET, Timeframe.TF_12H),
        ("testnet", "1d", Mode.TESTNET, Timeframe.TF_1D),
        ("testnet", "1w", Mode.TESTNET, Timeframe.TF_1W),
        ("testnet", "1M", Mode.TESTNET, Timeframe.TF_1MO),
    ],
)
def test_load_from_env_file(tmp_path, mode, tf, exp_mode, exp_tf):
    bybit_api_key = secrets.token_hex(32)
    bybit_api_secret = secrets.token_hex(32)

    env_file = tmp_path / ".env"
    env_file.write_text(
        (
            f"MODE={mode}\n"
            f"BYBIT_API_KEY={bybit_api_key}\n"
            f"BYBIT_API_SECRET={bybit_api_secret}\n"
            'SYMBOLS=["BTC/USDT"]\n'
            f"TIMEFRAME={tf}\n"
        ),
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)
    assert settings.mode == exp_mode
    assert settings.bybit_api_key.get_secret_value() == bybit_api_key
    assert settings.bybit_api_secret.get_secret_value() == bybit_api_secret
    assert settings.symbols == ["BTC/USDT"]
    assert settings.timeframe == exp_tf


def test_mask_secrets(tmp_path):
    bybit_api_key = secrets.token_hex(32)
    bybit_api_secret = secrets.token_hex(32)

    env_file = tmp_path / ".env"
    env_file.write_text(
        (
            f"MODE=testnet\n"
            f"BYBIT_API_KEY={bybit_api_key}\n"
            f"BYBIT_API_SECRET={bybit_api_secret}\n"
            'SYMBOLS=["BTC/USDT"]\n'
            f"TIMEFRAME=1h\n"
        ),
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert bybit_api_key not in settings.get_config_string()
    assert bybit_api_secret not in settings.get_config_string()

    assert "**********" in settings.get_config_string()


def test_load_from_set_env(tmp_path, monkeypatch):
    bybit_api_key = secrets.token_hex(32)
    bybit_api_secret = secrets.token_hex(32)

    monkeypatch.setenv("MODE", Mode.TESTNET.value)
    monkeypatch.setenv("BYBIT_API_KEY", bybit_api_key)
    monkeypatch.setenv("BYBIT_API_SECRET", bybit_api_secret)

    env_file = tmp_path / ".env"
    env_file.write_text(
        (
            "MODE=dry-run\n"
            "BYBIT_API_KEY=\n"
            "BYBIT_API_SECRET=\n"
            'SYMBOLS=["BTC/USDT"]\n'
            "TIMEFRAME=1h\n"
        ),
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    # firstly load from environment variable
    assert settings.mode != Mode.DRY_RUN
    assert settings.mode == Mode.TESTNET

    assert settings.bybit_api_key.get_secret_value() == bybit_api_key
    assert settings.bybit_api_secret.get_secret_value() == bybit_api_secret
    assert settings.symbols == ["BTC/USDT"]
    assert settings.timeframe == Timeframe.TF_1H


@pytest.mark.parametrize(
    "mode, bybit_api_key, bybit_api_secret, symbols, tf",
    [
        (
            Mode.TESTNET,
            secrets.token_hex(32),
            "                   ",
            '["BTC/USDT"]',
            Timeframe.TF_1H,
        ),  # No BYBIT_API_SECRET with testnet mode
        (
            Mode.TESTNET,
            "                   ",
            secrets.token_hex(32),
            '["BTC/USDT"]',
            Timeframe.TF_1H,
        ),  # No BYBIT_API_KEY with testnet mode
        (
            "wrong-mode",
            secrets.token_hex(32),
            secrets.token_hex(32),
            '["BTC/USDT"]',
            Timeframe.TF_1H,
        ),  #  Wrong mode
        (
            Mode.TESTNET,
            secrets.token_hex(32),
            secrets.token_hex(32),
            '["BTC/"]',
            Timeframe.TF_1H,
        ),  #  Wrong symbols - no quote
        (
            Mode.TESTNET,
            secrets.token_hex(32),
            secrets.token_hex(32),
            "[]",
            Timeframe.TF_1H,
        ),  #  Wrong symbols - empty list
        (
            Mode.TESTNET,
            secrets.token_hex(32),
            secrets.token_hex(32),
            '["/USDT"]',
            Timeframe.TF_1H,
        ),  #  Wrong symbols - no base
        (
            Mode.TESTNET,
            secrets.token_hex(32),
            secrets.token_hex(32),
            '["BTCUSDT"]',
            Timeframe.TF_1H,
        ),  #  Wrong symbols - without "/"
        (
            Mode.TESTNET,
            secrets.token_hex(32),
            secrets.token_hex(32),
            '[" / "]',
            Timeframe.TF_1H,
        ),  #  Wrong symbols - spaces
        (
            Mode.TESTNET,
            secrets.token_hex(32),
            secrets.token_hex(32),
            '["BTC/USDT"]',
            "7h",
        ),  #  Wrong timeframe
    ],
)
def test_raises_validation_errors(
    tmp_path, mode, bybit_api_key, bybit_api_secret, symbols, tf
):
    env_file = tmp_path / ".env"
    env_file.write_text(
        (
            f"MODE={mode}\n"
            f"BYBIT_API_KEY={bybit_api_key}\n"
            f"BYBIT_API_SECRET={bybit_api_secret}\n"
            "SYMBOLS=" + symbols + "\n"
            f"TIMEFRAME={tf}\n"
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValidationError):
        _ = Settings(_env_file=env_file)


def test_dry_run_mode_no_keys(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        (
            f"MODE={Mode.DRY_RUN}\n"
            "BYBIT_API_KEY=\n"
            "BYBIT_API_SECRET=\n"
            'SYMBOLS=["BTC/USDT"]\n'
            f"TIMEFRAME={Timeframe.TF_1H}\n"
        ),
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert "NO KEY" in settings.get_config_string()
    assert "NO SECRET" in settings.get_config_string()
