# 귀 속 대탐험 3D (Ear Expedition 3D)

`../ear-expedition`의 도트 애니메이션을 Blender(Cycles)로 다시 만든 3D 버전. 약 62초, 1280x720.
캐릭터·무대·음악·효과음은 모두 코드로 만들었고, 외부 에셋은 자막 글꼴(Jua, OFL)뿐입니다.

| 파일 | 역할 |
| --- | --- |
| `common.py` | SDF 모델링, 재질, 털(헤어 커브), 카메라, 조명 |
| `bear.py` | 곰돌이 인형과 포즈(걷기, 등반, 손 흔들기) |
| `shots.py` | 무대 6종과 17개 샷의 연기·카메라 |
| `render.py` | 프리뷰/최종 렌더(중단 후 이어하기 가능) |
| `post.py` | 색보정, 자막, 장면 전환, 음악·효과음 합성, 인코딩 |

```bash
pip install bpy numpy scipy scikit-image pillow fonttools      # Python 3.13, ffmpeg 필요

python render.py giant,ear,canal,drum,bones,cochlea,night out --preview 3 --res 640x360 --samples 6   # 룩뎁
python render.py giant,ear,canal,drum,bones,cochlea,night frames --samples 8                          # 최종 (4코어 CPU 약 2시간)
python post.py frames ear_expedition_3d.mp4
```

초당 12프레임(스톱모션의 "on twos")으로 렌더하고 24fps로 인코딩합니다.
