#!/usr/bin/env python3
"""블라인드 풀이 도구.
  blind.py make 문항.json 풀이용.json 채점표.json [seed]   보기를 섞고 정답을 뺀다
  blind.py score 답안.json 채점표.json                      답안 채점
"""
import json
import os
import random
import re
import sys

sys.dont_write_bytecode = True  # 스킬 폴더에 캐시를 남기지 않는다
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I 실행에서도 옆 파일을 읽는다
from check_questions import ORDER_REF, check, load, question_id  # noqa: E402


def save(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "x", encoding="utf-8") as f:  # "x": 있는 파일은 덮어쓰지 않는다
        json.dump(data, f, ensure_ascii=False, indent=2)


def make(src, blind_path, key_path, seed="1"):
    paths = [os.path.realpath(p) for p in (src, blind_path, key_path)]
    if len(set(paths)) != 3:
        sys.exit("원본·풀이용·채점표는 서로 다른 파일이어야 합니다.")
    for p in paths[1:]:
        if os.path.exists(p):
            sys.exit(f"이미 있는 파일은 덮어쓰지 않습니다: {p}")
    blind_dir, key_dir = os.path.dirname(paths[1]), os.path.dirname(paths[2])
    try:
        nested = os.path.commonpath([blind_dir, key_dir]) in (blind_dir, key_dir)
    except ValueError:  # Windows에서 드라이브가 다르면 서로 다른 폴더
        nested = False
    if nested:
        sys.exit("채점표는 풀이용 파일과 별개의 폴더에 두세요(같은 폴더, 그 상위·하위 폴더는 안 됩니다).")
    items = load(src)
    errors, _ = check(items)
    if errors:
        sys.exit("먼저 check_questions.py의 오류를 고치세요:\n" + "\n".join(errors))
    rng = random.Random(seed)
    blind, key = [], {}
    for n, q in enumerate(items, 1):
        qid = question_id(q, n)
        # 풀이에 필요한 필드만 옮긴다(해설 등으로 정답이 새지 않게).
        item = {"id": qid, **{k: q[k] for k in ("stem", "passage", "image", "audio") if k in q}}
        choices = q.get("choices")
        if choices is not None:
            order = list(range(len(choices)))
            if not any(ORDER_REF.search(str(c)) for c in choices):
                rng.shuffle(order)
            item["choices"] = [choices[i] for i in order]
            key[qid] = order.index(q["answer"])
        else:
            key[qid] = str(q["answer"])
        blind.append(item)
    try:
        save(key_path, key)  # 채점표부터: 실패해도 풀이용 파일만 남지 않게
        save(blind_path, blind)
    except OSError as e:
        sys.exit(f"파일을 저장할 수 없습니다: {e.filename} ({e.strerror})")
    print(f"{len(blind)}문항: {blind_path} (풀이용), {key_path} (채점표, 풀이 담당에게 주지 않음)")


def short(text):
    # 숫자 사이의 공백은 남긴다(대분수 "1 2/3"과 "12/3"은 다른 답)
    return re.sub(r"(?<!\d)\s+|\s+(?!\d)", "", str(text).strip()).casefold()


def score(answers_path, key_path):
    key, answers = load(key_path), load(answers_path)
    if not isinstance(key, dict):
        sys.exit("채점표 형식이 아닙니다(make가 만든 파일을 주세요).")
    if not isinstance(answers, list) or not all(isinstance(a, dict) and a.get("id") is not None for a in answers):
        sys.exit('답안은 [{"id": "...", "pick": 0, ...}] 형식의 배열이어야 합니다.')
    picks, report, reasons = {}, [], {}
    for a in answers:
        qid = str(a["id"])
        if qid in picks:
            report.append(f"{qid} 답안이 두 번 있음")
        if qid not in key:
            report.append(f"{qid} 채점표에 없는 id")
        picks[qid] = a
    for qid, right in key.items():
        a = picks.get(qid)
        if a is None:
            report.append(f"{qid} 답 없음")
            continue
        pick = a.get("pick")
        if isinstance(right, int):
            if isinstance(pick, str) and pick.strip().isdecimal():
                pick = int(pick)
            same = type(pick) is int and pick == right
            why = a.get("why_wrong")
            if not isinstance(why, dict) or not why or not all(str(v).strip() for v in why.values()):
                report.append(f"{qid} 오답 이유(why_wrong) 없음")
            else:
                for v in why.values():
                    reasons.setdefault(short(v), set()).add(qid)
        else:
            same = pick is not None and short(pick) == short(right)
        if not same:
            report.append(f"{qid} 불일치: 풀이 {pick!r} / 채점표 {right!r}")
        if a.get("note"):
            report.append(f"{qid} 메모: {a['note']}")
    for text, ids in reasons.items():
        if len(ids) >= 3:
            report.append(f"같은 오답 이유가 {len(ids)}문항에 반복됨(제대로 풀었는지 확인): {text[:30]}")
    print(f"채점 {len(key)}문항 — 확인할 항목 {len(report)}")
    for m in report:
        print(m)


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) in (4, 5) and args[0] == "make":
        make(*args[1:])
    elif len(args) == 3 and args[0] == "score":
        score(*args[1:])
    else:
        sys.exit(__doc__)
