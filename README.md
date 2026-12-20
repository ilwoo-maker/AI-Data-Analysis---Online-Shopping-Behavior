# 클릭에서 구매까지: 온라인 쇼핑 행동 패턴 분석

UCI와 RetailRocket을 활용한 소비자 행동 비교와 관련 요인 분석  
**이일우 · 정서진** | 21501755 – AI and Data Analysis Practice · Final Tutorial

- **공개 웹 튜토리얼:** [https://ilwoo-maker.github.io/](https://ilwoo-maker.github.io/) *(상단에서 `결과 중심(0개)` · `핵심 코드(18개)` · `전체 코드(38개)` 보기 전환 지원)*
- **최종 Notebook:** [`final_shopping_tutorial_v3.ipynb`](./final_shopping_tutorial_v3.ipynb)
- **Google Colab 실행:** [Colab에서 바로 열기](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/final_shopping_tutorial_v3.ipynb)

---

## 프로젝트 한눈에 보기

*"상품을 많이 둘러보고, 다시 방문하고, 주말에 들어온 손님이 더 잘 살까?"*  
서로 다른 두 온라인 쇼핑 데이터를 나란히 열어 보니 재방문 구매율이 정반대로 갈렸고(UCI 신규 우위 vs 리테일로켓 재방문 약 3.6배), 주말에 더 잘 산다는 직관도 그대로 통하지 않았습니다.  
이 튜토리얼은 **데이터 구조 정렬 → 이탈·유입 경로 통제 → 다중 세션 여정 추적 → 시간 변수 누수·평가 지표 엇갈림·측정 정의 착시 점검**까지 전 과정을 재현 가능한 코드와 쉬운 설명으로 안내하는 독립 완결형(Self-contained) 자료입니다.

## 분석 데이터 비교

| 데이터셋 | 원본 구조 | 분석 단위 (세션) | 전체 구매율 | 주요 특징 |
|:--|:--|:--|:--|:--|
| **UCI Online Shoppers** | 방문 요약표 (`12,330행 · 18열`) | 제공 세션 `12,330건` | `15.47%` | 1인 1세션 정제 표본, 이탈률·유입 경로·월 포함 |
| **RetailRocket** | 이벤트 로그 (`2,756,101건`) | 30분 초과 세션화 `1,761,675건` | `0.8116%` | 고유 방문자 `1,407,580명`, 반복 방문·상품·장바구니 로그 |

## 4가지 연구 질문과 핵심 발견

| 연구 질문 | 결론 | 핵심 근거 |
|:--|:--|:--|
| **많이, 오래 보면 잘 살까?** | **조건부 YES** | `views >= 1`에서 양의 관계가 관찰됐지만 `21회+` 구간 내에서도 조회 간격(`61.69% vs 1.50%`)·반복 조회(`33.89% vs 3.03%`)에 따라 크게 갈렸습니다(비교 집단 구매 6건·5건). 한편 리테일로켓 조회 0회 세션(`0.335%`)이 전체 구매의 **`10.39%`**(`1,485/14,297건`)를 차지했습니다. |
| **재방문자가 더 잘 살까?** | **데이터에 따라 다름** | **UCI**는 재방문 내부 고이탈(`24.68% vs 4.49%`)·저전환 유입 편중과 맞물려 **신규가 높았습니다**(`24.91% vs 13.93%`, 단계별 통제 OR `0.488 → 0.691`). **리테일로켓**은 `6시간 미만` 복귀(`3.820%`)·이전 조회 상품 재조회(`2.241% vs 1.080%`)·구매 상품의 이전 이력(합집합 `41.8%`)과 맞물려 **재방문이 약 3.6배 높았습니다**(`0.53% vs 1.91%`). |
| **주말에 더 잘 살까?** | **일관된 주말 우위 미확인** | 다른 변수 통제 후 **UCI**는 통계적 유의성이 확인되지 않았고(`OR = 1.074, p = 0.2338`), **리테일로켓**은 방문자 군집 SE 통제 모형(`OR = 0.741, p < 0.001`)과 별도의 UTC `±8시간` 시차 민감도 분석에서도 평일 우위가 유지됐습니다. |
| **모델은 무엇으로 구매를 맞힐까?** | **탐색 행동이 유용 · 조건별 상이** | 시간 변수를 `duration_s → view_span_s`로 교체하자 HistGB `ROC-AUC`가 `0.9773 → 0.7753`으로 내려왔습니다. **UCI**는 `D+`에서 `Test AP`가 `0.3014 → 0.3818`로 올랐지만 **리테일로켓** `B→D→D+`에서는 `CV AP`·`Test ROC-AUC` 상승과 달리 `Test AP`가 `0.0773 → 0.0681 → 0.0585`(`-24.3%`)로 하락했고 `D++`에서 `0.3270`을 기록했습니다. 중앙값 이하 구매 `40/41건(97.6%)`이 단일 조회여서 `view_span_s` 평균 `0.4초`는 실제 결제 시간이 아님도 확인했습니다. |

## 튜토리얼 구성 (라이브 장별 바로가기)

1. [1장. 우리가 이 주제에서 출발한 이유](https://ilwoo-maker.github.io/#top) — 일상 직관의 반전, 이커머스·데이터 사이언스 관점
2. [2장. 데이터 수집, 세션 정렬, 데이터 구성의 차이](https://ilwoo-maker.github.io/#data-prep) — 30분 초과 세션화, 방문자 군집 SE, `log2(1+x)`·`log1p(x)` 원칙
3. [3장. 많이 보는 것만으로 충분할까? 탐색의 양과 질](https://ilwoo-maker.github.io/#axis1-exploration) — 조회 0회 구매 기여도(`10.39%`), 조회 간격·반복 조회 비교
4. [4장. 재방문자는 정말 더 잘 살까?](https://ilwoo-maker.github.io/#axis2-history) — 층화·민감도 점검, UCI 단계별 통제(`Other` 통합 MLE), 리테일로켓 재방문 여정
   - [4.5절. 주말에 정말 더 잘 살까?](https://ilwoo-maker.github.io/#confounding-weekend) — 다변량 통제 OR, UTC `±8시간` 점검, 4.6 Holm 다중검정 보정
5. [5장. 머신러닝으로 구매 여부 예측하기](https://ilwoo-maker.github.io/#axis3-ml) — 시간 누수 진단, 입력 확장(`20개` 비교), 순열 중요도, 예측 점수별 프로파일
6. [6장. 결론, 실무 실험 아이디어, 한계, 참고자료](https://ilwoo-maker.github.io/#conclusion) — 질문별 요약, ITT A/B 테스트 설계, 해석 한계, 외부 참고자료 `21선`

## 저장소 구성 및 재현 방법

| 파일 | 설명 | Colab 바로가기 |
|:--|:--|:--|
| `final_shopping_tutorial_v3.ipynb` | **최신 최종 튜토리얼** (`86셀` · 그래프 `13개` · 실행 결과 저장 · 오류 `0건`) | [Colab에서 열기](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/final_shopping_tutorial_v3.ipynb) |
| `scripts/build_html.py` | 표준 라이브러리만 사용하는 정적 HTML 튜토리얼 변환 스크립트 (코드/표 접기 · 3단계 보기 모드) | — |
| `final_shopping_tutorial_refined_v2.ipynb` | 이전 기준본 노트북 (보존용) | [Colab에서 열기](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/final_shopping_tutorial_refined_v2.ipynb) |
| `experiments/deep_dive_exploration.ipynb` | 선행 심화 탐색 노트북 (보존용) | [Colab에서 열기](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/experiments/deep_dive_exploration.ipynb) |

- **HTML 재생성:** `python scripts/build_html.py final_shopping_tutorial_v3.ipynb index.html`
- **필수 패키지:** `pip install pandas numpy scipy matplotlib scikit-learn jinja2`
- **데이터 관리:** `.gitignore`에 따라 대용량 원본(`data/`, `*.csv`, `*.zip`, `.ttf`)은 저장소에 올리지 않으며, 노트북 실행 시 공식 미러에서 자동 다운로드 후 행·열 수·범주 건수 및 SHA-256 해시를 검증합니다.
