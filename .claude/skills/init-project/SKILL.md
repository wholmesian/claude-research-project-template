---
name: init-project
description: One-time initialization of a new project copied from claude-project-template -- interview the user, fill CLAUDE.md placeholders, replace the template README, date ADR 0001 and STATUS.md, optionally take a fileaudit baseline. Use when the user asks to initialize or set up a project from this template.
---

# 새 프로젝트 초기화 (1회)

이 템플릿을 복사한 폴더에서 처음 한 번만 쓴다. 이미 초기화된 프로젝트(`CLAUDE.md`에 `{{PROJECT_NAME}}`이 없다)에서는 **덮어쓰지 않고** 멈춰서 사용자에게 알린다.

## 0. 사전 확인

1. `CLAUDE.md`에 `{{PROJECT_NAME}}`이 있는지 본다. 없으면 이미 초기화된 것이다. 멈춘다.
   채울 자리 목록은 `grep -rn "{{" . --exclude-dir=.git --exclude-dir=.claude --exclude="*TEMPLATE*"`로 센다(스킬·양식 파일의 `{{...}}`는 양식 자리표시라 채우지 않는다).
2. 사용자가 프롬프트에 준 값(프로젝트 이름·목적·성공 기준·비목표·원천 데이터·고유 규칙·연구형 여부·역할 분담 여부)을 정리한다.
3. 비어 있는 항목은 **추측하지 말고** AskUserQuestion으로 묻는다(한 번에 묻는다). 프로젝트 목적과 성공 기준이 비어 있으면 다른 것을 채우기 전에 먼저 묻는다.

## 1. 채우기

1. `CLAUDE.md`
   - 개요(이름·목적·성공 기준·비목표)를 채운다. 사용자 말을 그대로 쓰고 보태지 않는다.
   - 구조 표의 `{{프로젝트 고유 경로}}` 행과 절대 규칙 2·13의 자리를 채운다. 사용자가 모르는 항목은 줄을 지우지 말고 `{{미정 - 사용자 확인 필요}}`로 남기고 마지막 보고에 올린다.
   - 설계/실행 세션을 나누지 않는 프로젝트면 "역할 분담" 절을 줄인다(규칙 5는 유지).
   - 길이 점검: 150줄을 넘기면 줄인다. 상태·날짜가 들어가면 `docs/STATUS.md`로 옮긴다.
2. `README.md`는 템플릿 안내문이므로 **프로젝트용 README로 교체**한다(이름, 목적 한 문단, "작업 방식은 `CLAUDE.md`와 `docs/`" 링크, 시작 방법). 템플릿 안내가 필요하면 템플릿 저장소를 가리킨다.
3. `docs/STATUS.md`의 `{{YYYY-MM-DD}}`를 오늘 날짜로, 첫 실제 단계 행을 사용자와 정한 값으로 채운다(모르면 "대기"로 두고 보고).
4. `docs/decisions/0001-작업-방식-채택.md`와 `docs/decisions/README.md`의 날짜를 오늘로 바꾼다. 사용자가 이 방식 일부를 쓰지 않기로 했다면 ADR 0001의 "결정"을 그 범위로 고치고, 줄인 부분을 "영향"에 적는다.
5. `.env.example`을 프로젝트의 실제 키 이름으로 바꾼다(값은 쓰지 않는다). `.gitignore`의 `{{프로젝트 고유 제외 항목}}`을 채우거나 지운다.
6. `.claude/settings.json`은 그대로 두되, `git push`는 기본이 "요청할 때만, 승인 창"(ask)이다. 사용자가 Claude의 push를 아예 막고 싶어 하면 ask의 `git push` 두 줄을 deny로 옮긴다(사용자에게 확인 후). 강제 push 거부는 그대로 둔다. 원천 데이터가 `data/raw/`가 아니면 deny의 `data/raw/**` 두 줄과 `.claude/rules/raw-data.md`의 `paths:`를 실제 경로로 바꾼다. 개인별로 더 넓은 권한을 원하면 `.claude/settings.local.json`(git 제외)에 넣으라고 안내한다.
7. **사전등록**: 사전등록 양식(`docs/decisions/0000-TEMPLATE-PREREG.md`)과 시도 기록부(`stages/trial_registry.csv`)는 기본으로 들어 있다. 가설 검정을 하지 않는 프로젝트(도구 개발, 순수 기술 연구)면 둘을 지울지 묻는다. 쓸 절차 7개(사전등록, holdout, 시도 기록, 다중검정 게이트, 무작위 대조, 탐색 상한, 판정 분리)는 첫 `/preregister` 때 고르므로 여기서는 정하지 않는다.
8. 안 쓰는 스킬은 지우지 말고 사용자에게 묻는다. `init-project` 자체는 초기화가 끝나면 지워도 되고 두어도 된다(다시 돌려도 0단계에서 멈춘다).

