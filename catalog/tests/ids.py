"""기능 ID · 테스트 ID가 매핑과 테스트 주석에서 서로 맞는지 보는 도구(교정 2 · 3).

ID 규칙은 CLAUDE.md 「이름 규칙」, 매핑은 notes/FEATURE_MAP.md다. 다음 세 가지를 잡는다.
  - ID 형식이 틀리거나 겹치는 곳
  - 매핑이 가리키는 테스트가 tests 폴더에 없거나, 테스트 주석의 ID가 매핑과 다른 곳
  - 체크리스트(notes/keep-N.md)의 기능 ID가 매핑에 없는 곳
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다. 주석에 ID가 없는 테스트(ID 규칙이 생기기 전에 만든 테스트)는 주석 비교를 건너뛴다.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP_FILE = ROOT / "notes" / "FEATURE_MAP.md"
KEEP_FILES = sorted((ROOT / "notes").glob("keep-*.md"))
TEST_DIRS = (ROOT / "catalog" / "tests", ROOT / "reservations" / "tests")

DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
FEATURE_ID = re.compile(rf"^F-({DOMAINS})-(\d{{3}})$")
TEST_ID = re.compile(rf"^T-({DOMAINS})-(\d{{3}})-(FUNC|REG|INT|PERF)-(\d{{3}})$")
FEATURE_ANY = re.compile(r"F-[A-Z]+-\d+")
TEST_ANY = re.compile(r"T-[A-Z]+-\d+-[A-Z]+-\d+")
TEST_ENTRY = re.compile(r"`(T-[^`]+)`\s*→\s*`(test_\w+)`")
TEST_DEF = re.compile(r"\s+def (test_\w+)\(")


def read_map():
    """매핑의 기능 행을 읽는다. 행마다 기능 ID · 기능 · 테스트(ID, 이름) 목록을 돌려준다."""
    rows = []
    for line in MAP_FILE.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| F-"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        test_cell = cells[3] if len(cells) > 3 else ""
        rows.append({"feature_id": cells[0], "name": cells[1], "tests": TEST_ENTRY.findall(test_cell)})
    return rows


def read_tests():
    """tests 폴더의 테스트 함수마다 (파일 이름, 바로 위 주석)을 모은다."""
    found = {}
    for folder in TEST_DIRS:
        for path in sorted(folder.glob("test_*.py")):
            lines = path.read_text(encoding="utf-8").splitlines()
            for index, line in enumerate(lines):
                match = TEST_DEF.match(line)
                if not match:
                    continue
                above = lines[index - 1].strip() if index else ""
                comment = above if above.startswith("#") else ""
                found.setdefault(match.group(1), []).append((path.name, comment))
    return found


def problems(domains):
    """주어진 업무 영역(DOMAIN)의 기능 행에서 어긋난 곳을 글로 모아 돌려준다. 없으면 빈 목록이다."""
    found = []
    rows = read_map()
    tests = read_tests()
    seen_features = set()
    seen_tests = set()
    for row in rows:
        feature_id = row["feature_id"]
        match = FEATURE_ID.match(feature_id)
        if not match:
            found.append(f"기능 ID 형식이 틀리다: {feature_id}")
            continue
        if feature_id in seen_features:
            found.append(f"기능 ID가 겹친다: {feature_id}")
        seen_features.add(feature_id)
        if match.group(1) not in domains:
            continue
        for test_id, name in row["tests"]:
            test_match = TEST_ID.match(test_id)
            if not test_match:
                found.append(f"테스트 ID 형식이 틀리다: {test_id}")
                continue
            if test_id in seen_tests:
                found.append(f"테스트 ID가 겹친다: {test_id}")
            seen_tests.add(test_id)
            if test_match.group(1, 2) != match.group(1, 2):
                found.append(f"{test_id}의 앞부분이 기능 ID {feature_id}와 다르다")
            entries = tests.get(name)
            if not entries:
                found.append(f"{test_id}가 가리키는 테스트 {name}이 tests 폴더에 없다")
                continue
            if len(entries) > 1:
                found.append(f"테스트 이름 {name}이 파일 여럿에 있다: {', '.join(file for file, _ in entries)}")
                continue
            comment = entries[0][1]
            ids_in_comment = TEST_ANY.findall(comment)
            if ids_in_comment and test_id not in ids_in_comment:
                found.append(f"{name} 주석의 테스트 ID {ids_in_comment}가 매핑의 {test_id}와 다르다")
            features_in_comment = FEATURE_ANY.findall(comment)
            if features_in_comment and feature_id not in features_in_comment:
                found.append(f"{name} 주석의 기능 ID {features_in_comment}가 매핑의 {feature_id}와 다르다")
    mapped_tests = {test_id for row in rows for test_id, _ in row["tests"]}
    for name, entries in tests.items():
        for file, comment in entries:
            for test_id in TEST_ANY.findall(comment):
                test_match = TEST_ID.match(test_id)
                if test_match and test_match.group(1) in domains and test_id not in mapped_tests:
                    found.append(f"{file}의 {name} 주석에 있는 {test_id}가 매핑에 없다")
    return found


def checklist_problems(domains):
    """체크리스트(notes/keep-N.md)의 기능 ID가 형식에 맞고 매핑에 있는지 본다."""
    known = {row["feature_id"] for row in read_map()}
    found = []
    for path in KEEP_FILES:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for feature_id in FEATURE_ANY.findall(line):
                match = FEATURE_ID.match(feature_id)
                if not match:
                    found.append(f"{path.name}:{number}의 기능 ID 형식이 틀리다: {feature_id}")
                elif match.group(1) in domains and feature_id not in known:
                    found.append(f"{path.name}:{number}의 {feature_id}가 매핑에 없다")
    return found
