from unittest.mock import patch
import pytest
from backend.serve import reserve

def test_fixed_port():
    with patch("backend.serve.socket.socket") as factory:
        assert reserve() is factory.return_value
        factory.return_value.bind.assert_called_once_with(("127.0.0.1", 8001))

def test_busy_port_does_not_switch():
    with patch("backend.serve.socket.socket") as factory:
        listener = factory.return_value
        listener.bind.side_effect = OSError("address in use")
        with pytest.raises(SystemExit, match="8001"):
            reserve()
        listener.bind.assert_called_once_with(("127.0.0.1", 8001))
        listener.close.assert_called_once()
