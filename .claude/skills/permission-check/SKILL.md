---
name: permission-check
description: Claude Code가 왜 권한을 묻는지(또는 묻지 않는지) 진단한다. 기본으로 저장소 안의 설정(CLI 프로젝트, 프로젝트 로컬, VSCode 작업 영역)만 읽는다. 저장소 밖 전역 설정(`~/.claude/settings.json`, VSCode 사용자 설정)은 무관한 경로나 비밀이 있을 수 있어 사용자가 분명히 허락할 때만 읽는다. 사용자가 "왜 자꾸 승인을 물어?", "권한 확인", "bypass가 안 먹는다"라고 할 때 쓴다. 읽기 전용.
argument-hint: "(인자 없음)"
---

# /permission-check — 권한 진단

## 목적

Claude Code가 따르는 모든 층의 권한 설정을 한 번에 보여 줘서, 승인 창이 왜 뜨는지(안 뜨는지) 알게 한다. 권한 모드는 6층에서 정해지고, 한 층이 잘못되면 눈으로 찾기 어려운 조용한 덮어쓰기가 생긴다.

## 6개 층 (아래가 이긴다)

1. **VSCode 사용자 설정**: `%APPDATA%/Code/User/settings.json`(Windows), `~/Library/Application Support/Code/User/settings.json`(macOS), `~/.config/Code/User/settings.json`(Linux). 키 `claudeCode.initialPermissionMode`.
2. **VSCode 작업 영역 설정**: `<저장소>/.vscode/settings.json`. 같은 키. 사용자 설정을 이긴다.
3. **CLI 사용자 설정**: `~/.claude/settings.json`. 키 `permissions.defaultMode`.
4. **CLI 프로젝트 설정**: `<저장소>/.claude/settings.json`. 같은 키. 사용자 설정을 이긴다.
5. **CLI 프로젝트 로컬 설정**: `<저장소>/.claude/settings.local.json`. 같은 키. 프로젝트 설정을 이긴다.
6. **세션 안 모드**: 1 - 5층으로 세션 시작 때 정해지고, 그 뒤 `Shift+Tab`(CLI)이나 모드 표시(VS Code·Desktop)로 바뀐다. `/permissions`는 모드가 아니라 allow/deny 규칙을 다룬다. 세션이 끝날 때까지 이것이 기준이다.

**층 순서를 뒤집는 규칙 둘**(Anthropic 권한 모드 문서, 원본이 2026-09-26 재확인):

- 4·5층은 시작 모드로 `auto`, `bypassPermissions`를 **받지 않는다.** 거기 둔 `bypassPermissions`는 무시되고 세션은 수동(`default`)으로 시작한다. 거기 둔 `auto`는 무시되고 기본값을 쓴다. 다른 모드 값은 어느 층에서든 적용된다.
- VS Code 확장은 시작 모드로 4 - 5층을 읽지 않는다. `claudeCode.initialPermissionMode`(`auto`는 받지 않음)를 쓰고, bypass 값은 확장의 *Allow dangerously skip permissions* 토글이 켜져야 한다. 아무것도 정하지 않으면 Claude Code 2.1.283 이상은 auto 모드로 시작한다.

그러니 먼저 "효과가 없는 프로젝트 설정에 bypass를 둔 경우"를 보고, 그다음 아래의 세션 중 변경을 본다.

**핵심:** `initialPermissionMode`는 세션 시작 때만 적용된다. 세션 중에 모드를 바꿨거나 설정을 고치기 전에 시작한 세션이면, 파일은 맞는데 실제 모드가 다르다. 이것과 프로젝트 설정에만 둔 bypass가 "bypass가 안 먹는다"의 두 흔한 원인이다.

**이 템플릿의 참고 사항:** `.claude/settings.json`의 deny(비밀, 원천 쓰기, `git push`, 파괴적 git)와 ask(`config/`, ADR, 시도 기록, `.claude/` 설정 등)는 의도된 것이다. 그것 때문에 승인 창이 뜨면 정상이라고 알린다.

## 개인 정보 약속

전역 설정 파일에는 다른 프로젝트 경로, API 키·토큰, 소속 기관이 정한 정책이 있을 수 있다. **A단계는 저장소 안 파일만 자동으로 읽는다.** B단계는 **사용자가 분명히 허락한 뒤에만** 저장소 밖 파일을 읽는다. 보고할 때 `permissions.*`, `claudeCode.*`, `allowDangerouslySkipPermissions` 외의 키는 가린다.

## 절차

### A단계: 저장소 안 층 (자동)

저장소 루트(`$CLAUDE_PROJECT_DIR`, 없으면 `git rev-parse --show-toplevel`)에서 읽는다.