9. **git 저장소**: Stop 자동 세션 로그 hook은 git 저장소에서만 동작한다. 폴더가 git 저장소가 아니면 `git init`을 할지 AskUserQuestion으로 묻는다(커밋은 하지 않는다). 원하지 않으면 "자동 세션 로그 비활성"을 마지막 보고에 적는다.
10. `docs/specs/`(README·양식만), `docs/plans/`, `docs/session_logs/`, `docs/checkpoints/`는 비어 있어도 두고(README만 있음), `.claude/hooks/`와 `settings.json`의 hooks 등록은 그대로 둔다. hooks는 `python` 명령으로 실행되므로 `python --version`이 되는지 확인하고, 안 되면 보고한다.

11. **범위 규칙**(`.claude/rules/`): 연구 유형(텍스트, 네트워크, 인과·계량, LLM 주석)을 AskUserQuestion으로 묻고(복수 선택), 안 쓰는 방법 규칙(R4 `text-corpus`, R5 `network`, R6 `inference-checklist`, R7 `llm-annotation`)은 사용자 확인 후 지우고 `rules/README.md` 표에서도 뺀다. 폴더 구조·파일 이름 관례가 `paths:`와 다르면 알려 주고 고칠지 묻는다. 검수 표시(`검수: 미검수`)는 그대로 둔다. `.claude/references/`는 그대로 둔다.

12. **선택적 외부 도구**: Zotero MCP(`mcp__zotero__*` 도구가 보이나), `phd-skills` 플러그인, `openalex` 스킬이 이 컴퓨터에 있는지 확인해 표로 보고한다. 없는 것은 설치할지 AskUserQuestion으로 묻고, 원하면 설치한다(플러그인은 `claude plugin install <이름>` 또는 사용자에게 `/plugin` 실행을 안내, MCP는 설정 방법을 안내). 없어도 템플릿은 동작한다(README "선택적 외부 도구"). **원고·발표 도구**도 함께 확인해 표로 보고한다: `xelatex`(TeX Live 또는 MiKTeX, `kotex` 패키지), `biber`/`bibtex`, `latexmk`, `quarto`, poppler(`pdftoppm`, `pdftotext`, `pdfinfo`), `pdf2svg` 또는 `dvisvgm`, 슬라이드 측정용 Playwright(가상환경, `SLIDE_QA_PYTHON`). 설치는 사용자 확인 후. 발표를 쓰지 않는 프로젝트면 `Slides/`, `Quarto/`, `Preambles/`, `site/`, `templates/`와 발표 스킬을 지울지 묻는다. GitHub Pages를 쓰면 원본 폴더를 `site/`로 설정하라고 안내한다(`docs/`로 하면 내부 문서가 공개된다).
13. **pre-commit**: git 저장소면 커밋 전 점검을 설치할지 묻는다. 원하면 `git config core.hooksPath .githooks`(이 컴퓨터에만 적용). 설치 뒤 `python tools/selftest.py`로 도구가 이 환경에서 동작하는지 확인한다. 다른 컴퓨터로 옮겨 쓸 때도 이 단계를 다시 한다.
14. `docs/claims/`, `docs/environment/`, `docs/literature/`, `docs/teaching/`은 README·양식만 있는 채로 둔다(장부는 논문·공유 단계에서 만든다).
15. **`config/` 형식**: YAML·JSON·TOML 중 하나를 묻는다(`config/README.md`). **YAML을 고르면** 사전등록 대조(`PREREG-CONFIG`)가 PyYAML을 쓰므로 `python -c "import yaml"`로 확인하고, 없으면 `pip install pyyaml`을 안내한다(설치는 사용자 확인 후). 없으면 대조가 경고로 남고 통과로 치지 않는다.
16. **제한 데이터**: 개인 정보, 행정 자료, 이용 계약이 있는 데이터, 저작권 있는 원문 코퍼스를 쓰는지 묻는다. 쓴다면 마지막 보고에 "제한 데이터: 공개 전 점검 스킬(`/disclosure-check`)은 보류 상태이니 필요하면 추가 요청"과 `/replication-package` 5절(제한 데이터는 넣지 않음)을 알린다.

## 2. 마무리

1. 위 `grep` 명령을 다시 돌려 남은 자리를 목록으로 만든다. 의도적으로 남긴 것(`{{미정 ...}}`)과 빠뜨린 것을 구분한다.
2. (선택) 위임 작업 검증에 fileaudit를 쓸지 묻는다. 쓴다면 `python tools/fileaudit.py snapshot`으로 첫 baseline을 만든다(설계 세션 역할). 안 쓰면 건너뛴다.
3. 사용자에게 보고한다: 채운 것, 남긴 것(이유), 지운 것, 사용자가 결정해야 할 것. **커밋·`git init`·푸시는 사용자가 요청할 때만 한다.**

## 하지 않는 것

- 프로젝트 내용(데이터 설명, 실험 설계)을 초기화 단계에서 만들어 채우지 않는다. 그건 첫 단계 지시서의 일이다.
- 사용자가 주지 않은 규칙을 "있을 법해서" 추가하지 않는다.
- `{{...}}`를 그럴듯한 값으로 메우지 않는다.
