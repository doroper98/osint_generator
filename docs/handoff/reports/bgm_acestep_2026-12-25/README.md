<!--
tier: 3
last_synced_with: v7.4.0
ssot_for: [bgm-acestep-listening-2026-12-25]
depends_on: [audio/bgm_measure.py, rules/video_rules.yaml]
last_review: 2026-12-25
-->

# 배경음악 견본 3곡 — ACE-Step 1.5 (CPU 합성)

청취 판정은 사용자만 합니다. 아래는 들어 보실 자료와 실측값입니다.
배경음악 레지스트리(`assets/bgm`)와 규칙 파일은 바꾸지 않았습니다. 이 곡들은 아직 어떤 영상에도 쓰이지 않습니다.

## 1. 파일과 측정값

측정은 저장소 도구 `python -m audio.bgm_measure <파일>`입니다. 등록 하한(`rules audio.bgm_floor`)은 박 명확도 6.0 이상, 온셋 분당 300 이상, 내레이션 대역(300~3000Hz) 비중 0.10 이하입니다.

| 파일 | 분위기 | 길이 | 박 명확도 | 온셋(분당) | 내레이션 대역 | 하한 판정 |
|---|---|---|---|---|---|---|
| `bgm1_cold_pulse.mp3` | 차가운 전자음 맥박(수사·추적) | 90.0초 | 8.36 | 230.0 | **0.056** | 온셋만 미달 |
| `bgm2_low_strings_urgent.mp3` | 저음 현악·타악(긴박) | 90.0초 | 9.64 | 186.7 | **0.038** | 온셋만 미달 |
| `bgm3_brooding_slow_burn.mp3` | 묵직한 베이스 기타·느린 고조 | 90.0초 | 8.61 | 136.0 | **0.082** | 온셋만 미달 |

- 세 곡 모두 내레이션 대역 비중이 하한(0.10)보다 낮습니다. 소리 에너지의 70~87%가 120Hz 아래에 있습니다.
- 세 곡 모두 온셋 밀도가 하한(분당 300)에 못 미칩니다. 지금 기준으로는 레지스트리에 등록할 수 없습니다.
- 비교: 등록곡 Patriarch 7.12 · 328.7 · 0.029, Mario Bava 6.55 · 473.5 · 0.088.
- 형식은 mp3 192kbps, 스테레오, 48kHz입니다. 곡 전체(0~90초)를 쟀습니다.
- 자세한 값(대역별 비중, 무음 구간, 음량, 합성 시간)은 `measurements.json`에 있습니다.

## 2. 쓴 지시문

공통 설정: `task_type=text2music`, `instrumental=True`, 가사 `[Instrumental]`, 박자 4/4, 8단계, `shift=3.0`, 언어 모델 미사용(`thinking=False`).

| 곡 | 지시문(caption) | BPM | 조 | 시드 |
|---|---|---|---|---|
| 1 | dark minimal electronic underscore, fast sixteenth-note sub bass arpeggio, deep 808 sub bass, tight ticking closed hi-hat sixteenths, soft muted kick on every beat, low analog synth drone, very dark and muffled, low-pass filtered, bass-heavy mix, no melody, no vocals, instrumental, tense, investigative | 100 | D minor | 3101 |
| 2 | urgent hybrid orchestral thriller underscore, rapid staccato double bass ostinato in sixteenth notes, deep taiko and bass drum pulse, sub bass doubling the ostinato, low brass pedal tone, very dark and muffled, bass-heavy mix, low register only, no violins, no melody, no vocals, instrumental, relentless | 112 | C minor | 3102 |
| 3 | brooding dark downtempo underscore, deep bass guitar riff with steady sixteenth-note palm-muted pulse, sub kick on every beat, soft shaker sixteenths, low rumbling pad, muffled lo-fi low-pass, heavy bass, sparse, ominous slow burn, no melody, no vocals, instrumental | 84 | E minor | 3103 |

특정 곡이나 작곡가 이름은 지시문에 넣지 않았습니다. 참고 음원도 주지 않았습니다.

## 3. 모델과 사용권

- 모델: ACE-Step 1.5, DiT `acestep-v15-turbo`(2B). 공식 저장소 `ACE-Step/ACE-Step-1.5`(커밋 2e59c9d), 가중치 `ACE-Step/Ace-Step1.5`(Hugging Face).
- 코드 사용권: MIT(저장소 `LICENSE`).
- 가중치 사용권: MIT(모델 카드 `license: mit`).
- 결과물: 모델 카드에 "You can strictly use the generated music for **commercial purposes**"라고 적혀 있습니다. 학습 자료는 사용 허가를 받은 음악, 로열티 프리·퍼블릭 도메인 음악, MIDI 합성 음원이라고 밝힙니다.
- 저장소 README의 고지: 생성물의 독창성을 확인하고, AI 사용을 밝히고, 보호받는 양식을 가져올 때는 허락을 받으라고 권합니다. 오용 책임은 사용자에게 있다고 적혀 있습니다.
- 유료 서비스는 쓰지 않았습니다.