- `.vscode/settings.json`: `claudeCode.initialPermissionMode`, `allowDangerouslySkipPermissions`(접두어 없음. `claudeCode.allowDangerouslySkipPermissions`로 쓴 것은 조용히 무시되는 오타로 표시)
- `.claude/settings.json`, `.claude/settings.local.json`: `permissions.defaultMode`, `permissions.allow`, `permissions.deny`, `permissions.ask`

없는 파일은 "없음"으로 보고한다.

이 세 층만으로 정해지는 defaultMode를 위 두 규칙을 적용해 출력한다. 4·5층에만 있는 `bypassPermissions`나 `auto`는 **무시됨**으로 적는다. 그것으로 이미 설명되면(예: bypass가 `.claude/settings.json`에만 있음) 여기서 멈추고 고치는 법을 말한다: `~/.claude/settings.json`으로 옮기거나, `--permission-mode bypassPermissions`로 시작하거나, auto 모드를 쓴다.

### B단계: 저장소 밖 층 (사용자 허락 필요)

A단계로 설명되지 않으면 묻는다.

> "진단을 마치려면 저장소 밖 파일 두 개를 읽어야 합니다.
> - `~/.claude/settings.json`(CLI 사용자 설정)
> - VSCode 사용자 설정(Windows는 `%APPDATA%/Code/User/settings.json`)
>
> 무관한 경로나 비밀이 있을 수 있습니다. `permissions.*`, `claudeCode.*`, `allowDangerouslySkipPermissions` 외의 키는 가리겠습니다. 읽을까요?"

허락받은 뒤에만 읽는다. 플랫폼에 맞는 VSCode 경로를 고르고(`uname -s`가 `MINGW*`/`MSYS*`/`CYGWIN*`이면 `$APPDATA`), 관련 키만 뽑는다. 파일 전체를 출력하지 않는다. 나머지는 `(다른 키 가림)`.

### 2. 최종 상태 계산

- 어느 층이 `defaultMode`를 정했나
- 합친 `allow`(CLI 층의 합집합)
- 합친 `deny`(합집합. 어디든 `deny`에 걸리면 `allow`와 상관없이 막힌다)
- VSCode와 CLI가 bypass 여부에서 엇갈리는지(정당하게 지적할 충돌)

### 3. 실제 모드

상태줄이나 Claude Code 패널의 모드 표시가 실제 세션 모드다. 위에서 계산한 defaultMode와 다르면 세션 중 변경(`Shift+Tab`)이거나 위 결과가 이미 설명하는 경우다(예: 프로젝트 설정에만 둔 bypass 때문에 수동 모드).

### 4. 흔한 실패

1. **bypass나 auto를 프로젝트 설정에만 둠**: 4 - 5층은 이 모드로 시작하게 하지 못한다. 고치기: 프로젝트 파일에서 빼고 사용자 설정이나 CLI 플래그로, 또는 기본 auto에 맡긴다.
2. **층 엇갈림**: 사용자 설정은 bypass인데 프로젝트 로컬은 `default` → 로컬의 `default`가 이긴다.
3. **VSCode에만 bypass**: 터미널 Claude Code는 계속 묻는다. 확장도 *Allow dangerously skip permissions*가 켜져야 따른다.
4. **빈 allow + default 모드**: 모든 도구가 묻는다. 설계대로다.
5. **낡은 세션**: 설정은 맞는데 계속 묻는다 → 거의 언제나 고치기 전에 시작한 세션이다. 창을 다시 불러오고 새 세션을 연다.
6. **deny가 이긴다**: `deny`에 걸리면 bypass를 포함한 모든 모드에서 막힌다. 예외: 설치된 mod가 deny로 막힌 호출을 승인할 수 있다(관리 설정이나 Team·Enterprise 로그인이 있으면 못 함). `/plugin`에서 켜진 mod를 확인한다.

## 출력 형식

```
=== 권한 상태 ===

1층 VSCode 사용자:     (B단계 허락 전: 읽지 않음)
2층 VSCode 작업 영역:  (없음)
3층 CLI 사용자:        (B단계 허락 전: 읽지 않음)
4층 CLI 프로젝트:      (defaultMode 없음)   (allow: [...], ask: [...], deny: [...])
5층 CLI 프로젝트 로컬: bypassPermissions    적용 안 됨 — 프로젝트 층의 bypass는 수동 모드로 시작한다

최종 defaultMode: default(수동) — 5층의 bypass는 적용되지 않음
합친 allow: ...
합친 deny:  ...

=== 실제 모드 ===
상태줄(모드 표시) 확인. 다르면 세션 중 변경(Shift+Tab).

=== 진단 ===
<층 엇갈림 없음, 또는 구체적인 문제>
```

## 참고

- 읽기 전용이다. 설정을 고치지 않는다. 고치려면 사용자가 정하고 `/update-config`나 직접 편집으로 한다(`.claude/` 설정은 ask 대상).
