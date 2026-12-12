# EM PEER:LY 우리 한의원에 놓아보기 — 웹 AR v2 (아스 v3 모델 적용)

12월 20일 설명회 시연용. 스마트폰에서 EM PEER:LY를 돌려 보고, 진료실 바닥에 트롤리 포함 모델을 실제 크기로 놓아보는 웹 페이지입니다.
지금 들어 있는 3D는 **아스 v3 모델**(전선 제거, 실측 전 추정값 포함)입니다. 다음 버전도 같은 파일명으로 덮어쓰면 됩니다.

## 1. 폴더 구성

```
peerly-ar/
├─ index.html              체험 페이지 (한 파일)
├─ models/
│  └─ peerly-cart.glb      트롤리 포함 — 아스 v3.1(외장 색을 차갑게 조정), 3.87 MB (본체 단독은 원장님 결정으로 제외: 본체만 따로 두는 경우가 없음)
├─ vendor/
│  ├─ model-viewer.min.js  Google model-viewer 4.4.0 (three.js 포함 번들)
│  └─ qrcode.js            QR 생성 (PC 화면에 휴대폰용 QR 표시)
├─ tools/make_models.py    v1 임시 모형 생성 스크립트 (예비용)
└─ LICENSES/               오픈소스 라이선스 원문
```

외부 서버 호출은 Google Fonts(글꼴) 하나뿐입니다. 막혀 있어도 기본 글꼴로 정상 작동합니다.

## 0. 공개 주소

**https://yeonhwa94.github.io/peerly-ar/** (GitHub Pages, main 브랜치)

휴대폰용 QR: `assets/qr.png` (스캔 확인 완료)

## 2. 구동법

AR은 **https 주소**에서만 켜집니다. 그리고 안드로이드의 Scene Viewer는 구글 서버가 GLB 파일을 직접 받아 가므로 **로그인 없이 열리는 공개 주소**여야 합니다.

### PC에서 화면만 확인 (AR 없음)
```bash
cd peerly-ar
python3 -m http.server 8000
# 브라우저에서 http://localhost:8000
```

### 휴대폰 AR 시연용 무료 배포 (택1, 모두 무료 요금제로 충분)
- **GitHub Pages**: 저장소에 이 폴더 내용을 그대로 올리고 Settings → Pages → Branch `main` / `root` 선택 → `https://<계정>.github.io/<저장소>/`
  - 무료 계정은 저장소가 공개여야 Pages가 켜집니다. 공개 저장소에 올라가는 것은 임시 모형·페이지뿐이고, 원본 사진은 들어 있지 않습니다.
- **Netlify Drop**(app.netlify.com/drop): 폴더를 끌어다 놓으면 바로 https 주소가 나옵니다.
- **Cloudflare Pages**: Direct Upload로 폴더 업로드.

주소가 정해지면 PC에서 그 주소를 열면 화면 오른쪽에 **휴대폰용 QR**이 자동으로 뜹니다. 그 QR을 다른 폰으로 스캔해 다시 열어 확인합니다.

> claude.ai 아티팩트 미리보기 안에서는 보안 정책상 카메라·AR이 막혀 있어 3D 회전과 치수표만 됩니다. (페이지가 스스로 안내 문구를 띄움)

## 3. 모델 교체 위치

1. 아스의 최종 파일을 **같은 파일명**으로 `models/`에 덮어씁니다: `peerly-cart.glb`
2. 아이폰용 USDZ
   - 새 USDZ가 있으면 같은 이름으로 덮어쓰기 (`peerly-cart.usdz`, `peerly-body.usdz`). 무료 변환: Blender에서 USD로 내보낸 뒤 Apple Reality Converter(맥)로 USDZ 저장.
   - 새 USDZ를 못 만들었으면 **옛 USDZ를 그대로 두면 안 됩니다** (아이폰에서 임시 모형이 뜸). `index.html` 안의 `MODELS` 설정에서 `usdz: ''`로 바꾸세요. 그러면 model-viewer가 GLB를 아이폰에서 자동 변환해 띄웁니다.
3. 실측이 끝나면 상단 배지 "크기 참고용 시안 · 실측 전"을 수정합니다. (치수표와 치수 표시는 원장님 결정으로 페이지에서 뺐음 — 치수를 따로 알려 줄 필요 없음)
4. 웹에서는 크기를 다시 맞추지 않습니다. GLB는 반드시 **단위 m, Y축 위, 정면 +Z, 원점 = 바퀴 접지면 중앙**(본체 단독은 받침발 바닥 중앙)이어야 실제 크기로 놓입니다. 화면 오른쪽 위 치수 표시(가로×깊이×높이 mm)는 GLB에서 직접 읽은 값이라 교체 후 바로 검산할 수 있습니다.

`index.html` 스크립트 맨 위:
```js
const MODELS = {
  cart: { glb: 'models/peerly-cart.glb', usdz: 'models/peerly-cart.usdz', ... },
  body: { glb: 'models/peerly-body.glb', usdz: 'models/peerly-body.usdz', ... }
};
```

## 4. 구현 방식 (공개 소스 비교 결과)

