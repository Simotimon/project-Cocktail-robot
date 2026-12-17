"""소프트웨어 구조서(docs/software.md) 모듈 표와 src/ 파일이 같은지 본다.

표의 '파일 · 함수' 칸(예: safety.py · Watchdog.ok(now, last_cmd, tracking_err, phase_s))을 읽어
- 표의 함수가 파일에 있고 인자 이름 · 순서가 같은지
- 파일에 표에 없는 공개 함수가 없는지(표의 함수 수 = 파일 속 함수 수)
- 모든 파일이 오류 없이 import 되는지
를 확인한다. 함수 내용(10일차)은 보지 않는다.
"""

import importlib
import inspect
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROW = re.compile(r"^\| [^|]+ \| (\w+)\.py · ([\w.]+)\(([^)]*)\) \|", re.M)


def table() -> dict[str, dict[str, list[str]]]:
    """{모듈: {함수 이름: [인자]}}. 클래스 생성자는 'Fsm', 메서드는 'Watchdog.ok'."""
    text = (ROOT / "docs" / "software.md").read_text(encoding="utf-8")
    found: dict[str, dict[str, list[str]]] = {}
    for module, func, args in ROW.findall(text):
        found.setdefault(module, {})[func] = [a.strip() for a in args.split(",") if a.strip()]
    return found


def public(module) -> dict[str, list[str]]:
    """파일 속 공개 함수 · 클래스 · 메서드와 인자(self 뺌)."""
    found = {}
    for name, obj in vars(module).items():
        if name.startswith("_") or getattr(obj, "__module__", None) != module.__name__:
            continue
        if inspect.isfunction(obj):
            found[name] = list(inspect.signature(obj).parameters)
        elif inspect.isclass(obj):
            for meth, fn in vars(obj).items():
                if inspect.isfunction(fn) and (meth == "__init__" or not meth.startswith("_")):
                    args = list(inspect.signature(fn).parameters)[1:]
                    found[name if meth == "__init__" else f"{name}.{meth}"] = args
    return found


def test_table_has_all_modules():
    assert len(table()) == 13
    assert sum(len(f) for f in table().values()) == 26


def test_src_matches_table():
    for module_name, funcs in table().items():
        module = importlib.import_module(module_name)
        assert public(module) == funcs, f"{module_name}.py 가 표와 다르다"


def test_every_src_file_is_in_table():
    files = {p.stem for p in (ROOT / "src").glob("*.py")} - {"messages"}
    assert files == set(table())
