# Mini Git (B5-2)

커밋 메타데이터와 부모 관계를 그래프로 표현하는 메모리 기반 Python REPL입니다. 파일 내용은 읽거나 버전 관리하지 않으며, 데이터를 디스크에 저장하지 않고 외부 라이브러리도 사용하지 않습니다.

## 실행

Python 3.10 이상이 필요합니다.

```sh
python main.py
python main.py < scenarios/demo.txt
```

## 명령어

명령어는 대소문자를 구분하지 않습니다. 사용자 이름과 메시지의 대소문자는 입력 그대로 유지됩니다. 공백이 포함된 값은 따옴표로 감쌉니다.

| 명령어 | 기능 |
| --- | --- |
| `INIT "Alice Smith"` | 상태를 초기화하고 비어 있는 `main` 브랜치 생성 |
| `BRANCH feature` | 현재 브랜치 끝을 가리키는 새 브랜치 생성 |
| `SWITCH feature` | 기존 브랜치로 HEAD 이동 |
| `COMMIT "message"` | 현재 브랜치에 커밋 추가 |
| `LOG` | 모든 커밋을 부모부터 자식 순서로 출력 |
| `LOG --sort-by=date\|author` | 위상 순서를 지키며, 다음 출력 후보 중 지정 기준이 앞선 커밋부터 출력 |
| `PATH <hash-a> <hash-b>` | 부모·자식 연결을 무방향으로 본 최단 경로 검색. 동률이면 hash 경로 사전순 적용 |
| `ANCESTORS <hash>` | 모든 조상을 한 번씩 출력 |
| `SEARCH <word>` | 정규화한 메시지 단어를 정확히 검색 |
| `SEARCH --author=<name>` | 대소문자를 구분하지 않고 작성자 이름을 정확히 검색 |
| `STATUS`, `HELP`, `EXIT`, `QUIT` | 상태·도움말 출력 또는 REPL 종료 |

잘못된 입력은 `Invalid args`를 출력합니다. 존재하지 않는 브랜치나 커밋은 이름 또는 hash를 표시합니다. 오류가 발생해도 프롬프트로 돌아갑니다. 입력 스트림이 끝나도 종료합니다.

## 설계

`Commit`은 변경할 수 없는 객체이며 세션에서 고유한 hash, 메시지, 작성자, UTC 시각, 부모 hash를 저장합니다. hash는 증가하는 카운터(`c000001`, `c000002`, …)를 사용합니다. 카운터는 `INIT` 때 초기화되며, 현재 세션 안에서만 고유합니다. 실제 Git의 내용 기반 hash와는 다릅니다.

`Repository`는 `commits: hash → Commit`, `branches: 이름 → hash | None`, `head: 브랜치 이름`, 현재 사용자, 자식 인접 목록, 생성 순서, 역색인을 관리합니다. 커밋을 만들 때 현재 브랜치의 부모를 먼저 읽고, 새 커밋 생성 후 해당 브랜치 포인터를 이동시킵니다. 작성자와 메시지 단어 색인도 갱신합니다. `PATH`는 부모·자식 연결을 양방향으로 탐색합니다. `LOG`는 저장소의 모든 커밋을 포함합니다. 같은 우선순위의 후보는 시각과 hash 순으로 정합니다. 경로가 동률이면 hash 배열의 사전순으로 선택합니다. 조상과 검색 결과는 별도 정렬이 필요하지 않을 때 커밋 생성 순서를 따릅니다.

```text
                    ┌───────────────┐
                    │ branches[name] │──┐
                    └───────────────┘  │ hash를 가리킴
                                       ▼
HEAD ──> 브랜치 이름            commits[hash] ──> Commit
                                       │              └─ parents: [hash, ...]
                                       └─ children[hash] → [hash, ...]

index.words[token] → [hash, ...]     index.authors[author] → [hash, ...]
```

## 알고리즘

| 기능 | 방법 | 시간·공간 복잡도 |
| --- | --- | --- |
| `LOG` | Kahn 위상 정렬 | `O(V + E)` |
| `LOG --sort-by` | Kahn 정렬 중 준비된 커밋 후보를 병합 정렬 | 최악 `O((V + E) log V)` |
| `PATH` | 역방향 BFS로 거리 계산 후 거리가 줄어드는 이웃 중 hash가 가장 작은 노드 선택 | `O(V + E)` |
| `ANCESTORS` | 방문 집합을 사용하는 반복 DFS | `O(V + E)` |
| `SEARCH` | 작성자·단어 역색인 조회 | 조회와 결과 출력 `O(1 + K)` |
| 병합 정렬 | 비교 함수를 받는 안정 병합 정렬 | `O(n log n)` 시간, `O(n)` 추가 공간 |

`V`는 커밋 수, `E`는 부모 간선 수, `K`는 검색 결과 수입니다. 큐에는 `deque`를 사용합니다. 정렬은 `minigit/sorting.py`에서 직접 구현했습니다. `sorted()`와 `list.sort()`를 호출하지 않으며, `heapq`, `bisect`, `networkx` 같은 정렬·그래프 라이브러리도 사용하지 않습니다.

## 파일 구성

- `main.py`: 실행 진입점
- `minigit/cli.py`: `shlex` 파싱, 명령 분기, REPL, 출력 형식
- `minigit/repository.py`: 저장소 상태와 명령 동작
- `minigit/models.py`: 변경 불가능한 커밋 모델
- `minigit/graph.py`: BFS, 조상 탐색, 최단 경로, Kahn 정렬
- `minigit/sorting.py`: 안정 병합 정렬
- `minigit/index.py`: 작성자·키워드 역색인
- `scenarios/demo.txt`: 반복 실행할 수 있는 시연 명령

## 범위와 한계

저장소 상태는 메모리에만 있으며 `INIT` 또는 프로그램 종료 시 사라집니다. 파일 스냅샷, 스테이징, 병합, 푸시, 풀은 구현하지 않았습니다. 실제 Git은 내용 주소 기반 객체를 디스크에 저장하고 refs를 관리하며, 로그 출력 규칙도 이 과제 모델과 다릅니다.  

  
"현재 폴더 아래의 모든 .py 파일에서 sorted(, .sort(, networkx, heapq, bisect 중 하나라도 포함된 줄을 파일 경로와 줄 번호까지 함께 보여줘"  
grep -rnE "sorted\(|\.sort\(|networkx|heapq|bisect" --include="*.py" .
