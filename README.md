# 클릭에서 구매까지: 온라인 쇼핑 행동 패턴 분석

**UCI와 RetailRocket을 활용한 소비자 행동 비교와 관련 요인 분석**  
이일우 · 정서진 | 21501755 – AI and Data Analysis Practice · Final Tutorial

[![Web Tutorial](https://img.shields.io/badge/Web_Tutorial-Read_Now-2563EB?style=for-the-badge)](https://ilwoo-maker.github.io/)
[![Open In Colab](https://img.shields.io/badge/Colab-Open_Notebook-F9AB00?style=for-the-badge&logo=googlecolab&logoColor=white)](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/final_shopping_tutorial_v3.ipynb)
[![Notebook](https://img.shields.io/badge/Jupyter-Notebook-F37626?style=for-the-badge&logo=jupyter&logoColor=white)](./final_shopping_tutorial_v3.ipynb)

웹 튜토리얼: [https://ilwoo-maker.github.io/](https://ilwoo-maker.github.io/) · 상단에서 결과 중심(0개) / 핵심 코드(18개) / 전체 코드(38개) 보기 전환 지원

---

## 프로젝트 한눈에 보기

> *"상품을 많이 둘러보고, 다시 방문하고, 주말에 들어온 손님이 더 잘 살까?"*

서로 다른 두 온라인 쇼핑 데이터를 나란히 열어 보니 재방문 구매율이 정반대로 갈렸고(**UCI 신규 우위** vs **RetailRocket 재방문 약 3.6배**), 주말에 더 잘 산다는 직관도 그대로 통하지 않았습니다.  
이 튜토리얼은 **데이터 구조 정렬 → 이탈률·유입 경로 등 추가 변수 통제 → 다중 세션 여정 추적 → 시간 변수 누수·평가 지표 엇갈림·측정 정의 착시 점검**까지 전 과정을 재현 가능한 코드와 쉬운 설명으로 풀어낸 독립 완결형(Self-contained) 자료입니다.

![UCI vs RetailRocket 방문 이력별 구매율 비교](./assets/returning_comparison.png)
*▲ 같은 '재방문' 질문이라도 두 데이터의 구매율 방향이 정반대로 갈린다(4.1절). 이 반전을 출발점으로 데이터 구조와 행동 여정을 끝까지 추적했다.*

## 분석 데이터 비교

| 데이터셋 | 원본 구조 | 분석 단위 (세션) | 구매율 | 주요 특징 |
|:--|:--|:--|:--|:--|
| **UCI Online Shoppers** | 방문 요약표<br>(12,330행 · 18열) | 제공 세션<br>12,330건 | **15.47%** | 1인 1세션 정제 표본<br>이탈률·유입 경로·월 포함 |
| **RetailRocket** | 이벤트 로그<br>(2,756,101건) | 30분 초과 세션화<br>1,761,675건 | **0.8116%** | 고유 방문자 1,407,580명<br>반복 방문·상품·장바구니 로그 |

## 4가지 연구 질문과 핵심 발견

| 질문 | 결론 | 핵심 근거 |
|:--|:--|:--|
| **1. 많이, 오래 보면**<br>**잘 살까?** | **조건부 YES** | 조회 1회 이상은 양의 관계이나, 21회+ 구간 내 격차가 컸습니다.<br>**긴 조회 간격**(61.69% vs 1.50%) · **반복 조회**(33.89% vs 3.03%)<br>RetailRocket 조회 0회(0.335%)도 전체 구매의 **10.39%를** 차지 |
| **2. 재방문자가**<br>**더 잘 살까?** | **정반대 결과** | **UCI:** 고이탈·저전환 유입 편중과 맞물려 **신규 우위**(24.91% vs 13.93%)<br>**RetailRocket:** 6시간 미만 복귀·재조회와 맞물려 **재방문 3.6배**(1.91% vs 0.53%) |
| **3. 주말에**<br>**더 잘 살까?** | **우위 미확인** | **UCI:** 변수 통제 후 통계적 유의성 미확인 (OR = 1.074, p = 0.2338)<br>**RetailRocket:** 방문자 군집 SE 통제 모형(OR = 0.741)에서 **평일 우위**<br>별도의 UTC ±8시간 시차 민감도 분석에서도 평일 우위 방향 유지 |
| **4. 모델은 무엇으로**<br>**구매를 맞힐까?** | **탐색 중심** | 방문 특성보다 탐색 행동의 분류력이 높았습니다.<br>`duration_s` → `view_span_s` 교체 시 ROC-AUC **0.9773 → 0.7753**<br>변수 확장 효과는 데이터와 지표(ROC-AUC vs AP)에 따라 엇갈렸습니다. |

<details>
<summary>세부 통계 검증 수치 및 해석 주의사항 보기</summary>

- **Q1 (탐색의 양과 질):** RetailRocket 21회 이상 구간 내 조회 간격 비교(61.69% vs 1.50%, 비교 집단 구매 6건)와 동일 상품 반복 조회 비교(33.89% vs 3.03%, 비교 집단 구매 5건)는 소표본 불확실성을 함께 해석해야 합니다. 조회 0회 세션은 전체의 0.335%(5,894 / 1,761,675건)이지만 전체 구매의 10.39%(1,485 / 14,297건)를 차지했습니다.
- **Q2 (재방문 역전):** UCI는 재방문 내 고이탈 비중(24.68% vs 4.49%)·저전환 유입 편중과 맞물렸으며, 단계별 다변량 통제 후 재방문 오즈비(OR)가 0.488 → 0.364 → 0.587 → 0.691로 완화됐으나 최종 모형에서도 신규보다 낮았습니다. RetailRocket은 6시간 미만 복귀 3.820%, 이전 조회 상품 재조회 2.241% vs 1.080%, 구매 상품 중 이전 조회·장바구니 이력 보유 비중은 합집합 41.8%였습니다.
- **Q3 (주말 효과):** UCI 다변량 통제 OR = 1.074 (p = 0.2338). RetailRocket 방문자 군집 SE 통제 OR = 0.741 (p < 0.001)이며, 별도로 수행한 UTC ±8시간 시차 민감도 분석에서도 단순 구매율 기준 평일 우위 방향이 유지됐습니다.
- **Q4 (머신러닝 검증):** 시간 변수를 `duration_s`에서 `view_span_s`로 교체하자 HistGB ROC-AUC가 0.9773 → 0.7753으로 내려왔습니다. 입력 변수 조합은 **C**(방문 특성), **B**(탐색 행동), **D**(공통 4변수: C+B), **D+**(데이터별 고유 변수 추가), **D++**(RetailRocket 장바구니 추가 여부 포함) 기준입니다. UCI는 D → D+에서 Test AP가 0.3014 → 0.3818로 상승한 반면, RetailRocket B → D → D+에서는 CV AP·Test ROC-AUC 상승과 달리 Test AP가 0.0773 → 0.0681 → 0.0585(-24.3%)로 하락했고 D++에서 0.3270을 기록했습니다. 또한 예측 점수 중앙값 이하 구매 41건 중 40건(97.6%)이 단일 조회여서 `view_span_s` 평균 0.4초는 실제 결제 소요 시간이 아님을 확인했습니다.

</details>

## 튜토리얼 구성 (라이브 장별 바로가기)

1. [1장. 우리가 이 주제에서 출발한 이유](https://ilwoo-maker.github.io/#top) — 일상 직관의 반전, 이커머스·데이터 사이언스 관점
2. [2장. 데이터 수집, 세션 정렬, 데이터 구성의 차이](https://ilwoo-maker.github.io/#data-prep) — 30분 초과 세션화, 방문자 군집 SE, `log2(1+x)`·`log1p(x)` 원칙
3. [3장. 많이 보는 것만으로 충분할까? 탐색의 양과 질](https://ilwoo-maker.github.io/#axis1-exploration) — 조회 0회 구매 기여도(10.39%), 조회 간격·반복 조회 비교
4. [4장. 재방문자는 정말 더 잘 살까?](https://ilwoo-maker.github.io/#axis2-history) — 층화·민감도 점검, UCI 단계별 통제(`Other` 통합 MLE), 리테일로켓 재방문 여정
   - [4.5절. 주말에 정말 더 잘 살까?](https://ilwoo-maker.github.io/#confounding-weekend) — 다변량 통제 OR, UTC ±8시간 점검, 4.6 Holm 다중검정 보정
5. [5장. 머신러닝으로 구매 여부 예측하기](https://ilwoo-maker.github.io/#axis3-ml) — 시간 누수 진단, 입력 확장(20개 비교), 순열 중요도, 예측 점수별 프로파일
6. [6장. 결론, 실무 실험 아이디어, 한계, 참고자료](https://ilwoo-maker.github.io/#conclusion) — 질문별 요약, ITT A/B 테스트 설계, 해석 한계, 외부 참고자료 21선

## 저장소 구성 및 재현 안내

| 파일 | 설명 | Colab 바로가기 |
|:--|:--|:--|
| `final_shopping_tutorial_v3.ipynb` | **최신 최종 튜토리얼** (86셀 · 그래프 13개 · 실행 결과 저장 · 오류 0건) | [Colab에서 열기](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/final_shopping_tutorial_v3.ipynb) |
| `scripts/build_html.py` | 표준 라이브러리만 사용하는 정적 HTML 튜토리얼 변환 스크립트 (코드/표 접기 · 3단계 보기 모드) | — |
| `assets/returning_comparison.png` | README 요약용 대표 차트 (4.1절 재방문 구매율 비교) | — |
| `final_shopping_tutorial_refined_v2.ipynb` | 이전 기준본 노트북 (보존용) | [Colab에서 열기](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/final_shopping_tutorial_refined_v2.ipynb) |
| `experiments/deep_dive_exploration.ipynb` | 선행 심화 탐색 노트북 (보존용) | [Colab에서 열기](https://colab.research.google.com/github/ilwoo-maker/AI-Data-Analysis---Online-Shopping-Behavior/blob/main/experiments/deep_dive_exploration.ipynb) |

- **원본 데이터 자동 확보 및 무결성 검증:** `.gitignore`에 따라 대용량 원본(`data/`, `*.csv`, `*.zip`, `.ttf`)은 저장소에 올리지 않으며, 노트북 실행 시 공식 미러에서 자동 다운로드 후 행·열 수·범주 건수 및 SHA-256 해시를 검증합니다.
- **실행 환경 자동 준비:** Google Colab 또는 로컬 Jupyter에서 위에서 아래로 순차 실행하면 한글 글꼴(`Noto Sans KR`)까지 자동 등록됩니다.
- **결과 보존:** 86개 셀의 실행 결과와 그래프 13개가 노트북에 저장되어 있어 재실행 없이 바로 확인할 수 있습니다.

```bash
pip install pandas numpy scipy matplotlib scikit-learn jinja2
python scripts/build_html.py final_shopping_tutorial_v3.ipynb index.html
```
