# Codex Workspace Kit

**처음엔 한 폴더, 다음 작업부터는 프로젝트별 기록.** 새 폴더에 작업 공간을 만들고, 프로젝트를 분류하고, 다음 대화에서 어디부터 이어갈지 확인하는 로컬 도구입니다.

[English guide](docs/english.md) · [11단계 운영 가이드](docs/guide.md) · [공개 범위와 안전한 사용](SECURITY.md) · [MIT](LICENSE)

Python 3.10 이상 · 표준 라이브러리 · Windows / macOS / Linux용 설계 · 계정 연결 불필요

## 3분 안에 시작하기

GitHub에서 **Code → Download ZIP**을 선택하고 압축을 풉니다. `kit.py`가 있는 폴더에서 터미널을 열고 아래 명령을 실행하세요. Windows에서 `python`을 찾지 못하면 `py -3`, macOS와 Linux에서는 `python3`를 사용하세요.

```sh
python --version
python kit.py init "../MyWorkspace"
cd "../MyWorkspace"
python ws.py plan "개인 홈페이지 만들기"
python ws.py new Portfolio --area dev --level 3
python ws.py dashboard
```

`MyWorkspace`는 새 폴더여야 합니다. 이름을 바꿔도 됩니다. 마지막 명령이 출력한 `.dashboard.html`을 브라우저로 열면 프로젝트 수, 상태, 사용 가능한 공간, 설치된 스킬과 역할, 검토 후보가 보입니다. 명령을 다시 실행해 갱신하세요.

**Codex를 쓴다면** 만든 폴더를 로컬 프로젝트로 연 뒤 새 채팅에서 다음과 같이 요청해 보세요.

> Portfolio 프로젝트의 인계 기록을 읽고, 사진을 소개하는 홈페이지의 첫 화면을 만들어 주세요. 실행 결과와 다음 작업 한 가지를 기록해 주세요.

Codex가 없어도 모든 터미널 명령을 사용할 수 있습니다. 앱을 설치하거나 로그인 상태와 전역 권한을 바꾸지 않습니다.

## 일상에서 쓰는 명령

| 하고 싶은 일 | 작업 공간에서 실행할 명령 |
|---|---|
| 분류와 제목만 미리 보기 | `python ws.py plan "신곡 가사 작업"` |
| 제작용 프로젝트 만들기 | `python ws.py new Melody --area music --level 2` |
| 기존 프로젝트 찾기 | `python ws.py list` |
| 세 문서로 작업 재개하기 | `python ws.py handoff Portfolio` |
| 새 백업 만들고 검증하기 | `python ws.py backup "../MyBackups"` |
| 최신 백업을 포함한 현황 보기 | `python ws.py dashboard --backups "../MyBackups"` |
| 백업 검증 또는 복구 방법 보기 | `python ws.py verify --help` 또는 `python ws.py restore --help` |

## 작업 공간의 구성

| 등급 | 예시 | 생성 내용 |
|---|---|---|
| L0 | 질문, 비교 | 채팅 답변 또는 분류 미리 보기 |
| L1 | 파일 한 건 | 작업 폴더 |
| L2 | 반복 제작 | 원본·편집·출력·임시 폴더와 기록 3개 |
| L3 | 앱, 게임 | 개발용 폴더, 지침, 기록 3개 |

프로젝트 이름은 중복될 수 없습니다. 분류가 엇나가면 `--area`와 `--level`을 직접 지정하세요. `policy.json`에서 배포 버전의 구성을 확인할 수 있습니다.

## 선택 기능

- 새 작업 공간에 `python kit.py init "../TeamDesk" --sidebar`로 설치하면 지원되는 Codex 앱의 제목·섹션 배치 지침도 활성화됩니다. 기본 설치는 제안만 합니다. 섹션을 만드는 방법과 앱 제약은 [가이드](docs/guide.md)를 확인하세요.
- 스킬 4개와 역할 5개를 로컬에 만듭니다. 역할은 요청할 때만 사용하며 권한을 부여하지 않습니다.
- 백업은 로컬의 지정한 폴더에 저장합니다. ZIP은 암호화되지 않으며 일부 폴더와 파일은 제외됩니다. 검토 후보는 자동 삭제하지 않습니다.
- 배포 원본의 규칙을 갱신해도 이미 설치한 폴더를 원격에서 변경하지 않습니다. 새 버전은 다른 폴더에 설치한 뒤 설정 차이를 검토하세요.

## 자체 검사

배포 폴더에서 `python -I -B tests/test_kit.py -v`를 실행합니다. 별도 임시 폴더에서 새 설치, 7개 분류, 이름 충돌, 인계, 대시보드, 백업, 손상된 ZIP과 복구를 확인합니다.

이 프로젝트는 독립적인 커뮤니티 도구입니다. [MIT 라이선스](LICENSE)에 따라 사용할 수 있습니다.