| 후보 | 판단 |
|---|---|
| **Google model-viewer** (github.com/google/model-viewer) | **채택.** 웹 컴포넌트 하나로 3D 회전·확대 + 안드로이드 WebXR/Scene Viewer + 아이폰 Quick Look을 모두 처리. `ar-scale="fixed"`로 크기 고정, `ar-placement="floor"`로 바닥 배치. |
| three.js + WebXR 직접 구현 | 아이폰 Safari가 WebXR AR을 지원하지 않아 결국 Quick Look을 따로 붙여야 함. 시연 일정상 불리. |
| 8th Wall 등 상용 WebAR | 유료·계정 필요. 사전 보고 대상이라 제외. |

적용 설정: `ar-modes="webxr scene-viewer quick-look"` + **안드로이드는 자체 '탭해서 놓기' AR(`ar.js`)**, `ar-scale="fixed"`, `ar-placement="floor"`.
- 안드로이드: 2026-12-12 갤럭시 두 대(5년 된 폰, 2년 된 폰) 모두 Scene Viewer가 튕겨서 **브라우저 AR(WebXR)을 먼저** 쓰도록 최종 변경. WebXR이 안 되는 폰만 Scene Viewer로 넘어감. (이전 기록:) Google Scene Viewer(구글 앱의 AR 화면)를 먼저 씀. 2026-12-12 갤럭시 실기기에서 WebXR(페이지 안 AR)로는 바닥에 놓을 때 모델이 금방 사라지는 현상이 있어 순서를 바꿈. 은아 갤럭시는 Chrome에서도 Scene Viewer가 튕김(구글 샘플 모델도 동일 → 기기·구글 앱 쪽 문제). 그래서 Scene Viewer가 실패하면 브라우저 AR(WebXR)로 자동 전환하고, 그 휴대폰에서는 다음부터 바로 WebXR로 열리게 기억함(localStorage `peerly-ar-webxr`). 주소에 `resizable=false`가 붙어 크기 확대·축소가 막힘.
- 아이폰 Safari: Quick Look으로 열림. `allowsContentScaling=0`이 붙어 크기 고정.

## 4-1. 안드로이드 '탭해서 놓기' AR (ar.js)
- 갤럭시에서 model-viewer 기본 WebXR은 장비를 끌어서 옮기기가 어려워, three.js 공식 예제(webxr_ar_hittest) 방식으로 따로 만듦.
- 바닥에 금색 동그라미가 뜨고, 원하는 자리에서 화면을 누르면 그 자리에 놓임. '다시 놓기', ⟲ ⟳(15°) 버튼, ✕ 닫기.
- 페이지가 열릴 때 모델을 미리 불러 둬서 버튼을 누르면 바로 카메라가 켜짐. 실패하면 model-viewer 기본 AR로 자동 전환.
- 사용: three.js 0.183.2 (MIT, `vendor/three/`), GLTFLoader·RoomEnvironment·BufferGeometryUtils·SkeletonUtils(three.js examples, MIT).
- 모델 교체 시 `models/peerly-cart.glb`만 바꾸면 ar.js도 같은 파일을 씀.

## 5. 테스트 결과 (2026-12-12)

| 항목 | 결과 | 방법 |
|---|---|---|
| 트롤리 모형 외곽 치수 | 450 × 500 × 1,085 mm (가로×깊이×높이) ✅ | GLB 바운딩 박스 계산 + 페이지 표시값 |
| 본체 모형 외곽 치수 | 315 × 361 × 245 mm ✅ | 동일 |
| 원점·축 | 바닥면 Y=0, 정면 +Z, 좌우 대칭 ✅ | 좌표 범위 확인 |
| USDZ 패키지 | 오류 0건 ✅ (단위 m, Y-up) | usd-core 26.11 검사기 |
| 3D 회전·확대, 모델 전환 | 정상 ✅ | 헤드리스 Chrome (모바일 390px · PC 1280px) 렌더 |
| 안드로이드 AR 버튼 | 표시됨, Scene Viewer 주소에 `resizable=false` 확인 ✅ | 안드로이드 Chrome 사용자 에이전트 흉내 |
| AR 미지원 환경 | 버튼 숨김 + 안내 문구 + 3D·치수표 유지 ✅ | PC 브라우저 |

### 아스 v3.1 (2026-12-12): 외장 Pearl 색만 따뜻한 톤(0.930, 0.909, 0.910) → 차가운 톤(0.867, 0.921, 0.971)으로 변경. 외곽 450 × 552 × 1,101.5 mm, 좌표·원점 v3와 동일, 검사기 오류 0

