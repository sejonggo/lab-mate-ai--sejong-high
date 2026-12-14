# V16.3 — 보유 시료 기반 탐구 탐색 수정

- 기존 V16.2를 기반으로 수정. MD 재고 및 위치 공개 정책, Claude 설정은 그대로 유지.
- 맞춤 탐색의 선택 시료만 사용 / 모든 선택 시료 포함 기본값을 꺼짐으로 변경. 선택한 시료 중 적어도 하나는 각 후보에 포함해야 한다.
- 물·증류수 추가 확보가 필요한 후보는 별도 옵션에서 허용하고, 미확인 준비물로 표시. 엄격 모드 및 특정 실험 재료 확인 모드에는 적용하지 않는다. 다른 미등록 필수 시료 및 제한 시료는 허용하지 않는다.
- 실험→시료 요청에 맞는 별도 질문을 생성. OpenUI 카드에도 조건부 상태 표시. 검증 실패 이유를 검증 근거 패널에 표시.
- 배포: 압축을 해제하고 내부 전체를 기존 GitHub 저장소 루트에 덮어쓰기. Main file path `LAB MATE AI.py`, Secrets 기존 유지. Reboot 이후 V16.3 확인.
- 검증: `python -m unittest discover -s tests -v` (61개 통과). 실제 Claude API와 Streamlit 브라우저는 미검증. 실제 API 검증은 앱의 AI 실험 도우미 메뉴에 있는 MD 기반 실제 AI 테스트 버튼 이용.
- 등록 시료 조건 충족은 실제 잔량, 기구, 학교 승인이나 과학적 수행 가능성 보장이 아니다.

---

# V16.2 위치 표시 패치

업데이트 후 사이드바에 `위치 표시 패치 V16.2` 및 `위치 표시 가능 41건 / 353건`이 나타납니다. 채팅의 두 글자 시료명 조회와 답변 하단의 로컬 위치 표를 수정했습니다. 이전 MD를 사용하면 경고가 표시됩니다.

# LabMate AI V16 — Markdown Grounded Agent + OpenUI

학교 과학실 재고를 활용하는 학생용 생성형 AI입니다. 기존 Streamlit 앱의 메인 파일 이름(`LAB MATE AI.py`)을 유지합니다.

## 1. 데이터와 안전 범위

- `knowledge/inventory.md`는 원본 `전체 목록` 시트의 개별 등록 기록 353건을 변환한 색인입니다. 국문명·영문명·행 ID·원본 행·일반 후보 구분을 보존합니다. 중복 등록도 유지합니다.
- 일반 후보 24개 기록(14종)과 별도 위치 조회 전용 17개 기록, 총 41건의 위치를 원본에서 복사합니다. 위치 조회 전용은 실험 추천 허용과 별개입니다. 나머지 312개 기록의 위치와 모든 상세 규격, 잔량, 입고일과 비고는 배포용 MD에 넣지 않습니다. 원본 엑셀은 학교에서 별도로 관리합니다.
- 외부 모델에는 353개 행 ID의 범위와 일반 후보의 이름만 전달합니다. 제한/미분류의 상세 이름과 위치는 모델 문맥에서 제외합니다. 학생이 명시한 시료명은 로컬 MD에서 검색할 수 있지만, 위치 조회 전용 정책에도 해당하지 않는 시약 위치는 제공하지 않습니다.
- 추천은 저위험 관찰·비교 주제와 원리 중심입니다. 안전성 인증, 실험 수행 보장, 실제 잔량 확인은 아닙니다. 실제 사용은 학교의 승인 및 안전 조건을 확인해야 합니다.
- 실제 학교 자료로 운영할 경우 GitHub 저장소와 Streamlit 앱을 비공개로 유지하고, 학교 승인 범위에서만 접속을 허용합니다. Claude 이용 조건에 적합한 환경에서 운영합니다.

## 2. 파일 구조

```text
LAB MATE AI.py          # Streamlit 화면
agent.py                # 하네스 로딩, Claude 요청, 검증, 재시도
openui_view.py          # 검증된 결과를 OpenUI Lang 카드로 변환
inventory.py            # 엑셀 변환 및 MD 로더, 검색
verify_live.py          # 실제 API 자동 검증
requirements.txt
AGENTS.md
harness/
  system_prompt.md
  retrieval_rules.md
  experiment_rules.md
  response_rules.md
  safety_rules.md
  selection_rules.md
knowledge/
  inventory.md
tests/
  test_grounding.py
  test_openui.py
  test_missing_regression.py
  test_location_display.py
```

## 3. 기존 GitHub/Streamlit 배포 업데이트

1. ZIP을 압축 해제합니다.
2. `sejonggo/lab-mate-ai--sejong-high` 저장소의 최상위에 압축 해제 폴더의 **내용 전체**를 업로드합니다. `harness/`와 `knowledge/` 폴더 구조를 유지해야 합니다. ZIP 자체를 올리지 않습니다. 기존 `LAB MATE AI.py`와 `requirements.txt`는 교체합니다.
3. 배포용 앱에는 원본 엑셀이 더 이상 필요하지 않습니다. 학교 원본은 외부 저장소가 아닌 승인된 내부 환경에서 관리하세요. GitHub에서 이전에 공개한 민감 정보는 파일 삭제만으로 이력에서 제거되지 않을 수 있습니다.
4. GitHub의 `Commit changes`를 누르고 Streamlit Cloud에서 업데이트를 확인합니다. 필요하면 `Reboot`를 실행합니다. 기존 Main file path `LAB MATE AI.py`와 앱 주소는 유지합니다.
5. 기존 앱의 Settings → Secrets에서 새로 발급받은 유효한 API 키를 최상위 TOML 항목으로 유지합니다.

