# bgm/ 권리 기록 (C9)

> **v3.4.0 — 기계가 읽는 SSOT 는 `registry.yaml` 이다**(D-0060 작업 1). 이 문서는 사람용 설명으로 남긴다. 엔딩 카드·설명란 음악 문구, direction `sound.bgm` id, 권리 대조는 전부 레지스트리를 쓴다.

영상 배경음악. 외부 음원은 반드시 출처·라이선스를 기록한다.

| 파일 | 출처 | 라이선스 | 출처표시 의무 | 영상 적용 |
|---|---|---|---|---|
| The Life and Death of a Certain K. Zabriskie, Patriarch - Chris Zabriskie.mp3 | YouTube 오디오 보관함 | **CC BY 4.0** | **필수** | ✅ 사용중 |
| Take Off and Shoot a Zero - Chris Zabriskie.mp3 | YouTube 오디오 보관함 | CC BY 4.0 | 필수 | 미사용 |
| Drone in D - Kevin MacLeod.mp3 | YouTube 오디오 보관함 | CC BY 4.0 | 필수 | **사용 금지**(작가 Content ID 사전 등록 공지, v7.2.0 D-0222) |
| Mario Bava Sleeps In a Little Later Than He Expected To - Chris Zabriskie.mp3 | archive.org 미러(작가 Bandcamp 는 이 환경 403) | **CC BY 4.0**(작가 공식 https://chriszabriskie.com/use/ 2026-10-12 확인) | **필수** | ✅ 새 영상 기본(사용자 청취 합격 UF-100) |

## CC BY 4.0 출처 표시 의무
- 사용중인 곡(Zabriskie Patriarch)은 영상 하단 출처 라인 + **유튜브 설명란**에
  "Music: Chris Zabriskie (CC BY 4.0)" 또는 작가가 지정한 문구를 넣어야 함.
- 작가 표준 표기(작가 요청 형식, 앨범 포함 — v7.2.0 D-0222): `"The Life and Death of a Certain K. Zabriskie, Patriarch" by Chris Zabriskie / From the album Vendaface / Licensed under Creative Commons Attribution 4.0 / creativecommons.org/licenses/by/4.0/ / chriszabriskie.com`
- Mario Bava 표기: `"Mario Bava Sleeps In a Little Later Than He Expected To" by Chris Zabriskie / From the album Vendaface / Licensed under Creative Commons Attribution 4.0 / creativecommons.org/licenses/by/4.0/ / chriszabriskie.com`

## 저장소 보관 주의
- 음악 파일(31~51MB)은 .gitignore 대상이나 본 건은 전달 위해 임시 커밋됨.
- 운영 안정 후 git history 정리(BFG/filter-repo) 또는 LFS 전환 권장 — repo 비대화.

## v2.0.1 — 추적 해제 (DECISIONS D22, back_and_forth D-0005)
- 사용중 곡 mp3 는 git 추적에서 뺐다(작업 트리 파일은 유지). 이력 정리·LFS 는 하지 않는다.
- 복원: `python tools/fetch_data.py bgm` — git 객체 `bd37b58`에서 꺼내 sha1 대조.
- sha1 `c0ddb7b38ee7866c32d2510a84125cf611a54e93`, 길이 931.8초(ffprobe).

## v7.2.0 — Mario Bava 등록 (UF-100, D-0222)
- 사용자 청취 판정(2026-10-12): "1번만 합격. 약간 박진감이 느껴지는 부분에서 점수를 줬어."
- 파일: archive.org `chris-zabriskie-complete-discography` 미러(사용자가 들은 파일과 같은 바이트). sha1 `02ceb4e748b003fb7447ccd74b0ccf4fad64d3fb`, 길이 511.27초(ffprobe).
  같은 곡의 다른 미러(`vendafacebychriszabriskie` 320k, sha1 2434e205…)는 바이트가 달라 쓰지 않는다.
- 작가 배포처(Bandcamp)는 이 환경에서 403 — 받지 못한 사실과 사유를 여기 남긴다. 라이선스 근거는 작가 공식 페이지(모든 곡 CC BY 4.0, 크레딧 필수, 수익 영상 허용).
- 복원: `python tools/fetch_data.py bgm`(레지스트리 source_url → sha1 대조).
- 실측(audio.bgm_measure, 0~360초): 박 명확도 6.55 · 온셋 분당 473.5 · 300~3000 Hz 8.8 % — 등록 하한 rules audio.bgm_floor 통과.

## v7.4.0 — 사용자 제공 곡 "두 개의 악기"(UF-910, D922)
- 파일: `두 개의 악기 - _yk.mp3` — 사용자가 세션에 올린 파일(2026-11-17). 파일 태그: 제목 "두 개의 악기", 작가 `_yk`, `made with suno`(id 351e4e60-1737-479b-9a65-a4282e0c20d6), 연주곡. sha1 `c18ed525ab6f7a86d1930310344f7e373dda85be`, 길이 189.94초.
- 권리: Suno 생성물의 상업 이용 권리는 만든 시점의 요금제 약관에 따른다 — **사용자 확인 전이라 `available: false`**. 확인되면 레지스트리 license·available 을 고친다.
- 실측(audio.bgm_measure): 박 명확도 4.12 · 온셋 분당 263.8 · 300~3000 Hz 32.2 % — 등록 하한(rules audio.bgm_floor) 셋 다 미달. 내레이션 대역 비중이 커서 말소리와 겹칠 수 있다(음악 베드 음량·덕킹으로 확인 필요).
- 파일은 git 추적 대상이 아니다(.gitignore). 보관 방식(저장소 이력에 넣을지)은 사용자 결정 대기.
- **사용자 확인(2026-11-17, D923)**: 무료 요금제로 만든 곡 → **비상업 이용만**. 레지스트리 `noncommercial: true` — 연출 `sound.noncommercial_ok` 에 "이 영상은 수익화하지 않는다"는 사용자 결정 번호가 없으면 쓸 수 없다(연출 스키마·믹서 둘 다 오류). 수익화 영상에 쓰려면 유료 요금제에서 새로 만든 곡이 필요하다(무료 요금제에서 만든 곡은 나중에 유료로 바꿔도 조건이 따라오지 않는 것으로 안다 — 쓰기 전 Suno 약관 확인).
- 사용자 결정: 저장소에 보관(.gitignore 예외로 이 파일만 추적), 등록 하한 면제(`floor_waiver`), 이 곡만 음량을 낮춰 쓴다(`bed_gain_scale: 0.56` = sqrt(0.10 ÷ 0.322), 약 −5 dB).


## v7.4.0 — 베토벤 「코리올란 서곡」(전쟁사 장르 몫, UF-256, D-0626)
- 파일: `LudwigVanBeethoven-CoriolanOverture.flac` — archive.org `MusopenCollectionAsFlac`(licenseurl = Creative Commons Public Domain Mark 1.0). 연주 Musopen Symphony. sha1 `1e89b800ea5b90924521e700f2af8fcfd629bb84`, 길이 498.704초(ffprobe).
- 권리: Public Domain(작곡·녹음 모두). Commons 같은 녹음 File:Beethoven_-_Coriolan_Overture,_Op._62_(Musopen_Symphony).flac 는 CC-PD-Mark·PD-author·PD-old-100-expired(R-0318).
- 실측(audio.bgm_measure, 0~360초): 박 명확도 3.69 · 온셋 분당 75.3 · 300~3000 Hz 63 % — 공통 하한 미달, 전쟁사 장르 하한(rules audio.bgm_floor_by_genre.war_history) 통과. 레지스트리 `genres: [war_history]` — 다른 장르 영상에는 쓸 수 없다.
- 파일은 git 추적 대상이 아니다(.gitignore `assets/audio/bgm/*.flac`). 복원: `python tools/fetch_data.py bgm`(source_url → sha1 대조).
- (2026-12-05 main 병합 때 이 절을 보탰다 — 전쟁사 브랜치는 레지스트리만 고치고 이 문서에 적지 않았다.)

## v7.4.0 — Scott Buckley 세 곡(UF-933, D951·D952)
사용자 선택(2026-12-28): "nightfall도 좋은데?" · "둘다 좋다"(The Encounter·Intervention) · "네개지 그럼?" — 새 영상 배경음악은 Mario Bava 와 이 세 곡, 모두 네 곡이다.

| 레지스트리 id | 파일 | 곡 페이지 | 설명란 필수 문구 |
|---|---|---|---|
| music.buckley_nightfall | Nightfall - Scott Buckley.mp3 | https://www.scottbuckley.com.au/library/nightfall/ | `'Nightfall' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au` |
| music.buckley_the_encounter | The Encounter - Scott Buckley.mp3 | https://www.scottbuckley.com.au/library/the-encounter/ | `'The Encounter' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au` |
| music.buckley_intervention | Intervention - Scott Buckley.mp3 | https://www.scottbuckley.com.au/library/intervention/ | `'Intervention' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au` |

- 권리: **CC BY 4.0**, 크레딧을 적으면 상업 이용 가능(세 곡 페이지를 웹 읽기 도구로 2026-12-28 확인 — 저장된 사본 12-26~27).
- 유튜브 영상은 크레딧이 **설명란**에 있어야 한다. 페이지 원문: "If you don't, you will likely get a copyright claim from me." 그래서 `credit_verbatim: true` 인 곡은
  설명문 두 가지(`engine.mux`·`tools/deliver_package.py`)에 위 문구가 자동으로 들어간다. 신고가 들어오면 해제 안내: https://www.scottbuckley.com.au/library/copyright-claims-release/
- 다른 믹스(선택 사항, 등록하지 않음): Nightfall "No Solo Strings", Intervention "No Piano Melody".
- 파일: 사용자가 2026-12-28 에 올린 mp3 셋(320 kbps, 44.1 kHz, 태그 작가 Scott Buckley·제목 일치). Intervention 은 전체 믹스다(파일 이름·태그에 "No Piano Melody" 표시 없음).
  git 추적 대상이 아니다(.gitignore). 복원: `python tools/fetch_data.py bgm`(source_url → sha1 대조).
  **미확인**: 등록한 작업 공간에서 작가 사이트가 막혀 `source_url` 의 파일이 올려 받은 파일과 같은 바이트인지 대조하지 못했다. 다르면 fetch_data 가 sha1 불일치로 멈춘다 — 그때 태그·길이를 확인하고 sha1 을 고친다.

| 곡 | sha1 | 길이(ffprobe) | 박 명확도(≥ 6) | 온셋 분당(≥ 300) | 300~3000 Hz(≤ 10 %) | 통합 음량 · 음량 폭(LRA) |
|---|---|---|---|---|---|---|
| Nightfall | `e053f5d70f10d3c9022f195e01fef5677d6b7ba8` | 263.445초 | 3.80 | 121.6 | 21.4 % | −14.4 LUFS · 10.4 LU |
| The Encounter | `78b4ae807a8be020b44e039355549aefae794322` | 306.625초 | 3.50 | 138.0 | 34.7 % | −17.9 LUFS · 17.1 LU |
| Intervention | `8146d921d456c4e30f66653572304234c5b68e42` | 258.325초 | 5.22 | 206.8 | 15.9 % | −14.6 LUFS · 10.5 LU |

- 등록 하한(rules audio.bgm_floor)은 세 곡 모두 세 항목 미달 → `floor_waiver`(사용자가 직접 고른 곡). 하한 값은 바꾸지 않았다.
- **음량 주의**: 세 곡은 뒤로 갈수록 커지는 곡이다. 믹서는 곡 전체 최대값 하나로만 맞추므로(`audio.mix.bed`) 앞부분이 작게 깔린다.
  `audio.mix.mix` 로 4분 믹스를 만들어 잰 추정(내레이션 견본 17초 반복, intensity 0.6 고정, 효과음 없음 — 실제 영상 측정이 아니다):

| 곡 | 음악 − 내레이션 평균 | 20초 구간별 최소 ~ 최대 |
|---|---|---|
| Patriarch(비교) | −22.9 dB | −23.4 ~ −22.6 |
| Nightfall | −26.3 dB | −34.2 ~ −22.8 |
| The Encounter | −33.5 dB | −51.8 ~ −28.1 |
| Intervention | −28.6 dB | −37.4 ~ −26.6 |

  판정 범위(rules audio.qa.music_under_narration_db)는 −24.5 ~ −20.5 dB 다. 그대로 쓰면 세 곡 다 "음악이 작다"로 `engine.mux` 가 멈출 수 있다. 곡 음량을 고르게 맞추는 처리는 아직 없다(사용자 결정 대기).
