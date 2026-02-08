from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from pcm.models import HookFile, ResolvedHook, SourceLevel


class TestSourceLevel:
    def test_values(self) -> None:
        assert SourceLevel.CENTRAL.value == "central"
        assert SourceLevel.PROJECT.value == "project"
        assert SourceLevel.LOCAL.value == "local"

    def test_priority_rank_ordering(self) -> None:
        assert SourceLevel.CENTRAL.priority_rank < SourceLevel.PROJECT.priority_rank
        assert SourceLevel.PROJECT.priority_rank < SourceLevel.LOCAL.priority_rank


class TestHookFile:
    def test_creation(self) -> None:
        hf = HookFile(
            path=Path("/tmp/050_ruff.yaml"),
            source=SourceLevel.PROJECT,
            priority=50,
            name="050_ruff",
            is_disable=False,
            content="repos:\n- repo: x\n",
        )
        assert hf.priority == 50
        assert hf.name == "050_ruff"
        assert not hf.is_disable

    def test_frozen(self) -> None:
        hf = HookFile(
            path=Path("/tmp/050_ruff.yaml"),
            source=SourceLevel.PROJECT,
            priority=50,
            name="050_ruff",
            is_disable=False,
            content="",
        )
        with pytest.raises(FrozenInstanceError):
            hf.priority = 99  # type: ignore[misc]

    def test_disable_file(self) -> None:
        hf = HookFile(
            path=Path("/tmp/050_ruff.DISABLE"),
            source=SourceLevel.LOCAL,
            priority=50,
            name="050_ruff",
            is_disable=True,
            content="",
        )
        assert hf.is_disable
        assert hf.content == ""


class TestResolvedHook:
    def test_creation(self) -> None:
        rh = ResolvedHook(
            name="050_ruff",
            priority=50,
            source=SourceLevel.PROJECT,
            filename="050_ruff.yaml",
            yaml_content="repos:\n- repo: x\n",
            disabled=False,
            also_in=["central"],
        )
        assert rh.priority == 50
        assert not rh.disabled
        assert rh.also_in == ["central"]

    def test_frozen(self) -> None:
        rh = ResolvedHook(
            name="050_ruff",
            priority=50,
            source=SourceLevel.PROJECT,
            filename="050_ruff.yaml",
            yaml_content="",
            disabled=False,
            also_in=[],
        )
        with pytest.raises(FrozenInstanceError):
            rh.disabled = True  # type: ignore[misc]
