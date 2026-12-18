
import pytest
from src.trade_bot import main


def test_main(capsys: pytest.CaptureFixture[str]):
    res = main()
    assert res == None
    assert capsys.readouterr().out == "Hello from trade-bot!\n"
