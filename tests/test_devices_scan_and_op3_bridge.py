"""Regression tests for missing Table import in scan and op3_bridge fallback."""
from __future__ import annotations

import builtins
import importlib
import sys

import pytest
from click.testing import CliRunner

from redeploy.cli.commands import devices as devices_cmd
from redeploy.discovery import DiscoveredHost


def test_scan_command_renders_table_without_name_error(monkeypatch: pytest.MonkeyPatch) -> None:
    host = DiscoveredHost(
        ip="192.0.2.10",
        hostname="kiosk-1",
        mac="aa:bb:cc:dd:ee:ff",
        ssh_ok=True,
        ssh_user="pi",
        is_raspberry_pi=True,
        source="arp",
    )
    monkeypatch.setattr("redeploy.discovery.discover", lambda **kwargs: [host])

    runner = CliRunner()
    result = runner.invoke(devices_cmd.scan, ["--no-save"])

    assert result.exit_code == 0, result.output
    assert "192.0.2.10" in result.output
    assert "kiosk-1" in result.output


def test_op3_bridge_fallback_require_op3_raises_runtime_error_not_name_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_import = builtins.__import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "opstree.integrations":
            raise ImportError("opstree not installed")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    sys.modules.pop("redeploy.integrations.op3_bridge", None)
    try:
        mod = importlib.import_module("redeploy.integrations.op3_bridge")
        with pytest.raises(RuntimeError, match="requires opstree") as exc_info:
            mod.require_op3("SSH context")
        assert isinstance(exc_info.value.__cause__, ImportError)
    finally:
        sys.modules.pop("redeploy.integrations.op3_bridge", None)
