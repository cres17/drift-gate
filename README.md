<p align="center">
  <img src="docs/assets/brand/drift-gate-icon.png" alt="Drift Gate 로고" width="120">
</p>

<h1 align="center">Drift Gate</h1>

<p align="center">
  <a href="https://github.com/cres17/pr-convention-checker/actions/workflows/ci.yml?query=branch%3Amain"><img src="https://github.com/cres17/pr-convention-checker/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI" height="20"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-8B5CF6" alt="License: MIT" height="20"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python%203.10%2B-3776AB?style=flat&amp;logoColor=white&amp;logo=python" alt="Python 3.10+" height="20">
  <img src="https://img.shields.io/badge/Tree--sitter-2B3443?style=flat&amp;logoColor=white" alt="Tree-sitter" height="20">
  <img src="https://img.shields.io/badge/GitHub%20REST%20API-181717?style=flat&amp;logoColor=white&amp;logo=github" alt="GitHub REST API" height="20">
  <img src="https://img.shields.io/badge/GitHub%20Actions-2088FF?style=flat&amp;logoColor=white&amp;logo=githubactions" alt="GitHub Actions" height="20">
  <br>
  <img src="https://img.shields.io/badge/MCP-000000?style=flat&amp;logoColor=white&amp;logo=modelcontextprotocol" alt="MCP" height="20">
  <img src="https://img.shields.io/badge/PySide6-41CD52?style=flat&amp;logoColor=black&amp;logo=qt" alt="PySide6" height="20">
  <img src="https://img.shields.io/badge/React%2019-61DAFB?style=flat&amp;logoColor=black&amp;logo=react" alt="React 19" height="20">
  <br>
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat&amp;logoColor=white&amp;logo=typescript" alt="TypeScript" height="20">
  <img src="https://img.shields.io/badge/Claude%20API-D97757?style=flat&amp;logoColor=white&amp;logo=claude" alt="Claude API" height="20">
  <img src="https://img.shields.io/badge/pytest-0A9EDC?style=flat&amp;logoColor=white&amp;logo=pytest" alt="pytest" height="20">
</p>

코드만 바뀌고 문서는 그대로인 PR을 합치기 전에 찾아 줍니다. API를 추가했는데 명세에는 없거나, 환경 변수를 넣었는데 `.env.example`에는 없는 경우입니다.

코드가 좋은지 나쁜지는 보지 않습니다. 어떤 코드가 바뀌면 어떤 문서도 바뀌어야 하는지를 팀이 `.drift-gate.yml`에 적으면, 그 규칙대로만 판정합니다. 2026년 3월부터 혼자 만들고 있습니다.

