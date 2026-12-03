# NFC LP Table

### LP로 고르는 크리스마스

듣고 싶은 LP를 올리고, 버튼을 눌러 크리스마스 음악을 재생하는 **NFC 레코드 플레이어**입니다. 레코드를 고르고 바꿔 끼우는 아날로그 감각에 NFC 인식, 앨범 디스플레이와 모터 회전을 더했습니다.

NU40DK가 LP 밑면의 태그를 읽어 곡을 선택하고, DFPlayer Mini가 microSD의 음악을 재생합니다. 화면에는 앨범 커버와 곡 정보, 이퀄라이저 스타일의 애니메이션이 나타납니다. 다른 LP로 바꾸면 음악과 회전이 멈추고 새 앨범이 표시됩니다.

<p align="center">
  <img src="docs/images/christmas-turntable.png" width="480" alt="LP로 고르는 크리스마스: NFC 턴테이블 콘셉트 일러스트">
  <br>
  <sub>부스 소개용 콘셉트 일러스트</sub>
</p>

[사용 방법](#사용-방법) · [시스템 구성](#시스템-구성) · [부품](#사용한-부품) · [배선](#배선도) · [펌웨어 설치](#펌웨어-설치) · [3D 출력](#3d-출력과-조립) · [제작 기록](#제작-기록)

## 사용 방법

**LP 올리기 → 버튼으로 재생 → 바꿔 듣기**

| 해 볼 것 | 플레이어의 동작 |
| --- | --- |
| LP를 올리기 | NFC 태그에 연결된 앨범을 표시하고 재생 버튼을 기다립니다. |
| 재생 버튼 누르기 | 음악과 LP 회전을 시작합니다. |
| 재생 중 같은 버튼 다시 누르기 | 음악과 모터를 일시정지합니다. 다시 누르면 이어 재생합니다. |
| 음량 + / − 버튼 누르기 | 재생 음량을 조절합니다. |
| 다른 LP로 교체하기 | 기존 음악과 회전을 멈추고 새 앨범을 선택합니다. 재생은 버튼으로 시작합니다. |
| 재생 중 LP 들어 올리기 | 한 바퀴 분량의 모터 구동과 인식 여유 동안 태그가 없으면 음악·모터를 정지하고 기본 화면으로 돌아갑니다. |

LP를 올리는 것만으로 자동 재생되지는 않습니다. 일시정지 중에는 곡과 위치를 유지하며, 회전 기반 제거 감지는 동작하지 않습니다. 한 번도 재생하지 않은 선택은 마지막 태그 인식 후 60초가 지나면 해제됩니다.

## 시스템 구성

![NFC 태그에서 NU40, 화면, 오디오와 모터로 이어지는 시스템 구성](docs/images/system-overview.png)

- **인식:** RC522가 태그 UID를 읽으면 NU40가 등록된 곡·앨범 정보와 연결합니다. 태그에는 음원 자체를 저장하지 않습니다.
- **음악:** NU40가 UART로 DFPlayer Mini를 제어하고, DFPlayer가 microSD의 MP3를 스피커로 출력합니다. Spotify 계정이나 네트워크 연결 없이 동작합니다.
- **화면:** 2.8인치 TFT에 앨범 커버·제목·가수·진행 상태·음량을 표시합니다. 막대 애니메이션은 원본 음원을 미리 FFT 분석한 20대역 데이터이며, 실시간 마이크 입력이나 음색 조절 기능은 아닙니다.
- **회전:** ULN2003이 28BYJ-48 모터를 구동합니다. 전용 TIMER4로 스텝을 생성해 화면 전송과 회전 제어를 분리했습니다.
- **제거 감지:** 마지막 UID 인식 이후 **4096 하프스텝 + 0.3초 인식 여유**를 기준으로 판단합니다. 고정 8초 타이머가 아니므로 시작 가속도 반영합니다. 회전 센서로 측정한 실제 축 각도는 아닙니다.

기본 모터 명령은 **1.8RPM에서 출발 → 초당 2RPM씩 가속 → 7.3RPM 유지**입니다. 이는 설정값이며 실제 RPM을 측정한 결과는 아닙니다.

## 사용한 부품

| 구분 | 부품 | 수량 | 역할 |
| --- | --- | ---: | --- |
| 제어 | NU40DK / nRF52840 | 1 | 태그·버튼·화면·오디오·모터 제어 |
| 인식 | RC522 RFID 리더 | 1 | LP 태그 UID 읽기, 3.3V |
| 인식 | NFC 태그 | LP당 1 | 곡을 구분하는 식별자 |
| 화면 | 2.8인치 ILI9341 SPI TFT | 1 | 앨범과 재생 상태 표시, 터치 미사용 |
| 오디오 | DFPlayer Mini + microSD | 각 1 | MP3 저장·재생 |
| 오디오 | 스피커 | 1 | DFPlayer SPK1·SPK2 출력 |
| 회전 | 28BYJ-48 5V + ULN2003 | 각 1 | LP 회전 |
| 입력 | 12×12mm 택트 스위치 | 3 | 재생/일시정지, 음량 +/− |
| 배선 | 브레드보드·만능기판·점퍼선·1kΩ 저항 | — | 신호 분기, 버튼 납땜, UART 연결 |
| 전원 | Anker A1665 보조배터리 + USB-C 케이블 | 각 1 | NU40와 화면·오디오 전원 |
| 전원 | 모터용 리튬 배터리 + MT3608 | 각 1 | 별도 모터용 5V 전원 |
| 구조 | PLA 케이스·LP·허브·회전 받침판 | — | 직접 설계·출력한 외장과 회전 구조 |

세부 규격과 구매 수량은 [최종 부품 목록](projects/lp-player/design/current/최종_부품목록.md)을 참고하세요.

## 배선도

아래 그림은 **기능별 연결도**입니다. NU40 헤더의 물리적인 핀 순서나 브레드보드 구멍 위치를 나타내는 도면은 아닙니다. `P0.xx / P1.xx`는 NU40 보드의 핀 표기이며, GPIO 신호는 3.3V입니다.

### 신호 연결

![NU40와 TFT, RC522, 버튼, DFPlayer, 모터 드라이버의 신호 배선](docs/images/wiring-signals.png)

| 모듈 단자 | NU40 연결 | 비고 |
| --- | --- | --- |
| TFT CS / DC / RST | P1.12 / P0.03 / P0.04 | 화면 전용 제어선 |
| TFT SDI·RC522 MOSI | P1.13 | 공유 SPI MOSI |
| TFT SDO·RC522 MISO | P1.14 | 공유 SPI MISO |
| TFT SCK·RC522 SCK | P1.15 | 공유 SPI 클록 |
| RC522 SDA/SS / RST | P0.26 / P0.27 | SDA 표기지만 이 구성에서는 SPI CS |
| 재생·일시정지 버튼 | P1.05 ↔ GND | 내부 풀업 |
| 음량 + / − 버튼 | P1.06 / P1.07 ↔ GND | 내부 풀업 |
| DFPlayer RX | P1.02 TX → 1kΩ → RX | UART 송신 |
| DFPlayer TX | P1.01 RX | UART 수신 |
| ULN2003 IN1 / IN2 / IN3 / IN4 | P1.08 / P1.09 / P1.10 / P1.11 | 모터 제어 |

스피커 두 선은 DFPlayer의 **SPK1과 SPK2**에 연결하며 GND에 연결하지 않습니다. 모터는 기존 5선 플러그를 ULN2003 소켓에 꽂습니다. TFT의 터치용 핀과 RC522의 IRQ는 사용하지 않습니다.

### 전원 연결

![보조배터리와 모터 배터리를 분리한 전원 배선](docs/images/wiring-power.png)

| 전원 | 연결 대상 |
| --- | --- |
| A1665 USB-C 출력 | NU40 USB-C |
| NU40 VBUS 5V | TFT VCC, DFPlayer VCC |
| NU40 3.3V | TFT LED/BL, RC522 VCC |
| 모터 배터리의 보호된 출력 | MT3608 IN+/IN− |
| MT3608 OUT 5V | ULN2003 전원 +/GND |
| 공통 신호 GND | NU40·화면·리더·오디오·버튼·모터 드라이버 |

TFT 전원은 기존 배선 상세 설명서에 명시된 **VCC → VBUS, LED/BL → 3.3V** 구성을 따릅니다. 다른 TFT 모듈로 교체하면 해당 모듈의 전압 조건을 확인해야 합니다. RC522에는 5V를 공급하지 않습니다.

**USB VBUS와 MT3608의 5V 양극 출력을 서로 연결하지 않습니다.** 모터 전력선은 MT3608과 ULN2003 사이에 직접 연결하고, NU40와는 신호 기준 GND를 공유합니다. MT3608은 드라이버 연결 전에 출력이 5V인지 측정합니다.

더 자세한 설명은 [배선 문서](docs/WIRING.md)를 참고하세요. 그림의 신호 핀은 [config/hardware.json](config/hardware.json)을 읽어 생성하며, [.venv Python으로 그림을 다시 만들 수 있습니다](tools/render-lp-docs.py).

## 펌웨어 설치

### 받은 펌웨어를 그대로 컴파일하기

[lp_player.ino](firmware/lp_player/lp_player.ino)와 [lp_assets.h](firmware/lp_player/lp_assets.h)를 **같은 폴더에 함께** 둡니다. 배포된 두 파일을 컴파일하는 데 개인 음원·커버 원본이나 Python은 필요하지 않습니다.

1. Arduino IDE 또는 Arduino CLI를 설치합니다.
2. NUCODE의 **NU40DK nRF52840** 보드 패키지를 설치합니다. 검증한 코어는 `1.0.2`, FQBN은 `nucode:nrf52:nu40dk`입니다.
3. 다음 Arduino 라이브러리를 설치합니다.

   ```sh
   arduino-cli lib install 'Adafruit GFX Library' 'Adafruit ILI9341' 'Adafruit BusIO' MFRC522@1.4.12
   ```

4. Arduino IDE에서 `lp_player.ino`를 열고 NU40DK를 선택해 검증하거나, 프로젝트 루트에서 실행합니다.

   ```sh
   arduino-cli compile --fqbn nucode:nrf52:nu40dk firmware/lp_player
   ```

Node.js가 있으면 `npm run lp:compile`도 사용할 수 있습니다. 로컬 검증 파일이 있는 환경에서는 원본·생성물 최신성을 함께 확인하고, 없는 clone에서는 두 배포 파일의 패키지 ID를 확인합니다.

업로드는 컴파일과 별도입니다. 연결된 보드와 기존 설치본의 복구 경로를 확인한 뒤 수행합니다. 상세 절차는 [펌웨어 안내](firmware/lp_player/README.md)에 있습니다.

### microSD 음원 준비

DFPlayer의 카드에는 `/mp3/0001.mp3`, `/mp3/0002.mp3`처럼 등록표에 대응하는 파일이 있어야 합니다. FAT16/FAT32 카드를 사용하고, DFPlayer 전원을 끈 뒤 카드를 넣거나 빼세요. 태그를 바꿔도 실제 음원이 카드에 없다면 음악을 재생할 수 없습니다.

원본 환경의 `npm run lp:sd`는 **컴퓨터에 복사용 폴더만 준비**합니다. 물리 SD카드 포맷·복사·보드 업로드는 자동 실행하지 않습니다.

## 곡 추가와 개발

원본 음원·커버·UID 등록표는 로컬에서 관리합니다. 생성된 `.ino`와 `.h`를 직접 고치면 다음 생성 때 덮어쓰므로, 동작은 `tools/lp-player/`, 배선은 `config/hardware.json`, 곡은 `projects/lp-player/catalog.json`에서 수정합니다.

<details>
<summary><strong>개발 환경과 곡 등록 명령</strong></summary>

macOS 기준 Python 3.11+, Node.js 18+, ffmpeg/ffprobe, C++ 컴파일러, Arduino CLI 및 위 보드·라이브러리가 필요합니다.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r tools/lp-player/requirements-lock.txt
```

음원과 커버 경로, UID를 실제 값으로 바꿉니다.

```sh
npm run lp:add -- \
  --id christmas-track \
  --uid 04AABBCCDDEEFF \
  --audio "/absolute/path/song.mp3" \
  --cover "/absolute/path/cover.jpg" \
  --title "노래 제목" \
  --artist "가수명"
npm run lp:list
```

등록 도구는 파일을 전용 폴더로 복사하고 다음 MP3 번호를 배정합니다. UID·ID·번호 중복을 검사하며 기존 곡 교체에는 `--replace`가 필요합니다. 실행 중 태그를 새로 등록하는 메뉴는 없습니다.

```sh
npm run lp:generate
npm run lp:test
npm run lp:preview
npm run lp:compile
```

생성에는 macOS Apple SD Gothic Neo/Menlo 폰트를 사용합니다. 화면 글자·커버·분석 데이터는 펌웨어에 포함되므로 재생 중 외부 폰트나 이미지 파일을 읽지 않습니다. 곡을 늘릴 때는 Flash 사용량도 확인하세요.

README 그림 재생성:

```sh
.venv/bin/python tools/render-lp-docs.py
```

</details>

### 폴더 구조

```text
firmware/lp_player/        배포용 펌웨어 두 파일
config/                   핀 설정과 카탈로그 예제
tools/lp-player/           재생·화면·오디오·모터 제어 원본
tools/                    등록·생성·검증·컴파일 도구
tests/                    상태·모터·제거 감지·렌더링 테스트
docs/                     배선·상태·개발 안내와 README 이미지
projects/lp-player/        개인 등록표·음원·커버·빌드 결과 (로컬)
  design/current/         현재 CAD·출력 ZIP·조립 설명서
projects/recovery/        보드 복구용 바이너리와 기록 (로컬)
```

음원·커버 원본·개인 카탈로그·복구본은 기본적으로 Git에서 제외합니다. 배포용 펌웨어 두 파일과 명시적으로 공유한 최종 CAD는 저장소에서 함께 관리합니다.

## 3D 출력과 조립

케이스·상판·모터축 허브·회전 받침판·보드 받침과 LP를 PLA로 제작했습니다. 회전력은 **모터축 → 허브 → 받침판 → LP 밑면의 돌기·홈 결합**으로 전달합니다.

| 자료 | 용도 |
| --- | --- |
| [출력 ZIP](projects/lp-player/design/current/print.zip) | 개별 3MF·STL과 출력 안내 |
| [출력 가이드](projects/lp-player/design/current/PRINT_README.txt) | 부품 번호·방향·설정 |
| [조립 설명서](projects/lp-player/design/current/조립설명서.docx) | 부품별 조립 순서 |
| [내부 확인용 3MF](projects/lp-player/design/current/internal.3mf) | 부품 배치 확인 |
| [케이스 전용 3MF](projects/lp-player/design/current/case-only.3mf) | 케이스 결합 구조 확인 |
| [LP 포함 완성 구성](projects/lp-player/design/current/finished-with-lp.3mf) | 완성 형상 검토 |
| [배치도](projects/lp-player/design/current/배치도.png) | CAD 기준 위치와 전원 적층 |

CAD는 프로토타입입니다. 출력물의 허브 끼움·나사 체결은 실물에 맞춰 확인해야 하며, 모터를 180° 돌려 장착하면 편심축 위치와 상판 구멍 위치가 달라집니다. 확인용 조립 3MF와 개별 출력용 파일을 구분해 사용하세요.

## 검증과 진단

**2026-12-02 기준 `0xb4c8736c`**에서 화면 표시·태그 인식·회전 유지·LP 제거 시 음악과 모터 정지를 실물에서 확인했습니다. 카탈로그·상태 전이·모터 가속·제거 감지·실제 스케치 호스트 테스트·NU40 컴파일도 통과했습니다.

| USB 시리얼 명령 | 기능 |
| --- | --- |
| `p`, `+`, `-` | 재생/일시정지, 음량 조절 |
| `r` | RFID 진단 로그 켜기/끄기 |
| `u` | 마지막으로 읽은 UID 출력 |
| `i` | RFID 재초기화·진단 |
| `d` | TFT 식별값·전원 상태 읽기, SDO/MISO 연결 필요 |
| `b` | 물리 버튼 입력 확인 |
| `m` | 모터 명령 속도·스텝·타이밍 진단 |

부팅 시 TFT와 RC522의 리셋 순서를 제어하고, RC522 초기화 실패 시 1초마다 재시도합니다. 재생 중에는 한 바퀴 분량의 명령 스텝을 기준으로 태그 제거를 판단하며, 모터 정지 시 코일 출력을 해제합니다.

실제 RPM·장시간 발열·모든 태그의 회전 중 인식률·출력물 조립 공차는 별도 확인 대상입니다. 화면 애니메이션과 진행 시각은 사전 분석 데이터와 재생 명령 시각에 기반하며 실제 오디오 출력과의 정확한 동기화를 보장하지 않습니다.

[현재 상태](docs/STATUS.md) · [남은 검증](docs/NEXT_STEPS.md) · [선택적 USB PCM 시험](docs/USB_PCM.md)

## 제작 기록

| 만든 사람 | 링크 |
| --- | --- |
| 강훈호 | [블로그](https://fotrhh22.tistory.com/) · [제작 기록](https://fotrhh22.tistory.com/8) |
| 탁윤희 | [블로그](https://blog.naver.com/code_gwal) · [제작 기록](https://blog.naver.com/code_gwal/224473545406) |
| 조수빈 | [블로그](https://beankong7.tistory.com/) |
| 조하은 | [Instagram](https://www.instagram.com/ha.waaii/) |

## 참고 프로젝트

[fatihak / RFID-Record-Player](https://github.com/fatihak/RFID-Record-Player)의 레코드 플레이어 제작 아이디어와 README의 부품·배선·설치 구성을 참고했습니다. 원본은 Raspberry Pi·Spotify·홀 센서 기반이고, 이 프로젝트는 **NU40·microSD MP3·TFT·RFID 기반 제거 감지**로 구성했습니다. 원본의 핀맵이나 Python 코드를 그대로 사용하는 구조는 아닙니다.