```toml
ANTHROPIC_API_KEY = "본인의_새로운_API_키"
```

API 키를 GitHub, 소스 코드, 채팅, 캡처 화면에 공개하지 않습니다. 과거에 노출된 키는 폐기하세요.

## 4. 실행 및 갱신 (로컬 Windows)

압축 해제한 프로젝트 폴더를 VS Code에서 연 후:

```powershell
python -m pip install -r requirements.txt
$env:ANTHROPIC_API_KEY = (Read-Host -MaskInput "Claude API Key").Trim()
python -m streamlit run "LAB MATE AI.py" --server.address 127.0.0.1 --server.port 8516
```

원본 엑셀이 바뀌면 로컬에서 아래 명령을 실행하고 생성된 `knowledge/inventory.md`만 교체합니다.

```powershell
python inventory.py "C:\경로\화학물질 재고 목록.xlsx"
```

이때 새 시료가 자동으로 실험 추천 후보가 되지는 않습니다. 일반 후보로 분류할 수 있는 물질 형태는 안전성 검토를 거쳐 정책을 업데이트해야 합니다. 원본 데이터 변경 후 snapshot 테스트와 실제 테스트의 기대값도 조정합니다.

## 5. 맞춤 실험 탐색과 OpenUI

왼쪽 메뉴에서 **맞춤 실험 탐색**을 선택합니다.
- 시료 → 탐구: 검색 가능한 다중 선택에서 일반 시료를 고릅니다. 기본값은 선택한 시료만 사용하며 각 후보에 모든 선택 시료를 포함하는 것입니다. 두 조건은 독립적으로 변경 가능합니다.
- 실험 → 시료: 원하는 실험명을 입력합니다. 안전하게 추천 가능한 경우 근거를 보여주고, 미확인 재료가 있으면 등록 후보와 미확인 항목을 구분합니다. 등록 후보의 과학적 적합성은 보장하지 않습니다.
- 관심 분야 → 탐구: 화학, 생명과학, 물리학, 뇌과학, 융합과학 등으로 후보를 생성합니다.
- 같은 선택 조건에서 후속 질문의 사용자 질문 문맥을 유지하며, 조건 변경 또는 초기화 시 탐색 대화가 초기화됩니다.
- **OpenUI 카드 렌더링 (외부 CDN 사용)** 체크박스를 켜면 실제 `thesysdev/openui` 공식 브라우저 번들의 `Renderer`가 검증된 AI 후보를 OpenUI Lang 카드로 렌더링합니다. 외부 라이브러리 허용 여부를 확인해야 하므로 기본값은 꺼져 있습니다. CDN이 로드되지 않더라도 일반 텍스트 답변이 표시됩니다.
- OpenUI에는 검증된 후보의 제목, 설명, 일반 시료명만 전달합니다. API 키, 원본 재고, 보관 위치는 전달하지 않습니다. LLM이 임의 OpenUI 코드를 생성하는 구조가 아니라 서버가 검증된 구조화 답변으로 OpenUI Lang을 구성하는 안전 중심의 초기 통합입니다. 입력 컨트롤은 기존 Streamlit 위젯을 사용합니다.
- 공식 참조: https://github.com/thesysdev/openui/tree/main/packages/browser-bundle

## 6. 검증

```powershell
python -m unittest discover -s tests -v
python verify_live.py
```

첫 명령은 API 키가 없어도 실제 MD 검색과 모의 모델 응답 검증을 실행합니다. 두 번째는 실제 API 호출을 포함합니다. 배포된 앱의 왼쪽 메뉴 `MD 기반 실제 AI 테스트` 버튼도 같은 실제 테스트를 실행합니다. 무료 요청/토큰 한도에 도달하면 오류가 표시되므로 반복 호출을 삼가세요.

앱의 각 실험 지원 답변 아래 `재고 근거 검증 정보`를 열면 MD의 기록 수, 해시, 실제 처리 경로, 호출 수, 검증된 ID를 확인할 수 있습니다. MD 해시가 바뀌면 기존 대화를 초기화합니다. 위치 조회는 API를 사용하지 않고 MD를 직접 검색합니다.

## 7. 검증의 한계

이 패키지의 로컬 자동 테스트는 실제 MD와 모의 Claude 응답/HTTP를 이용합니다. 실제 Claude API 키가 없는 제작 환경에서 원격 모델 응답이나 Streamlit 브라우저 렌더링은 확인하지 못했습니다. 동일 모델을 별도 검증 호출로 이용하고 Python ID 검사로 위험과 오류를 줄이지만, 모든 필수 물질의 완전성 및 과학적 정확성을 수학적으로 보장하지는 않습니다. 실제 API 테스트를 통과한 후에도 결과를 검토해야 합니다.

## 위치 표시 수정판

시료 검색, 시료 선택 직후, 추천 결과에 원본 위치를 표시합니다. OpenUI 카드 아래의 위치 표는 Streamlit에서 직접 렌더링하며 외부 CDN에는 위치를 전달하지 않습니다. 위치 미기록과 교사 확인 필요를 구분합니다. 재고 원본의 실제 위치는 변경하지 않았습니다. 학교가 승인한 비공개 환경에서 사용하세요.