### 아스 v3 모델 검산 (2026-12-12)
| 항목 | peerly-cart.glb | peerly-body.glb |
|---|---|---|
| 외곽 (가로×깊이×높이) | 450 × 552 × 1,101.5 mm | 315 × 361 × 245 mm |
| 좌표 범위 (m) | X ±0.225 · Y 0~1.1015 · Z −0.302~+0.250 | X ±0.1575 · Y 0~0.245 · Z ±0.1805 |
| 원점·축 | 바닥 Y=0, 바퀴 접지 범위 X ±0.2105 · Z ±0.2372 좌우·앞뒤 대칭 ✅ | 받침발 접지 X ±0.135 · Z ±0.161 대칭 ✅ |
| 삼각형 / 용량 | 87,808 / 3.87 MB ✅ | 26,908 / 1.19 MB ✅ |
| 투명 재질 | PMMA, BLEND ✅ | 해당 없음 |
| 텍스처 | 화면 396×209, 실버 내벽, 도자 원판 — 사진에서 추출 (사람·일련번호·바코드·배경 없음) | 화면 |
| 웹 표시 | 정상, Scene Viewer 주소 `resizable=false` ✅ | 정상 ✅ |

- 깊이 552 mm는 후면 거치대가 바퀴보다 뒤로 52 mm 나온 값입니다. 원점은 바퀴 중심 그대로라 AR에서 위치가 정확합니다.
- 아이폰용 USDZ는 현재 비워 두었습니다(`usdz: ''`). model-viewer가 GLB를 아이폰에서 자동 변환합니다. 실기기에서 재질이 어색하면 Reality Converter로 USDZ를 따로 만들어 넣습니다.

### 미시험 (실기기에서 꼭 확인)
- [x] **안드로이드 실기기 '탭해서 놓기' AR** (2026-12-12, 갤럭시): 배치 동작 확인. 아이폰보다 크기 정확도는 떨어짐(카메라 한 개로 거리를 재는 안드로이드 AR의 한계) — 바닥을 2.5초 이상 비춘 뒤 놓도록 안내
- [ ] **(이전) 안드로이드 실기기 (Scene Viewer)**: 갤럭시에서 WebXR은 접지는 됐지만 자주 사라지고 이동이 어려워 제외함. Scene Viewer 방식으로 재시험 필요
- [x] **아이폰 실기기** (2026-12-12, 원장님 폰): Quick Look으로 안정적으로 배치·이동 확인. USDZ는 model-viewer 자동 변환 사용
- [x] 갤럭시 기본 카메라 QR → **삼성 인터넷**으로 열리면 구글 AR(Scene Viewer)이 튕김 확인 (구글 샘플 모델도 동일). 삼성 인터넷·카카오톡·네이버·인스타 앱 안 브라우저에서는 상단에 'Chrome으로 열기' 버튼이 자동으로 뜨게 함
- [ ] 'Chrome으로 열기' 버튼으로 넘어간 뒤 Chrome에서 AR 동작 확인
- [ ] 카카오톡 링크 → 외부 브라우저 열기 동작 확인
- [x] 공개 https 주소 개설, PC에서 페이지·3D·자동 QR 표시 확인 (2026-12-12)
- [ ] QR을 다른 폰으로 스캔해 재접속
- [ ] 실측 줄자와 AR 속 크기 대조 (예: 바닥 450 mm 폭)

## 6. 유의 사항
- 지금 모형은 사진 실루엣과 전달 치수로 만든 **임시 형태**입니다. 카트 몸통 270×220, 상판 400·840 mm는 확인 필요 값이고, 도자 280 mm는 모형에 넣지 않았습니다.
- 바퀴 범위만으로 벽·베드와의 간격을 판단하지 않습니다. 후면 도자와 케이블 여유는 별도입니다.
- 원본 사진(화면 반사, 사람, 일련번호, 바코드, 진료실 배경)은 웹과 모델 어디에도 넣지 않았습니다.

## 7. 사용한 오픈소스와 고지
| 이름 | 버전 | 주소 | 라이선스 | 상업 이용·재배포 |
|---|---|---|---|---|
| @google/model-viewer | 4.4.0 | github.com/google/model-viewer | Apache-2.0 | 가능. 라이선스 원문 동봉, 변경 시 표시 |
| three.js (번들 포함) | 0.183.2 | github.com/mrdoob/three.js | MIT | 가능. 저작권 고지 유지 |
| lit (번들 포함) | 3.3.3 | github.com/lit/lit | BSD-3-Clause | 가능. 고지 유지, 이름을 홍보에 쓰지 않음 |
| @monogrid/gainmap-js (번들 포함) | 3.7.5 | github.com/MONOGRID/gainmap-js | MIT | 가능. 고지 유지 |
| qrcode-generator | 1.4.4 | github.com/kazuhikoarase/qrcode-generator | MIT | 가능. 파일 머리 고지 유지 |
| 임시 모형 제작 (페이지에는 미포함) | trimesh 5.2.4 · shapely 2.2.0 · usd-core 26.11 | github.com/mikedh/trimesh · github.com/shapely/shapely · github.com/PixarAnimationStudios/OpenUSD | MIT · BSD-3 · Tomorrow Open Source Technology License | 만든 결과물(GLB/USDZ)에는 제약 없음 |

페이지 하단에 "3D 표시: Google model-viewer (Apache-2.0), three.js (MIT)" 고지를 넣었습니다. 각 라이선스 원문은 `LICENSES/` 폴더에 있습니다. 유료 서비스는 쓰지 않았습니다.
