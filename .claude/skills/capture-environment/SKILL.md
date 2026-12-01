---
name: capture-environment
description: 결과를 만든 Python 계산 환경(패키지, 텍스트 분석 자산·한국어 형태소 분석기, 사전학습 모델, LLM 설정, 데이터 해시, 하드웨어, 시드, Claude 자동 메모리 여부)을 기록하고, 선택적으로 Dockerfile을 만든다. 사용자가 "/capture-environment", "환경 기록", "재현 환경 남겨 줘"라고 할 때 쓴다. 논문·공유 단계로 승격할 때나 패키지를 추가·업그레이드했을 때 Claude는 실행을 제안만 한다.
argument-hint: "[--docker] [--verify]"
---

# /capture-environment — 계산 환경 기록 (Python)

숫자를 확인하는 것은 `/audit-claims`, 그 숫자를 만든 **환경**을 남기는 것이 이 스킬이다. 분석을 다시 돌리지 않고, 의존성을 "고치지" 않는다.

## 1. 스택 감지

`pyproject.toml`, `requirements*.txt`, `uv.lock`, `environment.yml`, `Pipfile`, `*.py`, `*.ipynb`를 찾는다. Python이 없으면 보고하고 멈춘다.

## 2. 잠금 파일 (프로젝트 루트)

프로젝트가 **이미 쓰는 도구를 따른다.** 새 도구를 들이지 않는다.

| 있으면 | 기록 |
|---|---|
| `uv.lock` + `uv` | `uv lock` (필요하면 `uv export --format requirements-txt`) |
| `environment.yml` / conda | `conda env export --no-builds > environment.yml` |
| 그 밖(venv·pip) 또는 아무것도 없음 | `python -m pip freeze > requirements.txt` (`==` 고정) |

아무것도 없는데 uv나 conda를 들이고 싶으면 사용자에게 묻는다.

## 3. 요약 항목 수집

해당 없으면 "해당 없음"으로 적는다. 값을 지어내지 않는다. 명령 출력에서 가져온다.

| 항목 | 수집 방법 |
|---|---|
| Python, OS | `python --version`, `platform.platform()`, `platform.machine()` |
| 주요 패키지 | 코드가 import하는 패키지의 버전(`importlib.metadata.version`) |
| 텍스트 분석 자산 | spaCy 모델 이름·버전(`spacy.info()`), NLTK 데이터 목록과 위치, 불용어·사전 파일 경로와 해시 |
| **한국어 처리** | **Kiwi(`kiwipiepy`)와 모델(`kiwipiepy_model`) 버전, 사용자 사전 파일 경로·해시, 분석 옵션(설정 파일에서)**. 그 밖에 쓰는 것: KoNLPy(Okt·Mecab 등)와 Java·mecab-ko-dic 버전, soynlp, Kss(문장 분리), 한국어 불용어 목록 |
| 사전학습 모델 | 임베딩·트랜스포머 모델 이름과 **리비전(커밋 해시)**, 캐시 위치 |
| LLM | 모델 ID(정확한 버전), 프롬프트 파일 버전·해시, temperature 등 설정 (`.claude/rules/llm-annotation.md`) |
| 데이터 해시 | 원천 데이터·코퍼스 파일의 SHA-256. 값은 읽지 않고 파일 목록과 해시만(`.claude/rules/raw-data.md`). 파일이 많으면 목록 파일의 해시 |
| 하드웨어 | GPU 이름, CUDA·cuDNN 버전(`torch.version.cuda` 등), CPU 스레드 수와 관련 환경변수(`OMP_NUM_THREADS` 등) |
| 시드 | 코드와 `config/`에서 시드 설정을 찾는다. 난수를 쓰는데 시드가 없으면 **경고**(고치지 않는다) |
| Claude 자동 메모리 | 이 세션에서 자동 메모리가 켜져 있었는지(`CLAUDE_CODE_DISABLE_AUTO_MEMORY` 여부). 재현하는 사람 눈에 보이지 않는 입력이라 기록한다 |

## 4. 요약 쓰기

`docs/environment/YYYY-MM-DD.md` (덮어쓰지 않고 날짜별 새 파일):

```markdown
# 계산 환경 — YYYY-MM-DD
- **Software**: Python 3.10.11 (Windows 11, AMD64)
- **Lockfile**: requirements.txt (pip freeze)
- **Key packages**: pandas 2.2.2, kiwipiepy 0.18.0, networkx 3.3 …
- **Text assets**: kiwipiepy_model 0.18.0, user dict `config/kiwi_userdict.txt` (sha256 …)
- **Pretrained models**: … @ <revision>
- **LLM**: 해당 없음
- **Data hashes**: data/raw/ 312 files, manifest sha256 …
- **Hardware**: CPU 16 threads, GPU 해당 없음
- **Random seeds**: config/analysis.yaml#seed = 20261130
- **Claude auto memory**: on
- **Approx. runtime**: (사용자 확인)
```

실행 시간은 사용자가 확인해 적는다.

## 5. 선택: Dockerfile (`--docker`)

루트에 `Dockerfile`을 만든다. `FROM python:<기록한 버전>-slim`, 잠금 파일 복사와 설치, 시스템 라이브러리(필요하면: KoNLPy면 JDK, Mecab이면 mecab-ko와 사전 설치 단계), 사전학습 모델 다운로드는 리비전을 고정한 명령으로. GPU가 필요하면 그 사실과 CUDA 버전을 주석으로 남기고 기본 이미지는 사용자에게 묻는다. 데이터는 이미지에 넣지 않는다(마운트 경로만 주석).

## 6. 선택: 설치 시험 (`--verify`)

임시 가상환경을 만들어 잠금 파일이 깨끗이 설치되는지 본다(`python -m venv` 후 `pip install -r`). `--docker`면 `docker build`도 시도한다(Docker가 없으면 건너뛰고 적는다). 실패하면 어떤 패키지가 안 되는지 보고만 하고, 잠금 파일을 고치지 않는다.

## 7. 보고

채팅에 짧게: 쓴 파일, 경고(시드 없음, 리비전 없는 모델, 해시 못 낸 데이터), 사용자가 확인할 것(실행 시간, 설치 시험 실패).
