# 클릭에서 구매까지: 온라인 쇼핑 행동 패턴 분석

- **과목:** 21501755 - AI and Data Analysis Practice (Final Tutorial)
- **팀원:** 이일우 · 정서진
- **목표:** UCI Online Shoppers 데이터셋과 RetailRocket 클릭 로그 데이터를 동일한 '쇼핑 방문(세션)' 단위로 맞춘 뒤, 보편적인 구매 신호와 쇼핑몰 환경에 따른 차이·메커니즘을 심화 분석하여 자체 완결형 튜토리얼을 완성합니다.

## 저장소 구성

| 파일 | 설명 | Colab 바로가기 |
|:--|:--|:--|
| `final_shopping_tutorial_v3.ipynb` | **최신 최종 튜토리얼** (1~3축 심화 원인 추적 · Q3 교란 사례 · 누수 제거 ML · 참고 자료 반영) | [Colab에서 열기](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/final_shopping_tutorial_v3.ipynb) |
| `final_shopping_tutorial_refined_v2.ipynb` | 이전 기준본 튜토리얼 노트북 (보존용) | [Colab에서 열기](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/final_shopping_tutorial_refined_v2.ipynb) |
| `experiments/deep_dive_exploration.ipynb` | 1~3축 심화 가설 및 Q3 검증용 선행 탐색 노트북 | [Colab에서 열기](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/experiments/deep_dive_exploration.ipynb) |

## 협업 및 Git 관리 규칙

1. **대용량 원본 제외:** `.gitignore`에 따라 `data/`, `*.csv`, `*.zip`, `.ttf`, 체크포인트 파일은 Git에 올리지 않습니다. 노트북 실행 시 공식 URL/미러에서 자동으로 내려받도록 구성되어 있습니다.
2. **실험과 최종본 분리:** 새로운 파생 변수나 원인 추적 실험은 `experiments/` 아래 노트북에서 먼저 검증하고, 확정된 핵심 인사이트만 최종 튜토리얼 노트북에 반영합니다.
3. **명확한 커밋 메시지:** `.ipynb`는 JSON 구조상 변경 범위가 넓게 잡히므로, 어떤 질문/파생 분석/수정을 반영했는지 커밋 메시지에 구체적으로 남깁니다. (예: `feat: ...`, `refine: ...`, `fix: ...`)
