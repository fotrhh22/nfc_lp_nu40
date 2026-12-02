# NFC LP Table

NU40DK + ILI9341 + RC522 + DFPlayer Mini용 독립 LP 플레이어 프로젝트입니다.
기존 TFT 가사 데모·가사 편집기·AAF 도구는 포함하지 않습니다.
이 폴더 전체를 옮겨도 원래 프로젝트의 파일을 읽지 않습니다.

## 주요 기능

- NFC 스티커의 UID를 미리 등록한 곡/음원 번호/커버와 연결
- 앨범 커버·노래 제목·가수·진행 상태·음량 표시
- 실제 MP3 분석에 기반한 선형 크기 스펙트럼 20대역 막대
- 물리 버튼 P1.05로 재생/일시정지, P1.06/07로 음량 조절 (TFT 터치 미사용)
- UID 인식 시 커버·곡명을 표시하고 재생 버튼 입력 대기 (자동 재생 없음)
- 재생 전 마지막 UID 인식 후 1분간 재인식이 없으면 선택 초기화 및 기본 화면 복귀
- 재생 중 한 바퀴 분량의 모터 스텝 + 0.3초 동안 UID 재인식이 없으면 음악·모터 정지; 일시정지 중 선택 유지
- 다른 등록 UID 인식 시 기존 재생을 정지하고 새 곡 선택 후 버튼 입력 대기
- 곡 종료 시 선택과 진행 위치를 초기화하고 텍스트 기본 화면으로 복귀
- 미등록 UID는 표시/출력하고 재생하지 않음
- 이전/다음 곡·셔플·반복 버튼 없음

개인 음원·커버·UID 카탈로그와 생성된 펌웨어·프리뷰·빌드·복구 파일은 저장소에 포함하지 않습니다.
2026-12-02 수정본 `0xb4c8736c`를 NU40에 업로드했습니다. 사용자가 화면 표시·회전 유지·LP 제거 시 음악/모터 정지를 확인했습니다. 실제 RPM·장시간 발열은 별도 측정 대상입니다.

## 폴더

```
firmware/lp_player/        업로드할 lp_player.ino + lp_assets.h
projects/lp-player/
  catalog.json            모든 UID와 곡 등록표
  covers/                 앨범 커버 원본
  audio/                  원본 음원
  sd-card/mp3/             microSD에 복사할 0001.mp3, 0002.mp3...
  preview/                화면 PNG·동작 GIF
  build/                  컴파일 결과·로그
projects/recovery/        기존 설치 펌웨어 복구용 바이너리(런타임 미사용)
tools/lp-player/           화면·재생 상태·오디오·모터·스펙트럼 원본
tools/*lp*                등록·생성·검사·테스트·프리뷰·컴파일 도구
tests/                    신호 분석·UID·버튼·오디오·렌더링 검증
config/                   배선 정보와 복수 등록 예시
```

생성된 .ino/.h를 직접 고치면 다음 생성 때 덮어씁니다. 원본은 tools/lp-player/
아래에서 수정하고 다시 생성하세요. 커버·스펙트럼·등록표 변경은 기존 출력물을
무효화하며, lp:check가 최신 여부를 검사합니다.

## Clone한 뒤 받은 펌웨어만 컴파일

동료가 받은 `firmware/lp_player/lp_player.ino`와 `lp_assets.h`는 같은 폴더에
두고 Arduino IDE에서 NU40DK nRF52840 보드를 선택해 검증하면 됩니다.
Arduino IDE 또는 CLI, NUCODE NU40 보드 패키지와 Adafruit GFX Library,
Adafruit ILI9341, Adafruit BusIO, MFRC522 라이브러리는 컴퓨터마다 설치해야 합니다.
이 경로에는 Python, 원본 음원·커버·개인 카탈로그가 필요하지 않습니다.
정확한 절차는 `firmware/lp_player/README.md`를 참고하세요.

