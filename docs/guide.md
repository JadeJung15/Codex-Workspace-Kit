# 한 프로젝트를 끝내고 다음 대화로 넘기는 11단계

[시작 화면](../README.md) · [보안과 백업 한계](../SECURITY.md)

## 1. 저장 위치 고르기

압축을 푼 배포본, 새 작업 공간, 백업 폴더를 각각 분리합니다. 백업은 가능하면 다른 장치에 둡니다. 쓰기 권한이 있는 기존 상위 폴더를 선택하세요.

## 2. 설치하기

배포본에서 `python kit.py init "../MyWorkspace"`를 실행합니다. 기존 경로는 거부합니다. 설치본에는 실행 파일 `ws.py`, 설정 `policy.json`, 지침과 역할, 빈 분류 폴더가 생깁니다. 명령을 실행하기 전 소스를 검토하세요.

## 3. 작업 공간 열기

이제 터미널에서 새 폴더로 이동합니다. Codex에서는 이 폴더를 로컬 프로젝트로 열고 `AGENTS.md` 적용 범위를 확인합니다. 배포본을 프로젝트로 열 필요는 없습니다.

## 4. 접근 범위 정하기

필요한 디렉터리만 허용하세요. 이 도구는 앱의 샌드박스나 승인 정책을 설정하지 않습니다. 외부 게시, 배포, 삭제는 반드시 별도 결정으로 남깁니다.

## 5. 운영 규칙 확인하기

`python ws.py plan "포스터 한 장"`은 분류를 미리 보여 줍니다. 저장하지 않습니다. 명령에 개인 정보와 원문을 넣지 마세요. 이름과 주제가 같아도 저장 목적을 기준으로 선택합니다.

## 6. 새 프로젝트와 기존 프로젝트 구분하기

먼저 `python ws.py list`로 확인합니다. 새 작업은 예를 들어 `python ws.py new "Summer Notes" --area music --level 2`로 만듭니다. 이름은 한글·영문·숫자 등 문자와 숫자로 시작하며 공백, 밑줄, 하이픈을 포함할 수 있습니다.

| 분류 옵션 | 쓰임 |
|---|---|
| music / creative | 음악 / 이미지·영상 |
| dev / games | 개발 / 게임 |
| docs / research | 완성 문서 / 근거 조사 |
| lab / other / inbox | 실험 / 기타 / 미분류 |

## 7. 제목과 섹션 지정하기

일반 설치에서 제목은 제안입니다. 앱이 사용자 지정 섹션과 현재 대화 관리 도구를 제공하는 경우, 새 설치 때 `--sidebar`를 추가하고 아래 이름으로 섹션을 직접 만듭니다.

- 🖥️ 시스템 관리
- 🎵 음악 제작
- 🎬 영상·이미지
- 💻 개발
- 🎮 게임
- 📄 문서·분석
- 🧪 실험·테스트

새 대화의 첫 요청에서 제목과 위치를 정한 뒤 후속 요청에서는 유지하도록 지시합니다. 대상이 불확실하거나 도구가 없을 때는 제안만 합니다. 명령줄 도구가 사이드바를 직접 제어하지는 않습니다.

## 8. 스킬과 역할 선택하기

`.agents/skills`에 wk-route, wk-handoff, wk-review, wk-release가 있습니다. 예를 들어 “$wk-handoff로 Summer Notes의 남은 작업을 확인해 주세요”라고 요청합니다. `.codex/agents`의 wk_router, wk_producer, wk_engineer, wk_evidence, wk_reviewer는 선택용 역할입니다. 사용 중인 버전과 프로젝트 신뢰 설정에 따라 인식 여부를 확인하세요.

[Codex 지침](https://developers.openai.com/codex/guides/agents-md/) · [스킬](https://developers.openai.com/codex/skills/) · [역할](https://developers.openai.com/codex/subagents/)

## 9. 다음 채팅에 인계하기

- README.md에 목적과 완료 조건을 씁니다.
- CHANGELOG.md에 의미 있는 변경과 검증 근거를 덧붙입니다.
- STATUS.md의 `State:`와 `Next:`를 현재 상태와 다음 작업 한 가지로 바꿉니다.

새 채팅에서는 “Summer Notes의 인계 기록을 실제 파일과 대조하고 다음 작업을 이어 주세요”라고 요청합니다. 직접 확인하려면 `python ws.py handoff "Summer Notes"`를 실행합니다. L1에는 인계 문서가 없습니다.

## 10. 백업하고 복구 연습하기

```sh
python ws.py backup "../MyBackups"
```

출력된 ZIP 경로를 다음 명령의 예시 경로 대신 사용하세요. 복원 위치는 새 폴더여야 합니다.

```sh
python ws.py verify "../MyBackups/example.zip"
python ws.py restore "../MyBackups/example.zip" "../RestoredCopy"
```

자동 백업을 원한다면 먼저 수동 검증을 마치세요. Windows 작업 스케줄러나 macOS·Linux의 사용자용 예약 기능에 Python 실행 파일을 지정합니다. 인수는 설치된 ws.py의 절대 경로, `backup`, 별도 백업 디렉터리의 절대 경로 순서입니다. 공백이 있는 경로는 따옴표로 감쌉니다. 일반 사용자 권한으로 실행하고 최초 실행 후 ZIP과 복구 결과를 확인하세요. 설치만으로 예약이 등록되지는 않습니다.

## 11. 점검하고 정리하기

`python ws.py dashboard --backups "../MyBackups"` 실행 후 출력된 파일을 엽니다. 최신 ZIP의 검증 상태와 검토 대상을 확인합니다. 장기 미사용 기준은 `policy.json`의 `review_days`입니다. 프로젝트가 실제로 끝났는지 검토하기 전에는 이동하거나 삭제하지 마세요.

## 업데이트가 필요할 때

공개 배포본에는 정해진 형식의 폴더 목록, 섹션 순서, 검토 기준만 자동 반영됩니다. 프로그램과 설명서 변경은 배포 전에 따로 검토합니다. 설치본은 네트워크에 연결하지 않습니다. 새 배포본으로 별도 작업 공간을 만들고 두 곳의 설정을 비교한 뒤 필요한 프로젝트만 복사해 검증하세요.
