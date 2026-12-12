"""开发文档里从源码派生出来的数字，必须在源码变化时同步失效。

`docs/{zh-cn,en-us}/develop/` 里有一批评测「项目现状」的数字（命令模块数、注册动作数、
运行时依赖数、工作流清单……）。它们没有编译期约束，过去只能靠人肉发现漂移。这里把每个
数字重新从源码算一遍再和文档字符串比对，改源码忘了改文档时 CI 直接红。
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]

MOD_RE = re.compile(r"^\s*(?:pub\s+)?mod\s+\w+\s*;", re.MULTILINE)
AGENT_ACTION_RE = re.compile(r'@agent_action\(\s*"([^"]+)"')

DOC_COMMANDS_ZH = "docs/zh-cn/develop/architecture.md"
DOC_COMMANDS_EN = "docs/en-us/develop/architecture.md"
DOC_STRUCTURE_ZH = "docs/zh-cn/develop/README.md"
DOC_STRUCTURE_EN = "docs/en-us/develop/README.md"
DOC_BUILD_ZH = "docs/zh-cn/develop/build.md"
DOC_BUILD_EN = "docs/en-us/develop/build.md"
DOC_CI_ZH = "docs/zh-cn/develop/testing-and-ci.md"
DOC_CI_EN = "docs/en-us/develop/testing-and-ci.md"


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _command_module_count() -> int:
    return len(MOD_RE.findall(_read("client/src-tauri/src/commands/mod.rs")))


def _pipeline_json_count() -> int:
    return len(sorted((ROOT / "resource" / "pipeline").glob("*.json")))


def _runtime_dependency_count() -> int:
    with (ROOT / "pyproject.toml").open("rb") as handle:
        data = tomllib.load(handle)
    return len(data["project"]["dependencies"])


def _interface_import_count() -> int:
    with (ROOT / "interface.json").open(encoding="utf-8") as handle:
        data = json.load(handle)
    return len(data["import"])


def _registered_action_count() -> int:
    names: set[str] = set()
    for path in sorted((ROOT / "src" / "maapetit" / "agent").rglob("*.py")):
        names.update(AGENT_ACTION_RE.findall(path.read_text(encoding="utf-8")))
    return len(names)


def _imported_action_module_count() -> int:
    text = _read("src/maapetit/agent/main.py")
    return len(re.findall(r"^import maapetit\.agent\.action\.\w+$", text, re.MULTILINE))


def _workflow_names() -> list[str]:
    return sorted(path.name for path in (ROOT / ".github" / "workflows").glob("*.yml"))


class DerivedNumberTestCase(unittest.TestCase):
    """每个用例对应文档里的一类数字。"""

    def assertContains(self, rel: str, needle: str) -> None:
        self.assertIn(needle, _read(rel), f"{rel} 缺少与源码一致的 `{needle}`")

    def test_command_module_count(self) -> None:
        count = _command_module_count()
        self.assertContains(DOC_COMMANDS_ZH, f"commands/ ({count} 个命令模块)")
        self.assertContains(DOC_COMMANDS_ZH, f"`commands/`（{count} 个子模块")
        self.assertContains(DOC_COMMANDS_EN, f"commands/* ({count} modules)")
        self.assertContains(DOC_COMMANDS_EN, f"`src/commands/` ({count} modules")

    def test_registered_action_count(self) -> None:
        count = _registered_action_count()
        self.assertGreater(count, 0)
        self.assertContains(DOC_COMMANDS_ZH, f"({count} 项注册动作)")

    def test_imported_action_module_count(self) -> None:
        count = _imported_action_module_count()
        self.assertContains(DOC_COMMANDS_EN, f"imports all {count} action modules")

    def test_pipeline_json_count(self) -> None:
        count = _pipeline_json_count()
        self.assertContains(DOC_STRUCTURE_ZH, f"（{count} 个 JSON 文件）")

    def test_runtime_dependency_count(self) -> None:
        count = _runtime_dependency_count()
        self.assertContains(DOC_BUILD_ZH, f"仅包含 {count} 个运行时依赖")
        self.assertContains(DOC_STRUCTURE_ZH, f"{count} 个锁定包")
        self.assertContains(DOC_BUILD_EN, f"({count} runtime packages")
        self.assertContains(DOC_STRUCTURE_EN, f"{count} pinned packages")

    def test_interface_import_count(self) -> None:
        count = _interface_import_count()
        self.assertContains(DOC_COMMANDS_EN, f"its {count} imported JSON fragments")

    def test_workflow_table_lists_every_workflow(self) -> None:
        zh = _read(DOC_CI_ZH)
        en = _read(DOC_CI_EN)
        for name in _workflow_names():
            self.assertIn(f"`{name}`", zh, f"{DOC_CI_ZH} 的工作流表缺少 `{name}`")
            self.assertIn(f"`{name}`", en, f"{DOC_CI_EN} 的工作流表缺少 `{name}`")


if __name__ == "__main__":
    unittest.main()