Node.js가 설치되어 있으면 `npm run lp:compile`도 가능합니다.
로컬 `validation.json`이 없는 clone에서는 두 파일의 패키지 ID를 확인해 컴파일합니다.
검사 파일이 있는 원본 작업 환경에서는 기존 전체 최신성 검사를 유지합니다.
펌웨어를 새로 생성하려면 별도로 원본 미디어와 Python 생성 환경이 필요합니다.


## 개발 환경

현재 macOS 기준입니다. Python 3.11+, Node.js 18+, ffmpeg/ffprobe, C++ 컴파일러,
Arduino CLI와 NU40DK 코어(nucode:nrf52:nu40dk)가 필요합니다. Python 환경은 이
프로젝트 안에 새로 만듭니다. 기존 프로젝트의 .venv는 사용하지 않습니다.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r tools/lp-player/requirements-lock.txt
arduino-cli lib install 'Adafruit GFX Library' 'Adafruit ILI9341' MFRC522@1.4.12
```

이미 설치된 NU40 코어/Arduino 라이브러리 같은 시스템 개발 도구는 공유할 수
있습니다. 에셋 생성 시 macOS의 Apple SD Gothic Neo/Menlo 폰트를 사용합니다.
생성된 펌웨어에는 글자/이미지가 포함되므로 실행 시 폰트 파일은 필요 없습니다.

## 곡 추가

새로 clone한 경우 등록표는 첫 `lp:add` 실행 시 생성됩니다. 최소 한 곡을 등록한 뒤
생성·테스트·컴파일하세요. 음원과 커버는 직접 준비해야 합니다.

아래 UID와 파일 경로를 실제 값으로 바꾸세요.

```sh
npm run lp:add -- \
  --id song-two \
  --uid 04AABBCCDDEEFF \
  --audio "/absolute/path/song.mp3" \
  --cover "/absolute/path/cover.jpg" \
  --title "노래 제목" \
  --artist "가수명"
