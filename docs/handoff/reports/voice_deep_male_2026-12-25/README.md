<!--
tier: 3
last_synced_with: v7.4.0
ssot_for: [voice-deep-male-listening-2026-12-25]
depends_on: [config.yaml, rules/video_rules.yaml, script/tts/supertonic.py, script/tts/prosody.py, projects/hormuz_korea/script.yaml]
last_review: 2026-12-25
-->

# 더 굵은 남성 음성 견본 — Supertonic 3 M5·M2 (호르무즈 첫 네 문장)

청취 판정은 사용자만 합니다(CLAUDE.md C0.2). 아래는 들어 보실 자료와 실측값입니다.
표준 음성 설정(`config.yaml tts.supertonic`)과 규칙 파일은 바꾸지 않았습니다.

## 1. 파일

| 파일 | 목소리 | 길이 | 음높이 중앙값(p10~p90) | M3 대비 |
|---|---|---|---|---|
| `hormuz4_M5_speed0.95.mp3` | Supertonic 3 **M5** ×0.95 | 19.76초 | **90.3Hz** (72.5~116.6) | −2.4반음 |
| `hormuz4_M2_speed0.95.mp3` | Supertonic 3 **M2** ×0.95 | 19.08초 | 104.0Hz (77.1~126.0) | +0.05반음 |
| `hormuz4_M3_speed0.95.mp3` | Supertonic 3 M3 ×0.95(표준, 같은 방식으로 다시 만든 비교 기준) | 16.31초 | 103.7Hz (81.6~136.8) | 0 |

- 형식은 세 파일 모두 mp3 128kbps, 모노, 44.1kHz입니다.
- 문장별 길이·음높이·문장 끝 억양 기록은 `measurements.json`에 있습니다.

## 2. 대목

`projects/hormuz_korea/script.yaml`의 첫 장면(open) 네 문장입니다.

1. 9월 18일, 이재명 대통령이 기자회견을 열었습니다.
2. 전쟁에 개입하는 파병은 하지 않겠다는 발표였습니다.
3. 한국 선박과 국민을 보호하는 최소한의 활동만 이어가겠다고 했습니다.
4. 미국이 동맹국들에 해협 방어를 요구한 지 여섯 달 만에 나온 결론입니다.

## 3. 만든 방법

처리 순서는 `script.plan`과 같습니다. 바꾼 것은 목소리 스타일 하나입니다.

1. 문장마다 합성: 속도 0.95, 단계 16, 시드 규칙은 `config.yaml tts.supertonic` 그대로.
2. MMS 강제 정렬(`script.tts.forced_align`).
3. 문장 끝 억양 보정: "~니다" 끝 3글자 구간 4반음 선형 하강(`rules tts_rules.prosody.final_fall`). 세 목소리 모두 네 문장 전부에 적용됐습니다.
4. 트림 → 믹서와 같은 피크 정규화(`audio.narration_peak`) → 문장 사이 0.5초(`layout_480p.timeline_gaps.gap_sec`)로 이어 붙임.

다시 만들려면 아래처럼 실행합니다.

```bash
python tools/fetch_data.py supertonic
python tools/fetch_data.py mms_fa
python docs/handoff/reports/voice_deep_male_2026-12-25/make_samples.py <출력 폴더> M3 M2 M5
```

M2·M5 스타일 파일은 저장소가 고정한 같은 revision(`config.yaml tts.supertonic.revision`)의 `voice_styles/`에서 받아 `assets/tts/supertonic/voice_styles/`에 둡니다(미추적).

| 스타일 파일 | sha1 |
|---|---|
| `voice_styles/M5.json` | `3bdabbe5645ed15079bc893e5968b36c1991b917` |
| `voice_styles/M2.json` | `e94da73cf00738222bf7b9348b74242e16348526` |
| `voice_styles/M3.json` | `7764333982bc4d4d27b3872ead13dfe4b0400d81`(config 값과 일치) |

## 4. 잰 방법

- 음높이: `pyworld` harvest + stonemask, 범위 60~260Hz, 5ms 프레임. 억양 보정과 같은 추적기·게이트(유성이면서 20ms RMS가 피크 −30dB 이상인 프레임)입니다.
- 방법 검증: 기존 표준 견본 `phaseV0/samples/S_M3_speed0.95.mp3`를 같은 방법으로 재면 105.9Hz입니다(기록값 105Hz).
- 정렬 점수는 세 목소리가 비슷합니다(문장별 0.84~0.95). 글과 다른 말을 한 문장은 없습니다.

## 5. 판단에 필요한 사실

- **M5만 확실히 낮습니다.** 중앙값 90.3Hz로 M3보다 2.4반음 낮습니다.
- **M2는 이 대목에서 M3와 중앙값이 같습니다**(104.0Hz 대 103.7Hz). 앞선 기록의 97Hz(속도 1.0, 다른 측정)와 다릅니다. 다만 높은 쪽이 덜 올라갑니다(p90 126Hz 대 137Hz).
- **M5와 M2는 같은 속도 설정에서 말이 느립니다.** 네 문장의 말 길이 합이 M3 14.81초, M2 17.58초(+19%), M5 18.26초(+23%)입니다. 표준으로 바꾸면 영상 길이가 그만큼 늘어납니다.
- **M5의 문장 끝은 53~59Hz까지 내려갑니다.** 4반음 하강을 그대로 적용한 결과이고, 추적 하한(60Hz)보다 낮습니다. 끝소리가 갈라지게 들리는지 확인이 필요합니다.
- 기존 견본 `S_M3_speed0.95.mp3`는 23.3초로 이 네 문장(M3 16.3초)보다 깁니다. 같은 조건으로 비교하시도록 M3도 같은 방식으로 다시 만들어 넣었습니다.
- 모델과 라이선스는 표준과 같습니다(Supertonic 3, 가중치 OpenRAIL-M). 유료 음성은 쓰지 않았습니다.
