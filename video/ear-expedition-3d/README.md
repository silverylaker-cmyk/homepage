# 귀·코·목 대탐험 3D (Ear, Nose & Throat Expedition 3D)

`../ear-expedition`의 도트 애니메이션을 Blender(Cycles)로 다시 만들고, 코와 목까지 확장한 3D 버전. 106초, 1280x720.
캐릭터·무대·악보·효과음은 모두 코드로 만들었습니다. 외부 에셋은 자막 글꼴(Jua, OFL)과 음악 연주용 사운드폰트(FluidR3 GM, MIT)뿐입니다.

| 파일 | 역할 |
| --- | --- |
| `common.py` | SDF 모델링, 재질, 털(헤어 커브), 카메라, 조명 |
| `bear.py` | 곰돌이 인형과 포즈(걷기, 등반, 손 흔들기) |
| `shots.py` | 거인, 귓바퀴, 외이도, 고막, 이소골, 달팽이관, 엔딩 |
| `shots_ent.py` | 난원창, 코, 섬모 파도타기, 입속, 목구멍, 성대 |
| `render.py` | 프리뷰/최종 렌더(중단 후 이어하기 가능) |
| `score.py` | 120 BPM 배경음악(MIDI 작성 → FluidSynth 연주) |
| `post.py` | 색보정, 자막, 박자에 맞춘 화면 펀치, 장면 전환, 효과음, 인코딩 |

```bash
pip install bpy numpy scipy scikit-image pillow fonttools      # Python 3.13, ffmpeg 필요
apt-get install fluidsynth fluid-soundfont-gm

SETS=giant,ear,canal,drum,bones,window,cochlea,nose,cilia,mouth,throat,cords,night
python render.py $SETS out --preview 3 --res 640x360 --samples 6   # 룩뎁
python render.py $SETS frames --res 1024x576 --samples 8                      # 최종 (4코어 CPU로 몇 시간)
python post.py frames ear_expedition_3d.mp4
```

초당 12프레임(스톱모션의 "on twos")으로 렌더하고 24fps로 인코딩합니다.
한 박자가 정확히 6프레임(0.5초)이라 샷 길이, 발걸음, 타격, 효과음이 모두 같은 박자 격자 위에 있습니다.
