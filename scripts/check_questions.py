#!/usr/bin/env python3
"""문항 JSON 기계 검사. 사용: check_questions.py 문항.json  (오류가 있으면 종료코드 1)"""
import json
import re
import sys

KNOWN_FIELDS = {"id", "stem", "choices", "answer", "passage", "image", "audio", "grade", "subject", "explanation"}
# "위 글"은 앞에 글자가 없을 때만, "표현·표시" 같은 낱말은 제외
PASSAGE_REF = re.compile(r"(?<![가-힣])(위|아래|다음|제시된)\s?(의\s)?(글(?!자)|그림|표(?![현시정기])|대화|지문|이야기)|다음을 읽")
ORDER_REF = re.compile(r"모두\s?(정답|맞|옳)|위의?\s?(보기\s?)?모두|정답\s?없음|[①②③④⑤]|[1-9]번\s?(과|와|,|보기)|보기\s?[1-9]번|all of the above|none of the above", re.I)


def load(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except OSError as e:
        sys.exit(f"파일을 열 수 없습니다: {path} ({e.strerror})")
    except UnicodeDecodeError:
        sys.exit(f"UTF-8 파일이 아닙니다: {path}")
    except json.JSONDecodeError as e:
        sys.exit(f"JSON 형식 오류: {path} {e.lineno}번째 줄 ({e.msg})")


def length(text):
    return len(re.sub(r"\s", "", str(text)))


def norm(text):
    return re.sub(r"\s+", " ", str(text)).strip()


def question_id(q, n):
    return str(q["id"]) if q.get("id") is not None else f"#{n}"


def leaks(answer, stem):
    core = re.sub(r"[.!?'\"“”‘’]", "", norm(answer)).strip()
    if len(core) < 2:
        return False
    if core.isascii():  # 영문·숫자는 낱말 경계로 비교(cat / category)
        return len(core) >= 3 and re.search(rf"(?<![A-Za-z0-9]){re.escape(core)}(?![A-Za-z0-9])", stem, re.I) is not None
    return length(core) >= 3 and core in stem


def check(items):
    if not isinstance(items, list) or not items:
        return ["전체: 문항 배열(JSON 배열)이 아니거나 비어 있음"], []
    errors, warnings = [], []
    seen_ids, seen_content = set(), {}
    positions, longest, mcq_count, choice_total = {}, 0, 0, 0
    for n, q in enumerate(items, 1):
        if not isinstance(q, dict):
            errors.append(f"#{n} 문항이 객체({{...}})가 아님")
            continue
        qid = question_id(q, n)
        if qid in seen_ids:
            errors.append(f"{qid} id 중복")
        seen_ids.add(qid)
        unknown = sorted(set(q) - KNOWN_FIELDS)
        if unknown:
            warnings.append(f"{qid} 모르는 필드는 검사·풀이에서 빠짐: {', '.join(unknown)}")
        stem = q.get("stem")
        if not isinstance(stem, str) or not stem.strip():
            errors.append(f"{qid} 발문(stem) 없음")
            continue
        choices, answer = q.get("choices"), q.get("answer")
        if choices is not None:
            if not isinstance(choices, list) or len(choices) < 2:
                errors.append(f"{qid} choices는 보기 2개 이상의 배열이어야 함")
                continue
            if any(isinstance(c, bool) or not isinstance(c, (str, int, float)) or not norm(c) for c in choices):
                errors.append(f"{qid} 빈 보기이거나 글자·숫자가 아닌 보기가 있음")
                continue
        key = (norm(stem),) + tuple(json.dumps(q.get(f), ensure_ascii=False, sort_keys=True) for f in ("passage", "image", "audio"))
        key += (tuple(sorted(norm(c) for c in choices or [])),)
        if key in seen_content:
            errors.append(f"{qid} {seen_content[key]}와 내용 중복(보기 순서만 다른 경우 포함)")
        seen_content[key] = qid
        if PASSAGE_REF.search(stem) and not any(q.get(f) for f in ("passage", "image", "audio")) and not re.search(r"[\"“‘'].{15,}[\"”’']|\n", stem):
            warnings.append(f"{qid} 발문이 글·그림을 가리키는데 passage/image가 없음")

        if choices is None:
            if answer is None or isinstance(answer, (bool, list, dict)) or not str(answer).strip():
                errors.append(f"{qid} 단답 정답 없음(글자 또는 숫자여야 함)")
                continue
            if isinstance(answer, int):
                warnings.append(f"{qid} choices 없이 answer가 정수 — 객관식 보기 누락인지 확인")
            if leaks(answer, stem):
                warnings.append(f"{qid} 발문에 정답 문구가 들어 있음")
            continue
        if type(answer) is not int or not 0 <= answer < len(choices):
            errors.append(f"{qid} answer가 보기 번호(0~{len(choices) - 1}, 0부터)가 아님")
            continue

        mcq_count += 1
        choice_total += len(choices)
        positions[answer] = positions.get(answer, 0) + 1
        if any(ORDER_REF.search(str(c)) for c in choices):
            warnings.append(f"{qid} 순서·번호를 가리키는 보기가 있음(블라인드 풀이에서 섞지 않음)")
        right = norm(choices[answer])
        if leaks(right, stem):
            warnings.append(f"{qid} 발문에 정답 문구가 들어 있음: {right[:20]}")
        others = max(length(c) for i, c in enumerate(choices) if i != answer)
        if length(right) > 5 and length(right) > others:
            longest += 1
            if others < 0.8 * length(right):
                warnings.append(f"{qid} 정답이 눈에 띄게 김(가장 긴 오답의 {length(right) / others:.1f}배)")

    if mcq_count >= 8:
        chance = mcq_count / choice_total  # 보기 수에 따른 무작위 기대치
        for pos, count in sorted(positions.items()):
            if count / mcq_count > chance * 1.6:
                warnings.append(f"전체: 정답이 {pos}번(0부터)에 몰림({count}/{mcq_count}, 무작위 기대 약 {chance:.0%})")
        if longest / mcq_count > chance * 1.4:
            warnings.append(f"전체: 정답이 가장 긴 문항이 많음({longest}/{mcq_count}, 무작위 기대 약 {chance:.0%})")
    return errors, warnings


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    items = load(sys.argv[1])
    errors, warnings = check(items)
    print(f"검사 {len(items) if isinstance(items, list) else 0}문항 — 오류 {len(errors)}, 경고 {len(warnings)}")
    for m in errors:
        print("E", m)
    for m in warnings:
        print("W", m)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
