# 계산 환경 기록 (`docs/environment/`)

`/capture-environment`가 쓰는 날짜별 요약(`YYYY-MM-DD.md`)을 둔다. 환경이 바뀐 이력이 쌓이도록 덮어쓰지 않고 새 파일로 남긴다. 잠금 파일(`requirements.txt`, `uv.lock`, `environment.yml`)은 프로젝트 루트에 둔다.

요약에 들어가는 것: Python·OS, 주요 패키지, 텍스트 분석 자산(spaCy·NLTK 데이터, Kiwi 등 한국어 형태소 분석기와 사용자 사전), 사전학습 모델 리비전, LLM 모델 ID·설정, 데이터 해시, 하드웨어(GPU·CUDA·스레드), 시드, Claude 자동 메모리 사용 여부. 해당 없는 항목은 "해당 없음".
