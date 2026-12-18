import pytest

from trade_bot import main


def test_main(capsys: pytest.CaptureFixture[str]):
    res = main()
    assert res is None
    assert capsys.readouterr().out == "Hello from trade-bot!\n"