## 4. 이 작업 공간에서 돌린 방법

- 사양: CPU 4코어, 메모리 16GB, GPU 없음.
- 구성: DiT만 쓰고 언어 모델은 불러오지 않았습니다(공식 문서의 CPU 전용 권장 구성). 정밀도는 float32입니다.
- 걸린 시간: 90초 곡 하나에 약 6분 40초~7분(확산 약 2분 30초, 나머지는 소리 변환).
- 메모리: 최대 13.7GB. 소리 변환 조각 크기를 기본값(256)으로 두면 메모리 부족으로 죽었습니다. 공식 코드의 환경 변수 `ACESTEP_VAE_DECODE_CHUNK_SIZE=64`로 줄여 해결했습니다.

다시 만들려면 ACE-Step 1.5 저장소를 Python 3.11~3.12 환경에 설치하고(CPU용 torch 2.10), 가중치를 받은 뒤 아래처럼 실행합니다.

```bash
python docs/handoff/reports/bgm_acestep_2026-12-25/make_bgm_samples.py <ACE-Step 작업 폴더> <출력 폴더> docs/handoff/reports/bgm_acestep_2026-12-25/jobs.json
```

## 5. 판단에 필요한 사실

- **귀로 확인하지 못했습니다.** 사람 목소리가 없다는 것은 연주곡 설정(`instrumental=True`)과 낮은 중음역 비중(4~8%)으로만 뒷받침됩니다.
- **곡 끝에 무음이 있습니다.** 1번은 83.9초에서 끝나고 뒤 6.1초가 무음입니다. 2번은 87.8초에서 끝납니다. 3번은 32초 부근에 1.1초 쉼이 있습니다. 영상에 반복해 깔려면 다듬어야 합니다.
- **저음에 치우쳐 있습니다.** 에너지 대부분이 120Hz 아래라 휴대폰 스피커에서는 거의 들리지 않을 수 있습니다.
- **온셋 하한을 넘기려면** 지시문을 더 촘촘한 리듬 쪽으로 바꿔 다시 만들어야 합니다. 시험 단계에서 현악·피아노 위주 지시문은 내레이션 대역이 14~19%로 올라갔습니다.
- 견본은 90초입니다. 문서상 최대 10분까지 만들 수 있고, 시간은 길이에 거의 비례합니다.

## 6. 2차 견본 (1차 탈락 뒤, `round2/`)

1차 세 곡은 사용자 판정으로 탈락했습니다(원장 UF-931 "진짜 못들어주겠어").
원인으로 확인한 사실: 1차 세 곡은 에너지의 36~56%가 60Hz 아래였고 중음역(300~3000Hz)은 4~8%였습니다. 사용자 곡 「두 개의 악기」는 60Hz 아래 12%, 중음역 36%입니다.
내레이션 대역 측정값을 낮추려고 지시문에 "very dark and muffled, low-pass filtered, bass-heavy mix, no melody"를 넣은 결과입니다.

2차는 그 제약을 빼고 보통 음역의 악기를 적었습니다. 설정은 1차와 같고 길이는 60초입니다.

| 파일 | 분위기 | 박 명확도 | 온셋(분당) | 내레이션 대역 | 60Hz 아래 |
|---|---|---|---|---|---|
| `round2/r2_2_orchestral_tension.mp3` | 첼로·비올라 반복 음형, 호른 화음 | 4.75 | 92.0 | 0.180 | 2% |
| `round2/r2_1_investigative.mp3` | 신시사이저 맥박, 피아노, 현악 패드 | 10.74 | 135.0 | 0.215 | 38% |
| (미수록) r2_3_dark_atmospheric | 어두운 전자음 패드 | 4.23 | 41.0 | 0.042 | 78% |
| `round2/r2_3b_piano_strings_unease.mp3` | 피아노 반복 음형, 바이올린·비올라(셋째 곡 대체) | 4.34 | 73.0 | 0.316 | 0.4% |

- 셋째 곡은 1차와 같은 초저음 쏠림이 되풀이돼 보내지 않았고 파일도 넣지 않았습니다.
- 2차 곡은 내레이션 대역이 등록 하한(0.10)을 넘습니다. 들을 만한지의 판정이 먼저이고, 하한은 그다음 문제입니다.
- 지시문·시드·대역별 비중은 `round2/jobs.json`·`round2/measurements.json`에 있습니다.