[화면](#화면) · [아키텍처](#아키텍처) · [문제 해결](#문제-해결) · [시작하기](#시작하기) · [개발](#개발) · [자세한 설명](docs/how-it-works.md)

## 화면

API를 하나 추가하고 하나 지웠는데 명세는 그대로 둔 예시 저장소를 데스크톱 앱으로 검사한 모습입니다.

<p align="center">
  <img src="docs/readme/screens/review.webp" width="100%" alt="데스크톱 앱의 리뷰 화면. 규칙 네 개 가운데 두 개가 수정 필요이고, 오른쪽에 명세에서 빠진 경로와 고치는 방법이 나온다">
</p>

<p align="center">
  <img src="docs/readme/screens/diff.webp" width="49%" alt="바뀐 코드를 근거로 보여 줌. 지운 export 경로와 추가한 cancel 경로가 나란히 보인다">
  <img src="docs/readme/screens/progress.webp" width="49%" alt="요구사항이 어디까지 됐는지. 기능 여섯 개의 구현 확인, 재확인 필요, 근거 없음 상태">
</p>
<p align="center">
  <img src="docs/readme/screens/impact.webp" width="49%" alt="다시 확인할 기능을 알려 줌. 이번 변경으로 근거가 달라진 기능 두 개">
  <img src="docs/readme/screens/comment.webp" width="49%" alt="PR에는 댓글로. 걸린 규칙과 고칠 문서, 빠진 경로를 적은 보고서">
</p>

## 아키텍처

<p align="center">
  <img src="docs/readme/architecture.png" width="1120" alt="Drift Gate 아키텍처. CLI, GitHub Action, 데스크톱 앱, MCP 서버가 같은 요청을 보낸다. adapters가 변경 수집, base 커밋의 정책 읽기, Tree-sitter 문법 신호 추출을 맡고, 순수 함수인 core가 변경 분류, 규칙 평가, 판단 가능 여부, 게이트 순서로 판정한다. 결과는 reporters로 나가고 LLM 설명은 선택이다. 번호 1은 판정과 LLM 분리, 2는 내용 대조, 3은 정책 출처, 4는 판단 보류.">
</p>

네 곳 어디서 실행해도 [`drift_gate/core/`](drift_gate/core)의 `run()` 하나가 판정합니다. 이 안에는 파일 읽기, 네트워크, 프로세스 실행이 없습니다. 바깥과 닿는 일은 모두 [`drift_gate/adapters/`](drift_gate/adapters)가 맡습니다. 그래서 같은 변경에는 어디서 돌려도 같은 판정이 나옵니다.

<p align="center">
  <img src="docs/readme/flow.png" width="1120" alt="바뀐 코드가 판정을 받기까지. Tree-sitter가 추가된 라우트를 추출하고, 정책 파일의 when에 걸리면 require를 평가한다. 메서드와 경로가 명세에 있는지 집합으로 비교해 pass, warn, fail과 근거를 출력한다.">
</p>

| 위치 | 내용 |
|---|---|
| [`drift_gate/core/`](drift_gate/core) | 분류, 규칙 평가, 게이트 판정 |
| [`drift_gate/adapters/`](drift_gate/adapters) | Git, GitHub API, Tree-sitter, CLI, Action, MCP |
| [`drift_gate/reporters/`](drift_gate/reporters) | Markdown, JSON, HTML 보고서 |
| [`drift_gate/desktop/`](drift_gate/desktop), [`desktop-ui/`](desktop-ui) | PySide6 창과 React 화면 |

## 문제 해결

<p align="center">
  <img src="docs/readme/story.png" width="1120" alt="01 왜 생긴 문제인가: 코드는 바뀌는데 문서는 그대로 남음. 02 풀어야 했던 문제: LLM이 판정하면 답에 따라 합격이 바뀜. 03 어떻게 풀었나: 판정 엔진에서 LLM과 입출력을 뺌, 파일 이름이 아니라 내용을 대조, 정책은 base 커밋에서 읽음, 해석하지 못한 코드는 보류로. 04 실제 PR 30건: 문제없는데 막은 PR 30건 중 0건, 사람과 다르게 확정한 규칙 36건 중 0건, 판단을 미룬 PR 30건 중 4건.">
</p>

### 1. LLM의 답 하나에 병합이 흔들렸습니다

첫 버전은 팀 규칙이 적힌 문서와 PR의 변경 내용을 LLM에 보내고 합격인지 물었습니다. 나중에 같은 변경 12건에 모델의 답만 바꿔 넣어 보니 12건 모두 합격 여부가 뒤집혔습니다. 새 엔진은 같은 12건을 다시 돌려도 결과가 모두 같았습니다.

판정에서 LLM을 뺐습니다. 엔진은 변경 목록과 정책만 받아 결과를 돌려주는 순수 함수입니다.

```python
result = run(changed_files, drift_ignores, policy)   # I/O도 LLM도 없음
```

LLM은 판정이 끝난 위반 목록에 설명을 덧붙이는 자리로 옮겼습니다. 끄거나 호출이 실패해도 판정은 그대로입니다. 비교 방법은 [대조 실험 기록](docs/assessment/v1-ver2-controlled-2026-09-23)에 있습니다.

### 2. 문서를 건드리기만 해도 통과했습니다

파일이 바뀌었는지만 보면 명세의 오타 하나를 고쳐도 통과합니다. Tree-sitter로 코드의 변경 전과 후에서 라우트를 뽑고, 문서에 적힌 라우트와 집합으로 비교합니다.

```python
routes = document_routes(file, session)
missing, stale = added - routes, removed & routes
```

추가했는데 문서에 없는 경로(`missing`)와, 지웠는데 문서에 남은 경로(`stale`)가 함께 잡힙니다. 환경 변수도 같은 방식으로 대조합니다. 코드는 [`routes.py`](drift_gate/core/evaluation/routes.py)에 있고, 대조할 수 있는 범위는 [내용 검증 문서](docs/content-verification.md)에 적어 두었습니다.

### 3. PR이 자기를 검사할 규칙을 고칠 수 있었습니다

규칙 파일도 저장소에 있으니, PR에서 규칙을 느슨하게 고치면 자기 위반을 지울 수 있습니다. GitHub Action은 검사받는 PR이 아니라 합칠 대상인 base 커밋의 정책을 읽습니다.

예외는 PR 본문에 `drift-ignore: <rule-id>`와 사유를 적어 요청합니다. 정책에서 승인을 요구하면 base 브랜치의 CODEOWNERS와 현재 커밋에 대한 리뷰를 대조합니다.

### 4. 모르는 것을 통과로 넘기지 않습니다

라우트 경로가 변수로 조립되는 등 코드만 보고 확정할 수 없는 경우가 있습니다. 이때 충족도 위반도 아닌 `undetermined`로 남기고, 기본 설정에서는 병합을 막아 사람이 보게 합니다.

개발에 쓰지 않은 공개 저장소 세 곳의 병합된 PR 30건으로 시험했습니다.

| | 결과 |
|---|---|
| 문제없는데 막은 PR | 30건 중 0건 |
| 사람과 다르게 확정한 규칙 | 36건 중 0건 |
| 판단을 미룬 PR | 30건 중 4건 |

이 시험에서는 보류를 막지 않고 경고로 두었습니다(`on_unverified: warn`). 기본 설정이라면 보류한 4건은 사람이 볼 때까지 막힙니다. 확정한 36건은 모두 '해당 없음' 판정이었고, 이미 병합된 PR이라 위반이 하나도 없었습니다. 검토자도 한 명이라 놓치는 비율은 아직 모릅니다. [시험 방법과 결과](docs/assessment/pr-pilot-2026-10-21/results/record.md)는 그대로 공개해 두었습니다.

## 시작하기

Python 3.10 이상이 필요합니다.

```bash
pip install -e .
drift-gate init --preset api
drift-gate check --base HEAD
```

위 화면에서 쓴 규칙 가운데 하나입니다.

```yaml
rules:
  - id: api-contract-sync
    severity: blocker
    message: API가 바뀌었는데 명세와 다릅니다
    when:
      any_changed: ["app/routes/**"]
    require:
      groups:
        - name: API 명세
          any_changed: ["docs/api.md"]
          content: api-routes
```

GitHub에서 PR마다 돌리려면 이 저장소의 [`action.yml`](action.yml)을 워크플로에 넣습니다. 결과는 PR 댓글 하나에 계속 고쳐 씁니다. 입력값과 예외를 승인받는 방법은 [자세한 설명](docs/how-it-works.md#github-action)에 있습니다.

## 개발

```bash
pip install -e ".[dev]"
pytest drift_gate/tests
drift-gate demo
```

CI는 Ubuntu, Windows, macOS와 Python 3.10, 3.11, 3.12에서 모두 테스트합니다. 데스크톱 앱은 [따로 정리한 문서](docs/desktop-app.md)가 있고, 지금까지의 평가는 [`docs/assessment`](docs/assessment)에 모아 두었습니다.

[MIT](LICENSE) 라이선스입니다.
