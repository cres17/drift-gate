<p align="center">
  <img src="docs/readme/cover.png" width="1120" alt="Drift Gate. 코드만 바뀌고 문서는 그대로인 PR을 잡아 주는 검사 도구. 2026.03부터, 1인, 기획과 개발.">
</p>

<p align="center">
  <a href="https://github.com/cres17/pr-convention-checker/actions/workflows/ci.yml?query=branch%3Amain"><img src="https://github.com/cres17/pr-convention-checker/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
</p>

API를 추가했는데 명세에는 없고, 환경 변수를 넣었는데 `.env.example`에는 없는 PR이 있습니다. Drift Gate는 이런 PR을 합치기 전에 찾아 줍니다.

코드가 좋은지 나쁜지는 보지 않습니다. 코드와 문서가 서로 맞는지만 봅니다. 어떤 코드가 바뀌면 어떤 문서도 바뀌어야 하는지는 팀이 `.drift-gate.yml`에 적습니다.

## 무엇을 풀었나

<p align="center">
  <img src="docs/readme/story.png" width="1120" alt="01 왜 생긴 문제인가: 코드는 바뀌는데 문서는 그대로 남음. 02 풀어야 했던 문제: AI에게 맡기니 답에 따라 합격이 바뀜. 03 어떻게 풀었나: 판정은 규칙이 하고 설명만 AI가, 파일이 아니라 내용을 대조, 검사받는 쪽이 규칙을 못 바꾸게, 모르면 모른다고 표시. 04 실제 PR로 확인: 문제없는데 막은 PR 30건 중 0건, 사람과 다르게 확정한 규칙 36건 중 0건, 판단을 미룬 PR 30건 중 4건.">
</p>

### 처음에는 AI가 판정했습니다

첫 버전은 팀 규칙이 적힌 문서와 PR의 변경 내용을 AI에게 보내고 합격인지 물었습니다. 나중에 같은 변경 12건에 AI의 답만 바꿔 넣어 보니 12건 모두 합격 여부가 뒤집혔습니다. 답이 흔들리면 병합도 흔들린다는 뜻입니다.

그래서 판정은 규칙에 맡기고, AI는 원하는 사람만 켜서 설명을 덧붙이는 자리로 옮겼습니다. AI를 꺼도 판정은 똑같습니다.

### 문서를 건드리기만 하면 통과하던 문제

파일이 바뀌었는지만 보면 명세의 오타 하나를 고쳐도 통과합니다. 지금은 새로 생긴 API 주소와 환경 변수 이름을 코드에서 뽑아, 문서에 실제로 적혀 있는지 대조합니다.

규칙 파일은 검사받는 PR이 아니라 합칠 대상 브랜치에서 읽습니다. PR에서 규칙을 고쳐 자기 위반을 지우는 일을 막기 위해서입니다.

### 모르는 것은 통과시키지 않습니다

코드를 해석하지 못했거나 확인이 덜 됐으면 '통과'라고 하지 않고 판단을 미룬 것으로 남깁니다. 공개 저장소 세 곳의 병합된 PR 30건으로 시험했을 때 잘못 막은 PR은 없었고, 4건은 판단을 미뤘습니다. 위반이 없는 표본이고 검토자가 한 명이라 놓치는 비율은 아직 모릅니다. [시험 방법과 결과](docs/assessment/pr-pilot-2026-10-21/results/record.md)는 그대로 공개해 두었습니다.

## 화면

API를 하나 추가하고 명세를 고치지 않은 예시 저장소를 검사한 모습입니다. 환경 변수는 예시 파일에도 적어서 통과했습니다.

<p align="center">
  <img src="docs/readme/screens/review.webp" width="100%" alt="데스크톱 앱의 검사 결과. API 명세 규칙은 수정 필요, 환경 변수 규칙은 통과">
</p>

어떤 규칙으로 검사했는지도 함께 볼 수 있습니다.

<p align="center">
  <img src="docs/readme/screens/rules.webp" width="100%" alt="데스크톱 앱의 규칙 화면. 검사에 쓴 정책 파일을 보여 준다">
</p>

## 시작하기

Python 3.10 이상이 필요합니다.

```bash
pip install -e .
drift-gate init --preset api
drift-gate check --base HEAD
```

위 화면에서 쓴 규칙은 이렇게 생겼습니다.

```yaml
rules:
  - id: api-contract-sync
    severity: blocker
    message: API가 바뀌었는데 명세에는 없습니다
    when:
      any_changed: ["app/orders.py"]
    require:
      groups:
        - name: API 명세
          any_changed: ["docs/api.md"]
          content: api-routes
```

GitHub에서 PR마다 돌리려면 이 저장소의 [`action.yml`](action.yml)을 워크플로에 넣습니다. 결과는 PR 댓글 하나에 계속 고쳐 씁니다. 입력값과 예외를 승인받는 방법은 [자세한 설명](docs/how-it-works.md#github-action)에 있습니다.

## 어떻게 이어져 있나

<p align="center">
  <img src="docs/readme/flow.png" width="1120" alt="바뀐 코드가 판정을 받기까지. 바뀐 코드에서 새 API 주소를 읽고, 정책 파일에서 걸리는 규칙을 찾고, 문서 내용과 대조해 통과, 주의, 수정 필요 중 하나로 판정한다. 터미널, GitHub Action, 데스크톱 앱, MCP가 같은 엔진을 쓴다.">
</p>

엔진([`drift_gate/core/`](drift_gate/core))은 파일을 읽거나 네트워크에 접속하지 않습니다. 바뀐 내용을 가져오는 일은 [`drift_gate/adapters/`](drift_gate/adapters)가 맡습니다. 그래서 터미널에서 돌리든 GitHub에서 돌리든 같은 변경에는 같은 판정이 나옵니다.

## 개발

```bash
pip install -e ".[dev]"
pytest drift_gate/tests
drift-gate demo
```

CI는 Ubuntu, Windows, macOS와 Python 3.10, 3.11, 3.12에서 모두 테스트합니다.

- [자세한 설명](docs/how-it-works.md): 판정 기준, 예외 승인, Action 입력값, 코드 구성
- [내용을 대조하는 방법과 한계](docs/content-verification.md)
- [데스크톱 앱](docs/desktop-app.md)
- [평가 기록](docs/assessment)

[MIT](LICENSE) 라이선스입니다.
