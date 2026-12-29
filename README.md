# quiz-question-review

AI로 만든 학습 문항을 검수하는 Claude Code 스킬입니다. 정답이 둘로 읽히는 문항, 정답이 티 나는 문항, 중복, 빠진 지문을 찾습니다.

*A Claude Code skill that reviews (mostly AI-generated) quiz questions: mechanical checks, blind solving with shuffled choices and no answer key, then a second-reviewer pass. Instructions are in Korean.*

## 왜 만들었나
초등 학습 앱의 문항을 점검하면서, 정답 표시가 맞아도 모양만으로 정답을 맞힐 수 있는 문항이 있다는 것을 알았습니다. 그때 쓴 점검 방법을 누구나 쓸 수 있게 정리했습니다.

## 설치
이 폴더를 `~/.claude/skills/quiz-question-review/`에 복사한 뒤 "이 문제들 검수해줘"라고 요청합니다. Python 3만 있으면 됩니다.

## 써 보기
`python3 -I scripts/check_questions.py examples/sample.json`
예시에는 일부러 넣은 결함(중복, 빠진 지문, 티 나는 정답)이 있습니다.

## 한계
- 블라인드 풀이 담당이 원본이나 채점표를 여는 것을 기술적으로 막지는 못합니다. 지문·파일 이름에 든 정답도 걸러내지 못합니다.
- 순서·번호를 가리키는 보기("모두 정답", "①과 ②")가 있는 문항은 섞지 않습니다.
- Linux의 Python 3.12에서만 시험했습니다.
- 기계 검사는 규칙 일부만 잡습니다. 사실 오류와 학년 적합성은 판단이 필요합니다.
- 같은 AI 모델이 풀면 같은 실수를 놓칠 수 있습니다. 중요한 문항은 사람이 확인하세요.
- 교육과정·교과서 일치 여부는 보장하지 않습니다.

## 라이선스
MIT. 자세한 내용은 `LICENSE` 파일을 보세요.