npm run lp:list
```

원본 파일을 전용 audio/covers 폴더에 복사하고, 다음 빈 MP3 번호를 배정합니다.
UID·곡 ID·번호 중복을 확인하며, 기존 곡 수정은 --replace를 명시해야 합니다.
등록표 백업이 자동 생성되고 원본 음원/이미지는 이동·삭제하지 않습니다.
별도 기기 등록 메뉴는 없으며 제작 전에 PC에서 등록하는 구조입니다.

## 생성·검증·컴파일

프로젝트 최상위에서 실행합니다.

```sh
npm run lp:generate
npm run lp:test
npm run lp:preview
npm run lp:compile
```

`npm run lp:sd`는 생성과 함께 SD 복사용 mp3 폴더를 로컬에 준비합니다.
DFPlayer 전원을 끄고 microSD를 컴퓨터 카드리더기에 연결한 뒤,
sd-card/mp3 폴더를 FAT16/FAT32 카드 최상위로 직접 복사하세요.
어떤 도구도 물리 SD를 자동 포맷/복사하거나 보드에 자동 업로드하지 않습니다.

업로드는 별도로 요청/실행하며, 연결된 대상과 복구 경로를 먼저 확인해야 합니다.
기존 장치 설치본의 복구 zip과 기록은 원래 로컬 작업 폴더의 projects/recovery/에
보존되어 있으며 Git 저장소에는 포함하지 않습니다.

## 하드웨어 검증 범위

프리뷰는 펌웨어와 같은 C++ 렌더러의 결과지만 실제 TFT 속도/소리를 검증하지
않습니다. 스펙트럼은 MP3를 미리 FFT 분석한 데이터이며 실시간 DFPlayer 출력 측정이
아닙니다. 진행 시각은 UART 명령 시각 기준 추정으로 실제 오디오 지연은 확인이
필요합니다. 곡별 커버/스펙트럼은 Flash 용량을 사용하므로 5~6곡 실제 데이터를
넣은 뒤 최종 용량을 확인하세요. 배선은 docs/WIRING.md를 보세요.

일시정지 후 LP만 제거하는 상황은 별도 유무 센서 없이 구분할 수 없습니다.
DFPlayer의 SD 재생 완료·오류·SD 제거 응답을 처리하며, 등록된 음원 길이 기준 정지도 보조 수단으로 유지합니다.
모터 핀은 P1.08~P1.11이며 정지 시 코일을 해제합니다. 회전 중 RFID 진단 로그도 지원합니다.
실제 모터 속도·부하·NFC 인식·DFPlayer 응답 번호는 하드웨어에서 검증해야 합니다.

## 작업 파일 관리

펌웨어 핀은 `config/hardware.json`, 배선은 `docs/WIRING.md`에서 관리합니다.
새 버전마다 생성 스크립트와 결과 폴더를 추가하지 않고 기존 파일을 수정합니다.
설계는 `projects/lp-player/design/current/`, 배선 그림·Word는 `design/wiring-review/`에 둡니다.
이전 CAD 백업은 정리했으며, 재생성 원본은 `design/reference/`에 유지합니다.
검증용 G-code·렌더링 중간물은 임시 폴더에서 만들며, 개인 음원·커버·카탈로그·복구본은 보존합니다.

선택적인 Mac USB PCM 시험 모드는 `docs/USB_PCM.md`를 참고하세요.

## 모터 가속 시험

기본 명령 속도는1.8RPM 출발 → 초당2RPM씩 가속 →7.3RPM 유지입니다.
`config/hardware.json`의 `motorStartRpm`, `motorTargetRpm`,
`motorAccelerationRpmPerSec`, `motorHalfStepsPerRevolution`에서 설정합니다.
변경 후 `npm run lp:generate`, `npm run lp:test`, `npm run lp:compile`을 실행합니다.
생성된 `.ino`를 직접 수정하지 않습니다. 현재 기본 목표는7.3RPM이며 실물 부하 시험은 별도입니다.

시리얼 명령 `m`은 명령 milliRPM(1000=1RPM), 목표값, 가속 여부, 스텝 수,
100µs 초과 지연 횟수, 최대 지연, timingFault를 출력합니다. 실측 RPM이나 탈조
감지값이 아닙니다. 전용 TIMER4를 사용하며 다른 라이브러리가 공유하면 안 됩니다.
타이머가 한 스텝 이상 늦으면 코일을 끄고 정지합니다. pause/stop/error도 즉시
코일을 해제합니다. 재생 중 NFC 공백은 한 바퀴 분량의 명령 스텝과 0.3초 여유까지 허용합니다.

동료 실물 시험은 [남은 작업](docs/NEXT_STEPS.md)의 모터 절차를 따릅니다.
2026-12-02 사용자가 화면·회전 유지·LP 제거 정지를 확인했습니다. 실측 RPM·장시간 발열·모든 태그 검증은 별도로 남아 있습니다.

## 최신 출력 및 조립 자료

- [출력 ZIP](projects/lp-player/design/current/print.zip): 개별 출력3MF/STL과 안내.
- [조립 설명서](projects/lp-player/design/current/조립설명서.docx)
- [내부 확인](projects/lp-player/design/current/internal.3mf) · [케이스만 확인](projects/lp-player/design/current/case-only.3mf)
- [전체 조립](projects/lp-player/design/current/assembled.3mf) · [LP 포함 완성 모습](projects/lp-player/design/current/finished-with-lp.3mf)
- [최신 배치도](projects/lp-player/design/current/배치도.png) · [배치 상세](projects/lp-player/design/current/배치_상세설명.docx)
- [최종 부품 목록](projects/lp-player/design/current/최종_부품목록.md)

확인용3MF는 직접 출력하지 않습니다. 실제 출력은 ZIP 안의 개별 파일을 사용합니다.
원본 `RFIDRecordPlayer.3mf`와 핀맵 사진도 참조용으로 공유합니다.
상위 `배치도.png`는 사용자 제공 원본이며 최신 배치는 위 current 경로를 사용합니다.
이전 버전·압축 해제 사본·개인 음원·커버·카탈로그는 계속 Git에서 제외합니다.
