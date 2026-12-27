# Third-party material

## Inside this repository

| What | Where | License |
|---|---|---|
| Fonts: Noto Sans TC, Noto Serif TC, Chiron GoRound TC, LXGW Marker Gothic, Iansui, Cubic 11, and for figures and Latin letters Anton, Archivo Black, Bangers, Bebas Neue, Bowlby One SC, Bungee, Caveat Brush, DM Serif Display, Fredoka, JetBrains Mono, Lilita One, Orbitron, Patrick Hand, Playfair Display, Press Start 2P, Righteous, Space Grotesk, Syne, Unbounded | `engine/assets/fonts` | SIL Open Font License 1.1. All copyright notices and the license are in `OFL.txt` next to the fonts. Changed: fewer characters, fixed weights, layout tables removed. Renamed subsets include LeReels Placard, LeReels Candy, LeReels Cockpit, LeReels Salon, LeReels Arcade, LeReels Diner and Tile Eleven. Tile Eleven (`pixel.ttf`) derives from [Cubic 11 v1.451](https://github.com/ACh-K/Cubic-11/blob/v1.451/README.md). Its reserved names are Cubic and 「俐方體」. |
| Icons: Phosphor Icons 2.1.1 | `engine/assets/icons.json` | MIT, text next to the file |
| Sound recordings: Kenney Interface Sounds and UI Audio | `engine/assets/sounds.npz` | CC0 1.0 (public domain). Many of the sounds you hear are computed and need no recording |
| Person finder: MediaPipe selfie segmentation (Google) | `engine/assets/person_finder.tflite` | Apache-2.0, text next to the file |
| Face finder: YuNet (Shiqi Yu, OpenCV Zoo) | `engine/assets/face_finder.onnx` | MIT, text next to the file |
| English word list, to tell names from ordinary words: SCOWL (Kevin Atkinson and others), sizes up to 60 | `engine/assets/words.txt.gz` | Free to use, copy, change and sell with its copyright notices, text next to the file |
| Voices in the sample recordings: spoken by Kokoro 82M (hexgrad), a speech model that is not included | `examples/coffee`, `docs/zh-TW` | Apache-2.0 for the model |

## Downloaded by the person on first use, never included here

| What | From | License |
|---|---|---|
| Parakeet TDT-CTC 110M, int8 (NVIDIA NeMo and Suno.ai), for English. Changed by sherpa-onnx: converted to ONNX and made smaller | github.com/k2-fsa/sherpa-onnx releases | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as stated on [its model card](https://huggingface.co/nvidia/parakeet-tdt_ctc-110m) |
| SenseVoice Small, int8 (FunAudioLLM, Alibaba) | github.com/k2-fsa/sherpa-onnx releases | [FunASR Model License 1.1](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE) |
| Paraformer small, int8 (FunASR, Alibaba), for Mandarin | github.com/k2-fsa/sherpa-onnx releases | [FunASR Model License 1.1](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE) |
| sherpa-onnx, OpenCC (Python), OpenCV | PyPI | Apache-2.0 |
| NumPy, skia-python (with Google's Skia), pybind11 | PyPI | BSD-3-Clause |
| jieba, pypinyin | PyPI | MIT |
| imageio-ffmpeg, only with `lereels setup --ffmpeg` | PyPI | BSD-2-Clause; the FFmpeg program inside it is GPL |
| FFmpeg, if it is already on the computer | the person's own installation | LGPL or GPL, depending on the build |
