# HW5 — CPU / Numba CUDA Ray Tracing

[과제 5 명세](https://sites.google.com/view/snucse-graphics2026/programming-assignment-5)에 맞춰 기존 Cornell Box 장면을 직접 ray tracing한다. 기존 CPU 구현을 기본으로 유지하고 `--device cuda`로 Numba CUDA 구현을 선택할 수 있다. OpenGL/PyGlet, Blender, 기성 ray tracing 렌더러는 사용하지 않는다. CPU에는 NumPy/Pillow/Numba가 필요하고, GPU에는 NVIDIA GPU와 `numba-cuda`가 추가로 필요하다. 교차·광학·BVH·경로 적분은 직접 작성한 코드다.

## 바로 실행

기존 프로젝트 환경 `snu_graphics_hjj`를 활성화한 뒤 `HW5` 폴더에서 실행한다.

```powershell
conda activate snu_graphics_hjj
cd HW5
python main.py
```

필요한 NumPy/Pillow/Numba는 이 환경에서 사용한다. 처음에는 320×240, 16 spp 미리보기를 만들며, 결과는 `outputs/cornell_preview.png`와 같은 이름의 JSON으로 저장된다. 결과를 보려면 PNG를 연다. 렌더링 창은 만들지 않는다.

저장소 루트에서는 `python HW5/main.py`로 실행한다. 자산 경로는 `main.py` 위치를 기준으로 찾는다.

처음 실행할 때는 Numba JIT 컴파일이 추가로 필요하다. 이후 실행은 캐시를 사용한다. 렌더링 시간과 JIT 준비 시간은 JSON에 분리해 기록한다.

## CUDA 실행

기존 `snu_graphics_hjj` 환경에서 CUDA 12 의존성을 추가한다. `environment.yml`에도 같은 의존성을 기록했다. NVIDIA 드라이버는 설치된 CUDA Toolkit과 호환되어야 한다. 설치 방식은 [Numba-CUDA 공식 문서](https://nvidia.github.io/numba-cuda/user/installation.html)를 따른다.

```powershell
conda activate snu_graphics_hjj
python -m pip install "numba-cuda[cu12]==0.30.4"
cd HW5
python main.py cuda-info

# 짧은 GPU 실행 확인
python main.py render --device cuda --width 32 --height 24 --spp 4 --max-depth 24 --diffuse-bounces 6 --output outputs/cuda_smoke.png

# 기존 CPU 경로
python main.py render --device cpu --preset preview

# 고샘플 GPU 실행 예시
python main.py render --device cuda --width 640 --height 480 --spp 4096 --max-depth 24 --diffuse-bounces 6 --checkpoint --pass-spp 128 --output outputs/cornell_cuda_4096.png
```

옵션 없이 `python main.py`를 실행하면 기존 CPU 경로다. GPU 기본 파일명은 `cornell_<preset>_cuda.png`로 CPU 출력과 구분한다. CUDA 초기화 실패는 오류로 반환한다. `compare`와 `benchmark`는 기존 CPU 경로를 유지한다.

GPU 경로도 텍스처, 면 광원·그림자, MIS, 광택, 재귀 반사·굴절, 매질 스택·흡수, 컵 내부 산란, AA·DOF 및 기능 on/off를 계산한다. 장면 구성·BVH 구축은 CPU에서 하고 배열을 GPU에 한 번 전송한다. 기본 FP32 경로 계산과 FP64 샘플 누적을 사용하며 `--cuda-precision float64`는 CPU 대조용이다. FP32에서는 반올림과 확률 분기 차이로 CPU와 픽셀 값이 조금 다를 수 있다.

커널은 픽셀 타일과 작은 샘플 배치로 나눠 실행한다. `--cuda-tile-pixels` 기본값은 16384이고 내부 배치는 기본적으로 한 번에 최대 8 spp다. `--pass-spp`는 진행 출력·체크포인트 간격이다. 전역 출력 배열, 경로별 매질 스택, BVH 스택의 메모리를 구분하고 깊이·VRAM을 검사한다. `--denoise`와 `denoise-file`의 후처리는 CPU에서 수행한다.

새 프로세스의 첫 GPU 실행에는 CUDA JIT 시간이 추가된다. `warmup_seconds`, 장면 전송 시간, 커널 실행 시간은 JSON에 나눠 기록한다. NumPy 2.5가 제거한 `row_stack` 별칭을 참조하는 numba-cuda 0.30.4의 초기화에는 일시적인 호환 처리를 적용하고 즉시 복원한다. 기존 CPU 소스와 NumPy/Numba 버전은 유지했다.

RTX 4060에서 작은 프레임·독립 광학 장면으로 CPU/GPU 대조를 검증했다. 검증 기록은 `outputs/cuda_validation.json`, 테스트는 `tests/test_cuda_backend.py`다. 성능은 아래의 짧은 반복 측정과 640×480·4096/16384 spp 전체 렌더 실측에 기록했다.

## CPU / GPU 짧은 속도 비교

현재 장면의 반사·굴절·컵 내부 산란을 켠 채 640×480, 최대 깊이 24, 난반사 6회, 광원 샘플 4개로 측정했다. CPU는 12스레드 FP64, GPU는 RTX 4060의 기본 FP32 경로 계산·FP64 누적이다. denoising 없이 CPU/GPU를 교대하여 각각 3회 실행한 중앙값이며 JIT·장면 구축·전송·파일 저장은 제외했다.

| 해상도 / spp | CPU | RTX 4060 | GPU 속도 배율 |
| --- | ---: | ---: | ---: |
| 640×480 / 8 spp | 2.456초 | 0.914초 | 2.69배 |
| 640×480 / 16 spp | 4.925초 | 1.632초 | 3.02배 |

짧은 측정에서 얻은 **4096 spp GPU 예상값**은 16 spp 중앙값에 `4096/16 = 256`을 곱한 약 418초(6분 58초)였다. 8·16 spp의 반복 측정 편차를 함께 보면 순수 렌더링은 약 6분 16초~7분 54초이며, 첫 CUDA JIT 약 16초와 장면 준비 등을 더해 전체 약 7~8분으로 추정했다. 이 범위는 짧은 측정의 환산값이며 통계적 신뢰 구간이 아니다. 실제 전체 렌더 측정은 다음 절에 기록했다. 서버 GPU에서는 해당 서버에서 다시 짧게 측정한다.

원시 측정과 계산은 `outputs/device_benchmark.json`에 저장했다. `HW5` 폴더에서 다음 명령으로 다시 측정할 수 있다. 긴 4096 spp 목표는 실행하지 않으며 기본 측정은 워밍업 후 75초의 시간 예산을 사용한다.

```powershell
python tools/benchmark_devices.py
```

## CPU / GPU 4096 spp 실측 비교

현재 장면을 **640×480, 4096 spp, 깊이 24, 난반사 6회, 광원 샘플 4개, seed 2026**으로 GPU에서 실제 렌더링했다. denoising 없이 기존 CPU 원본과 비교했으며 장면 설정·렌더링 옵션·노출·톤 매핑의 일치와 CPU 원본 해시 보존을 확인했다. CPU 시간은 기존 전체 렌더 기록이고, GPU 시간은 이번 한 번의 전체 실행 실측이다.

| 백엔드 | 순수 렌더링 시간 | 경로 계산 / 누적 정밀도 |
| --- | ---: | --- |
| CPU 12스레드 (기존 실측) | 1313.952초 / 21분 54초 | FP64 / FP64 |
| RTX 4060 (이번 실측) | 386.941초 / 6분 27초 | FP32 / FP64 |

렌더링 기준 GPU가 **3.40배** 빨랐다. GPU의 Python 프로세스 시작부터 종료까지는 **409.328초 / 6분 49초**로, import·장면/BVH 구축·CUDA 초기화·JIT·진행 이미지·최종 PNG/NPY/JSON 저장을 포함한다. 이 중 CUDA 커널 워밍업은 16.076초였다. 체크포인트 간격은 128 spp, 내부 CUDA 샘플 배치는 8 spp다.

컵 수면·하이라이트와 천장 반사는 시각적으로 거의 일치했다. 저장된 8-bit sRGB PNG의 전체 RGB RMSE는 **0.355/255**, PSNR은 **57.13 dB**, 전체 픽셀의 **99.96875%**는 모든 채널의 차이가 1 이하다. 검은 배경을 제외한 상자 영역의 PSNR도 51.69 dB였다. 다만 차이가 20을 넘는 고립된 픽셀이 3개 있고, 최대 차이는 (330, 367)에서 203이다. 기본 FP32/FP64 백엔드는 반올림·교차 판정·확률 경로 분기 차이로 일부 샘플이 달라질 수 있다. 실제 원본과 확대 차이 패널에 이 차이를 그대로 남겼다. CPU의 선형 RGB 샘플은 저장되어 있지 않아 픽셀 오차는 동일 톤 매핑의 PNG에서 계산했다.

- `outputs/cornell_pvc_reflection_cuda_ss4096.png`, `.json`, `.npy`: GPU 원본, 실행 메타데이터, 선형 RGB.
- `outputs/pvc_ss4096_cpu_cuda_comparison.png`: 왼쪽 CPU / 오른쪽 GPU 원본 비교.
- `outputs/pvc_ss4096_cpu_cuda_details.png`: 컵·천장·고립된 밝은 점의 CPU / GPU / 절댓값 차이×16 확대.
- `outputs/pvc_ss4096_cpu_cuda_comparison.json`: 시간·해시·영역별 PNG 오차·이전 예상값과의 비교.

## GPU 타일 설정 최적화

RTX 4060에서 현재 장면을 640×480, 32 spp, 깊이 24, 난반사 6회로 짧게 비교했다. 블록은 64스레드, 내부 샘플 배치는 8 spp, 진행 간격은 128 spp로 고정했다. 아래는 JIT·전송·저장을 제외한 3회 실행 중앙값이다. 실행 순서를 뒤집은 반복도 포함했다.

| 한 번에 처리하는 픽셀 수 | 렌더링 시간 | 기존 대비 속도 |
| --- | ---: | ---: |
| 16,384 (기본값) | 3.078초 | 1.00배 |
| 65,536 | 1.868초 | 1.65배 |
| 131,072 | 1.753초 | 1.76배 |

이 세 설정은 선형 RGB 배열, 광선 수, 삼각형 검사 수가 완전히 같았다. 현재 장면의 고샘플 실행에는 기존 옵션 `--cuda-tile-pixels 131072`를 사용할 수 있다. 기본 타일 크기와 광학 코드는 유지했다. 다음 명령으로 같은 설정의 고샘플 렌더링을 실행할 수 있으며, 실제 16384 spp 실행 결과는 다음 절에 기록했다.

```powershell
python main.py render --device cuda --width 640 --height 480 --spp 16384 --max-depth 24 --diffuse-bounces 6 --cuda-tile-pixels 131072 --pass-spp 128 --output outputs/cornell_cuda_16384.png
```

원시 결과는 `outputs/cuda_tuning.json`에 기록했다. 테스트한 더 큰 샘플 배치(32 spp)는 이미지·검사 수가 달라져 추천 설정에서 제외했으며 내부 배치는 기존 8 spp를 유지한다. 위 속도 배율은 32 spp의 실측이다. 아래에 640×480·16384 spp의 실제 시간을 기록했으며, 원본 해상도에서의 속도 배율은 해당 해상도에서 추가 실측이 필요하다.

같은 샘플러에서 Monte Carlo 노이즈의 전형적인 오차는 대략 `1/sqrt(spp)`에 비례한다. 4096→8192 spp는 오차 약 71%, 4096→16384 spp는 약 50%를 기대한다([PBRT: Monte Carlo Basics](https://pbr-book.org/4ed/Monte_Carlo_Integration/Monte_Carlo_Basics)). 현재 카메라와 일부 광원 샘플에는 층화가 있지만, 다중 반사·굴절·산란의 난수는 xorshift를 사용한다. 후처리 없이 같은 샘플 수에서 노이즈 감소를 노리는 다음 구현 후보는 경로의 여러 난수 차원을 고르게 배치하는 [scrambled Sobol 샘플링](https://pbr-book.org/4ed/Sampling_and_Reconstruction/Sobol_Samplers)과 분산에 따라 픽셀별 광선 수를 조절하는 adaptive sampling이다. 이 두 기능은 아직 구현하지 않았다.

## GPU 4096 / 16384 spp 실측 비교

타일 크기 **131072**, 해상도 **640×480**, **16384 spp**로 실제 렌더링했다. 기존 GPU 4096 spp와 같은 장면·카메라·노출·광학 옵션(깊이 24, 난반사 6회, 광원 샘플 4개, seed 2026)을 사용했으며 두 결과 모두 denoising 없이 비교했다. GPU 경로는 FP32, 누적은 FP64, 블록은 64스레드, 내부 샘플 배치는 8 spp, 체크포인트 간격은 128 spp다.

| GPU 결과 | 타일 크기 | 순수 렌더링 시간 | 전체 Python 프로세스 시간 |
| --- | ---: | ---: | ---: |
| 기존 4096 spp | 16384 | 386.941초 / 6분 27초 | 409.328초 / 6분 49초 |
| 이번 16384 spp | 131072 | **927.270초 / 15분 27초** | **957.627초 / 15분 58초** |

전체 프로세스 시간에는 import·장면/BVH 구축·CUDA 초기화/JIT·진행 PNG·최종 PNG/NPY/JSON 저장이 포함된다. 이번 CUDA 커널 워밍업은 15.773초였다. 샘플 수는 4배, 렌더링 시간은 2.396배였으며 샘플 수로 환산한 처리량은 기존 기록 대비 1.669배다. 이 처리량 비율은 서로 다른 spp의 두 실행에서 얻은 값이다. 앞선 짧은 벤치마크로 추정한 881.418초보다 실제 순수 렌더링은 약 5.2% 더 걸렸다.

전체 화면과 컵·벽·천장 확대에서 입자 노이즈가 줄고 수면 경계와 반사 하이라이트가 유지됐다. 평탄한 천장 패치의 저주파 기울기를 뺀 선형 휘도 RMS 지표는 이전의 약 50.2%였다. 이 값은 단일 이미지의 공간 변동 지표이며 실제 샘플 분산이나 정답 영상에 대한 오차는 아니다. 영역의 조명 변화와 극단적으로 밝은 샘플의 영향이 남는다. 16384 spp 영상의 컵 하단 (282, 370)에는 고립된 밝은 점 하나가 관찰돼 원본과 확대 이미지에 그대로 보존했다.

- `outputs/cornell_pvc_reflection_cuda_ss16384.png`, `.json`, `.npy`: 필터를 적용하지 않은 16384 spp 원본·실행 기록·선형 RGB.
- `outputs/pvc_cuda_4096_vs_16384.png`: 왼쪽 기존 GPU 4096 spp / 오른쪽 GPU 16384 spp의 전체 화면 비교.
- `outputs/pvc_cuda_4096_vs_16384_details.png`: 같은 순서의 컵·벽·천장 확대. nearest-neighbor로 확대했다.
- `outputs/pvc_cuda_4096_vs_16384.json`: 시간·해시·조건 일치·영역별 공간 변동 지표. 기존 4096 spp PNG/JSON/NPY의 해시 보존도 확인했다.
- `outputs/photo_vs_cuda_ss16384.png`: 왼쪽 실제 사진 / 오른쪽 필터 없는 GPU 16384 spp 비교. 실제 사진 4128×3096을 표시용으로 640×480에 축소하고 렌더링과 같은 크기로 배치했다.

컵 하단 밝은 점의 최초 진단은 `outputs/cup_bright_point_diagnosis.json`에 기록했다. 픽셀 (282, 370)의 0-based 샘플 11442 하나가 휘도의 약 99.994%를 차지했으며 GPU FP32에서 최대 채널 약 9.1×10^7이 재현됐다. 같은 초기 광선과 RNG state로 GPU FP64 및 CPU FP64에서는 약 0.6 수준이었다. 이후 아래와 같이 원인을 좁혀 수정했다.

## FP32 컵 하단 밝은 점 수정과 짧은 검증

컵 내부 산란점에서 광원으로 이어지는 직선 shadow connection이 거의 평행한 삼각형 8000을 다시 맞혔다. FP32 반올림으로 같은 면을 이미 빠져나온 뒤에도 32회 다시 교차했고, 매번 유전체 출구의 `eta^2` 보정을 중복 적용해 투과율이 약 3.2×10^9까지 증폭됐다. GPU의 직선 그림자 연결에만 직전 삼각형 제외를 적용했다. 직선은 같은 평면 삼각형을 두 번 통과하지 않으므로 반사·굴절 경로의 계산이나 광원 연결 방향을 바꾸지 않고 재교차를 막는다. FP32 경로 계산과 FP64 누적은 유지했다.

전체 영상을 다시 렌더링하는 대신 문제 픽셀을 원래의 16384 spp로 재현했다. 같은 64픽셀 실행 문맥과 8 spp 묶음을 병렬 재현하는 진단 커널을 사용하며 전체 프레임은 만들지 않는다. 문제 샘플은 `[86878416,81976760,90989120]`에서 `[0.681526,0.570288,0.618674]`로 줄어 CPU FP64 기준과 일치했다. 픽셀 평균은 `[5302.95,5003.77,5553.94]`에서 `[0.314649,0.300545,0.406094]`, 표시 RGB는 `[255,255,255]`에서 `[175,173,186]`으로 정상화됐다. 실제 밝은 반사 샘플(최대 약 95.66)은 유지했다. radiance clipping이나 denoising을 적용하지 않았다.

같은 원래 장면·640×480·32 spp·타일 131072에서 전후를 각각 3회 교대 측정한 중앙값은 **1.850초 → 1.863초**였다. 차이는 약 **0.68%**로 측정 변동 수준이다. JIT·전송·저장 시간은 제외했다. 전체 테스트 32개가 통과했으며 문제 광선과 실제 하이라이트, sparse replay와 전체 프레임의 샘플 일치를 회귀 검사에 추가했다. 검증 기록은 `outputs/fp32_firefly_fix_validation.json`, 픽셀 재현 결과는 `outputs/cuda_pixel_replay_fixed.json`이다.

기본 재질이 바뀌어도 과거 렌더의 장면과 옵션으로 해당 픽셀만 다시 확인할 수 있다.

```powershell
python tools/replay_cuda_pixel.py --reference outputs/cornell_pvc_reflection_cuda_ss16384.json --x 282 --y 370 --output outputs/cuda_pixel_replay_fixed.json
```

기존 16384 spp PNG/NPY는 수정 전의 전체 렌더 기록으로 보존했다. 위 검증은 수정된 픽셀의 재현이며, 수정 후의 고샘플 전체 영상은 아직 생성하지 않았다.

## 사진에 맞춘 소폭 색상 보정

수정된 FP32 경로로 320×240·256 spp 원본 미리보기 세 가지를 비교한 뒤, 뒤벽과 붉은 벽의 색만 소폭 조정했다. 뒤벽의 선형 반사색은 `[0.625,0.72,0.82]`→`[0.59,0.72,0.82]`, 붉은 벽은 `[0.693,0.0704,0.0825]`→`[0.68,0.065,0.0725]`다. 같은 영역의 평균 RGB 색상 RMSE는 뒤벽 **3.72→2.00**, 붉은 벽 **5.16→2.10**이었다. 이 지표는 정합이 완벽하지 않은 사진의 색상 비교용이며 전체 화질 점수가 아니다. 컵의 산란·표면 혼합을 낮춘 후보는 선택 영역의 색상 차이가 커져 채택하지 않았다. 최종 값은 `scene.json`에 반영했다.

- `outputs/photo_refinement_comparison.png`: 사진 / 색상 보정 전 / 보정 후, 320×240 표시. 두 렌더는 같은 256 spp·seed이며 denoising 없이 비교했다.
- `outputs/photo_refinement_before.png`, `photo_refinement_after.png`와 같은 이름의 JSON: 두 미리보기 원본과 장면/실행 설정.
- `outputs/photo_refinement_metrics.json`: 후보별 영역 색상 비교와 최종 선택 기록.

## 생성한 결과

- `outputs/cornell_cuda_2560x1920_ss32768.png`: 사용자가 실행한 FP32 수정 후 고해상도 결과. 2560×1920, 32768 spp, GPU 타일 131072, denoising 없음. 기록된 순수 렌더 시간은 **19,756.55초 = 5시간 29분 17초**, 진행 이미지 복사·저장 등을 포함한 렌더 루프는 **5시간 34분 39초**다. 아래의 최신 재질 보정 전 결과로 보존한다.
- `outputs/material_v2_{ceiling,box_front,box_side,mint}.png`와 같은 이름의 JSON: 최신 설정의 GPU 부분 렌더. 앞면 4096 spp, 나머지 2048 spp이며 denoising은 없다. `*_comparison.png`는 사진 / 기존 32768 spp 전체 렌더의 축소·크롭 / 최신 부분 렌더 순서다. 샘플 수와 출력 해상도가 다르므로 노이즈 비교가 아니라 재질·명암 확인용이다.
- `outputs/material_v2_validation.json`: 보정 전후 설정, 부분 렌더 영역·시간, 사진과의 선택 영역 색상 비교 및 검증 기록.
- `outputs/cornell_material_v3_brightness_preview_480x360_ss2048.png`와 같은 이름의 JSON/NPY: 전역 명암 곡선을 해제한 이전 480×360·2048 spp 전체 미리보기. denoising은 없다. `outputs/material_v3_brightness_comparison.png`는 이전의 어두운 미리보기 / 밝기 복원 미리보기 순서이며, `outputs/material_v3_brightness_validation.json`에 동일 샘플·색 변환 검증을 기록한다.
- `outputs/cornell_material_v4_wet_cup_preview_480x360_ss2048.png`와 JSON/NPY: 컵 표면·물 접촉 경계·상자 상단 굴곡을 적용한 이전 전체 미리보기. `photo_vs_material_v4_preview.png`는 사진 / 당시 렌더, `material_v4_{cup,box_logo}_comparison.png`는 해당 영역의 사진 / 별도 부분 렌더다. 모두 denoising 없이 2048 spp이며 `material_v4_validation.json`에 설정·시간·밝기 영역·검증 결과를 기록한다.
- `outputs/cornell_material_v5_meniscus_preview_480x360_ss2048.png`와 JSON/NPY: 현재의 더 투명한 컵, 메니스커스 반사, 민트 그림자와 상자·천장 광택 보정. `photo_vs_material_v5_preview.png`는 사진 / 최신 렌더, `material_v5_details_comparison.png`는 부분별 사진 / 이전 고해상도 결과 / 최신 부분 렌더다. 모두 denoising 없이 2048 spp이며 `material_v5_validation.json`에 후보·영역·시간·검증을 기록한다.
- `outputs/cornell_pvc_reflection.png`, `cornell_pvc_reflection_denoised.png`: 천장 PVC의 반사까지 보정한 현재 장면. 640×480, 256 spp 원본과 2단계·강도 0.8의 필터 사본이다.
- `outputs/cornell_pvc_reflection_ss4096.png`: 같은 현재 장면을 640×480, 4096 spp로 렌더링한 원본. denoising은 적용하지 않았다. 2048 spp의 두 배 샘플이며 실행 시간은 같은 이름의 JSON에 기록한다.
- `outputs/cornell_pvc_reflection_ss4096_denoised.png`: 저장된 4096 spp PNG에 한 단계의 보수적인 후처리를 적용한 사본. 전체 혼합은 55%, 컵·물은 최대 35%이며 큰 대비의 세부는 더 약하게 처리한다. PNG에서 복원한 근사 radiance와 추정 노이즈를 쓰며, 실제 샘플 분산을 복구한 결과는 아니다.
- `outputs/pvc_ss4096_denoising_comparison.png`, `pvc_ss4096_denoising_details.png`: 실제 사진/4096 spp 적용 전/같은 4096 spp 적용 후 비교. 추가 supersampling은 실행하지 않았다.
- `outputs/pvc_ss4096_comparison.png`, `pvc_ss4096_details.png`: 실제 사진/현재 256 spp 약한 denoising/현재 4096 spp 원본의 비교. 상세 이미지에는 천장과 컵 확대를 포함한다.
- `outputs/pvc_ceiling_comparison.png`, `pvc_ceiling_comparison_raw.png`: 사진/보정 전/보정 후의 천장 확대. 전후 모두 같은 카메라의 천장 영역을 1024 spp로 따로 계산했다. 첫 파일은 동일한 약한 필터를 적용하고, 두 번째 파일은 필터 없는 원본이다.
- `outputs/pvc_reflection_comparison.png`: 사진/보정 전/보정 후 전체 장면 비교. 전후 모두 640×480, 256 spp 및 동일한 약한 필터다.
- `outputs/cornell_material_match.png`: 컵·벽 보정 단계의 장면(천장 반사 보강 전). 640×480, 256 spp 원본이며 denoising을 적용하지 않았다.
- `outputs/cornell_material_match_denoised.png`, `material_match_denoising_comparison.png`: 같은 256 spp 영상에 기존 3단계 denoising을 적용한 사본과 사진/원본/필터 사본 비교. 필터용 선형 RGB·분산을 동일 설정과 seed로 재생성하고 기존 원본과 픽셀 일치를 확인했다.
- `outputs/cornell_material_match_denoised_soft.png`: 256 spp 원본에 기본 2단계·강도 0.8의 약한 denoising을 적용한 사본. 필터 결과 80%와 원본 20%를 선형 RGB에서 혼합해 작은 수면 경계와 하이라이트를 남긴다.
- `outputs/cornell_material_match_ss2048.png`: 같은 장면·해상도에서 2048 spp로 렌더링한 원본. denoising을 적용하지 않는다. 비교는 `outputs/material_match_quality_comparison.png`에 저장한다.
- `outputs/material_match_denoising_strength.png`: 사진/이전의 강한 필터/약한 필터 및 컵 확대 비교. 이전 결과를 보존하기 위해 이번 약한 사본은 `_denoised_soft.png`에 따로 저장했다. CLI의 기본 필터 출력 이름은 계속 `*_denoised.png`다.
- `outputs/photo_vs_material_match.png`, `material_match_details.png`: 사진/현재 결과 및 사진/보정 전/보정 후 확대 비교. 보정 전은 기존 2048 spp 영상이다.
- `outputs/material_match_metrics.json`: 동일한 재질 영역에서 측정한 사진과의 RGB 차이. 구도가 완전히 정합된 품질 점수는 아니다.
- `outputs/cornell.png`: 기본 최종 설정으로 렌더링한 원본. 정확한 해상도·spp·시간은 `cornell.json`에 기록한다.
- `outputs/cornell_denoised.png`: 원본에서 guide 기반 노이즈를 줄인 사본.
- `outputs/reference.png`: 실물 사진 / HW4 / HW5 필터 사본 비교.
- `outputs/photo_vs_render.png`: 실물 사진 / 현재 HW5 필터 사본 비교.
- `outputs/denoising_comparison.png`: 같은 512 spp 원본과 필터 사본 비교.
- `outputs/comparison/features.png`: 8가지 효과의 비교.
- `outputs/benchmark/timings.json`, `timing.png`: 실제 BVH 성능 측정.

128×96, 4 spp, 3회 교대 실행의 중앙값과 두 선형 RGB 영상의 차이는 `outputs/benchmark/timings.json`을 참조한다. JIT·구축·저장 시간을 제외한 값과 BVH 구축 비용을 구분한다. 검증 결과는 `outputs/verification.json`, 항목별 요구사항 대조는 `REQUIREMENTS.md`에 기록한다.

현재 기본 설정은 `scene.json`이며 `python main.py`에도 바로 적용된다. 최신 전체 미리보기는 `cornell_material_v5_meniscus_preview_480x360_ss2048.png`다. `material_v4_*`, `material_v3_brightness_*`와 `material_v2_*`는 이전 설정의 검증 기록이다. `photo_refinement_*`는 이전 벽 색상 보정 기록이고, `cornell_pvc_reflection*`는 FP32 재교차 수정과 벽 색상 보정 전, `cornell_material_match*`는 천장 반사 보강 전 기록이다. 기존 보고서·제출 ZIP과 나머지 출력도 앞선 설정으로 생성한 기록이다. 최신 설정의 고해상도 전체 영상은 아직 새로 렌더링하지 않았다. 현재 장면의 전체 결과를 새로 만들려면 다음을 실행한다.

```powershell
python main.py render --width 640 --height 480 --spp 256 --max-depth 24 --diffuse-bounces 6 --output outputs/cornell_pvc_reflection.png

# 약한 denoising: 필터 80% + 원본 20%, 작은 커널 두 단계
python main.py render --width 640 --height 480 --spp 256 --max-depth 24 --diffuse-bounces 6 --denoise --denoise-strength 0.8 --denoise-iterations 2 --output outputs/cornell_pvc_reflection.png

# denoising 없이 카메라·광원·경로 샘플만 증가
python main.py render --width 640 --height 480 --spp 2048 --max-depth 24 --diffuse-bounces 6 --output outputs/cornell_pvc_reflection_ss2048.png

# 한 단계 높은 4096 spp: 동일 해상도, denoising 없이 렌더링
python main.py render --width 640 --height 480 --spp 4096 --max-depth 24 --diffuse-bounces 6 --output outputs/cornell_pvc_reflection_ss4096.png

# 이미 저장된 PNG의 약한 후처리: 장면과 카메라는 같은 이름의 JSON에서 읽는다.
# 새 path tracing 없이 1회 필터, 전체 55% / 컵·물 최대 35% 혼합
python main.py denoise-file outputs/cornell_pvc_reflection_ss4096.png --strength 0.55 --detail-strength 0.35 --iterations 1
```

## 샘플 수와 서버 실행

같은 해상도·장면·경로 깊이에서 `--spp`를 `2^N`배 늘리면 렌더링 시간도 대략 `2^N`배다. 현재 PC의 12개 CPU 스레드, 640×480, 4096 spp에서 측정한 1313.95초를 기준으로 `T(S) ≈ 1313.95 × S/4096`초로 추정할 수 있다. 다음 값은 추가 렌더링 없이 계산한 추정이다.

| spp | 현재 CPU 기준 시간 |
| --- | --- |
| 4096 | 21분 54초 (실측) |
| 8192 | 약 44분 |
| 16384 | 약 1시간 28분 |
| 32768 | 약 2시간 55분 |
| 65536 | 약 5시간 50분 |

가로·세로 해상도를 각각 `2^N`배 늘리면 픽셀 수가 `4^N`배가 되므로 같은 spp에서 시간도 대략 `4^N`배다. 위 시간표는 기존 CPU 구현의 측정값이다. 기본 CPU 경로는 `njit(parallel=True)`/`prange`로 실행하며, 새 GPU 경로는 `--device cuda`로 선택한다. 현재 RTX 4060의 4096 spp 실측은 위 CPU/GPU 비교 절을 참조한다. 서버의 실행 시간은 해당 장비의 짧은 기준 렌더로 별도 추정한다.

## 렌더링 옵션

```powershell
# 중간 품질: 640×480, 64 samples/pixel
python main.py render --preset draft --output outputs/draft.png

# 640×480, 512 spp, 깊이 24, 난반사 경로 6회
python main.py render --width 640 --height 480 --spp 512 --max-depth 24 --diffuse-bounces 6 --checkpoint --denoise --save-linear --output outputs/cornell_640.png

# 높은 해상도: 960×720, 512 spp
python main.py render --preset final --checkpoint --denoise --save-linear --output outputs/cornell.png

# 얕은 심도: aperture는 장면 단위의 렌즈 반지름
python main.py render --preset draft --aperture 0.045 --focus-distance 6.9 --output outputs/dof.png
```

| 옵션 | 의미 |
| --- | --- |
| `--preset preview/draft/final` | 해상도·spp·경로 깊이 기본값. 개별 옵션이 우선한다. |
| `--device cpu/cuda` | `render`의 실행 장치. 기본 cpu. |
| `--cuda-device` | 사용할 NVIDIA GPU 번호. 기본 0. |
| `--cuda-precision float32/float64` | GPU 경로의 계산 정밀도. 기본 float32, 누적은 항상 float64. |
| `--cuda-block-size` | GPU 블록의 스레드 수. 32/64/128/256, 기본 64. |
| `--cuda-tile-pixels` | 커널당 최대 픽셀 수. 기본 16384. GPU 메모리 부담 조절용. |
| `--width`, `--height`, `--spp` | 이미지 크기와 픽셀당 카메라 샘플 수 |
| `--max-depth` | 유전체 경계까지 포함한 최대 광선 경로 길이 |
| `--diffuse-bounces` | 난반사 방향으로 이어 가는 경로 횟수 상한 |
| `--light-samples` | 첫 표면의 직접 면 광원 샘플 수. 이후 표면은 1개. |
| `--threads` | 사용할 CPU 스레드 수 |
| `--seed` | 결과를 재현하기 위한 난수 seed |
| `--aperture`, `--focus-distance` | thin-lens 반지름과 초점 거리. aperture=0이면 pinhole. |
| `--exposure` | 저장 전 Reinhard tone mapping에 적용하는 노출 |
| `--config` | 기본 `scene.json` 대신 사용할 장면 설정 |
| `--checkpoint`, `--pass-spp` | 일정 spp마다 `*_progress.png` 갱신. 중단돼도 마지막 미리보기가 남는다. |
| `--save-linear` | PNG/JSON 외에 tone mapping 전 RGB `.npy` 저장 |
| `--denoise` | raw 결과를 보존하고 `*_denoised.png`와 JSON/선택적 NPY를 추가 저장 |
| `--denoise-strength` | 필터 혼합 비율 0~1. 기본 0.8, 0이면 원본, 1이면 필터 결과 전부. `--denoise`와 함께 사용. |
| `--denoise-iterations` | 필터 단계 수 1~5. 기본 2. 이전의 강한 설정은 `--denoise-strength 1 --denoise-iterations 3`. |

`--no-shadows`, `--hard-shadows`, `--no-reflections`, `--no-refraction`, `--no-indirect`, `--no-textures`, `--no-aa`, `--no-absorption`, `--no-bvh`로 효과를 끌 수 있다. `--no-refraction`에서는 컵과 물을 회색 불투명 재질로 바꿔 굴절 유무를 드러낸다. `--no-aa`는 광원·반사 샘플 수를 유지하면서 카메라 광선을 픽셀 중앙에 고정한다.

렌더의 기본 출력 이름은 `cornell_<preset>.png`다. 같은 명령을 다시 실행하면 동일 이름의 출력이 갱신되므로 여러 버전을 보관하려면 `--output`으로 이름을 지정한다.

## 구현과 과제 요구사항

| 명세 | 구현 |
| --- | --- |
| Ray casting, shadow rays, penumbra | Möller–Trumbore 삼각형 교차, 사각형 천장 면 광원의 층화 샘플링, RGB 가시성 검사 |
| 재귀 반사/굴절 | 광선이 맞은 실제 표면에서 후속 경로 추적. 정확한 비편광 Fresnel, Snell, 전반사, IOR 매질 스택, Beer–Lambert 흡수 |
| 사진에 필요한 효과와 on/off 비교 | 인쇄 텍스처의 선형 RGB bilinear 조회, 정규화된 수정 Phong 광택, 다중 반사 간접광·색 번짐, 컵·물의 유한 두께, 실제 가림, `compare` |
| 추가 영상 효과 | 층화 supersampling AA, thin-lens DOF, 선택적 guide 기반 노이즈 제거 |
| 공간 자료구조 및 시간 비교 | 12-bin SAH BVH, AABB slab test, 가까운 노드 우선 순회, 같은 광선을 쓰는 brute-force 경로와 `benchmark` 비교 |
| 실물/HW4와 비교 | 원본 사진과 HW4 사본을 사용한 `reference.png`, 같은 설정의 기능별 `features.png` |

재귀 rendering equation은 Python 함수 호출 대신 경로 상태를 갱신하는 루프로 계산한다. 광택 BRDF와 cosine 난반사를 확률적으로 샘플링하고, 면 광원 샘플과 BSDF 샘플을 power-heuristic MIS로 결합한다. 깊이 4 이후에는 Russian roulette로 경로를 끝낸다. 유전체에서는 Fresnel 비율에 따라 반사 또는 굴절 경로를 선택하며, 전반사는 항상 반사한다. 매질 진입/이탈과 `eta²` radiance 보정은 실제 경계를 통과할 때 처리한다.

컵은 내벽·외벽·바닥·입구 띠가 이어진 속이 빈 닫힌 메시다. 물도 수면의 작은 meniscus, 옆면, 바닥이 이어진 닫힌 부피다. 컵의 플라스틱 내부에서는 지수분포로 다음 산란 거리를 뽑고, 경계 전에 산란하면 균일한 구면 방향으로 경로를 이어 간다. 이 균질·등방성 부피 산란, 약한 Lambert 계면 혼합, GGX 거친 반사·굴절로 반투명 플라스틱을 표현한다. 최신 재질의 Lambert 혼합은 3.5%다. 경계 굴절과 RGB Beer 흡수는 유지한다. 바닥과 정확히 겹치는 경계는 작은 간격으로 분리했고, 같은 거리의 교차점은 삼각형 ID 순서로 고정해 가속 순서에 따른 결과 차이를 막았다.

기본 장면은 12,196개 삼각형이며 카메라와 UV는 HW4의 보정값을 이어받는다. 실제 장면에 투명한 컵·물과 광택 PVC·포장지가 있으므로 별도 합성 구체를 추가하지 않았다. `scene.json`에서 카메라, 광원 radiance, 재질 반사율·광택·굴절률·흡수·산란 계수를 바꿀 수 있다. `plastic.scattering`은 장면 길이 단위당 산란 계수이며 0이면 기존의 맑은 유전체 경로다. 천장 광원의 `directional_power`는 `L_e(theta) = L_peak * cos(theta)^power`로 수직 아래 방향에 빛을 모으며, 생략하거나 0으로 설정하면 기존의 일정 radiance 면 광원이다. 광원 크기·위치와 바닥/나무 재질은 이번 보정에서 바꾸지 않았다. 모든 보정값은 사진에 맞춘 유효 매개변수이며 실측 데이터가 아니다.

천장 PVC는 초기 반사 강도 0.14·Phong 지수 28에서 반사를 좁히는 방향으로 조정해 천장 앞쪽에 포장지의 붉은 면과 무늬가 비치도록 했다. 최신 설정은 반사 강도 0.34·지수 900이며, 아래에 설명한 붉은 기 보정도 적용한다. 반사 광선은 장면의 실제 삼각형과 인쇄 텍스처를 조회하며, 재질값은 사진에 맞춘 조절값이다.

## 고해상도 결과를 바탕으로 한 재질·명암 보정

2560×1920·32768 spp 결과와 실물 사진을 비교해 네 부분을 조정했다. 천장 반사색의 청록 편향 `[0.89,1,1]`을 중립 `[1,1,1]`로 바꾸고 반사를 조금 넓혀 붉은 벽·포장지의 색이 보이도록 했다. 박스는 면별로 `box` 설정을 상속하고 `box_front`, `box_right` 등에서 일부 값만 덮어쓸 수 있다. 앞면의 광택은 0.045→0.10, 지수는 20→128로 바꾸어 인쇄된 포장지 위에 장면의 실제 반사가 겹친다. 옆면은 별도의 반사색과 약한 광택으로 어둡게 했다. 민트 도넛은 색상을 `[0.20,0.70,0.40]`로 소폭 조정하고 약한 무광택 재질을 사용한다.

현재 `scene.json`은 `display.contrast=1.0`, `display.pivot=0.4`로 전역 휘도 S 곡선을 해제했다. 벽과 바닥까지 함께 어두워지는 것을 막고 기존 Reinhard→sRGB 밝기로 출력한다. 노출 2.4와 광원은 유지하며, 천장·박스 앞면과 옆면·민트의 재질 보정도 유지한다. 과거 `material_v2_*` 및 v2 전체 미리보기에는 contrast 1.35가 적용되어 있다.

선택적 명암 곡선 기능은 유지한다. 활성화하면 Reinhard 뒤·sRGB 변환 전에 휘도 pivot을 기준으로 명암을 바꾸고 RGB 비율은 클리핑 전까지 유지한다. 주변 픽셀을 섞는 denoising이 아니고, 저장된 선형 RGB `.npy`에는 영향을 주지 않는다. 설정을 생략하거나 contrast를 1로 하면 기존 색 변환과 같다. 진행 PNG와 최종 PNG에 동일하게 적용하고, `denoise-file`도 메타데이터의 곡선을 역산한다. 클리핑·양자화로 복원이 불가능한 픽셀은 원본 값을 보존한다.

원래 카메라 투영을 유지하는 `tools/render_region.py`로 필요한 영역만 새로 추적했다. 전체 이미지를 다시 렌더링하거나 사진의 반사를 합성한 것이 아니다. 예를 들어 HW5 폴더에서 다음과 같이 앞면만 확인할 수 있다.

    python tools/render_region.py --bounds 298 176 381 373 --spp 4096 --output outputs/box_front_region.png

기존 고해상도 결과를 보존하며 같은 품질로 새 설정을 실행하려면 출력 이름을 달리한다. 아래 명령은 denoising 없이 FP32·타일 131072를 사용한다.

    python main.py render --device cuda --cuda-precision float32 --cuda-tile-pixels 131072 --width 2560 --height 1920 --spp 32768 --max-depth 24 --diffuse-bounces 6 --light-samples 4 --pass-spp 128 --checkpoint --save-linear --output outputs/cornell_cuda_2560x1920_ss32768_material_v5_meniscus.png

컵 표면의 `materials.plastic.roughness`는 등방성 GGX의 alpha이며 0은 기존 매끈한 경계다. v4에서는 0.10, 최신 v5는 0.006이다. visible normal을 샘플링한 뒤 Fresnel 확률로 반사/굴절을 선택하고, correlated Smith의 `G/G1`과 굴절의 eta²를 경로 가중치에 반영한다. 이미지 필터가 아니라 광선이 퍼지는 모델이며 CPU와 CUDA에 같은 공식을 구현했다. 유전체 표면의 광원 기여는 BSDF 방향으로 추정하며, shadow connection은 기존의 직선 근사를 유지한다.

`geometry.water_contact=true`는 물의 옆면과 바닥을 컵 내벽에 맞춘다. FP32에서도 정확히 겹치는 면의 교차 순서에 의존하지 않도록 플라스틱 내부로 약 0.015 mm의 작은 수치 겹침을 둔다. 현재 매질 아래에서 빠져나오는 비활성 경계는 스택만 갱신하며, 굴절·거칠기·Lambert 코팅을 다시 적용하지 않는다. 컵 벽을 가로지르는 검사에서 공기→플라스틱→물→플라스틱→공기 순서를 확인했다. 이 설정을 생략하면 기존 공기 틈 형상을 재현한다.

`geometry.box_logo_bulge=0.018`은 한자가 있는 앞면 상단에 최대 약 1.8 mm의 완만한 돌출을 추가한다. 인쇄된 글자의 그림자와 UV는 유지하며 실제 위치와 법선을 함께 바꾼다. 변형 가장자리에서는 높이와 기울기가 0이 되어 나머지 면·모서리와 이어진다. 기존 가운데의 약한 휨도 유지한다. 노출 2.4, display contrast 1.0, 광원, 벽·바닥 재질은 변경하지 않았다.

2048 spp 전체 미리보기의 순수 렌더 시간은 88.665초였다. 별도 컵 확대 영역은 47.045초, 상자 상단은 14.186초이며 첫 영역의 CUDA 초기 컴파일 등은 별도다. 이전 밝기 복원 미리보기와 같은 벽·바닥 영역의 평균 표시 휘도 차이는 약 -0.26%~+0.01%였다. 전체 화질 점수가 아니라 밝기 설정 유지 확인용이다. 테스트 43개가 통과했으며 실제 접촉부 IOR 순서, 중복 코팅 방지, 거친 경계의 에너지 한계, CPU/GPU 일치, UV·상자 경계 보존 및 기존 FP32 문제 광선을 검사했다.

## 메니스커스 반사와 국소 재질 보정

최신 v5는 수면의 밝은 띠가 표면 거칠기로 흐려지지 않도록 컵의 GGX alpha를 0.10→0.006, 부피 산란 계수를 14→8, Lambert 계면 혼합을 0.08→0.035로 낮췄다. 물 자체의 IOR·흡수는 유지한다. 컵을 더 투명하게 하고 수면의 반사·굴절을 더 선명하게 드러내는 방향이다.

`geometry.meniscus_profile="circle"`, `meniscus_height=0.012`, `meniscus_width=0.028`은 벽 근처 폭 약 2.8 mm, 높이 약 1.2 mm의 원호 수면이다. 접촉부에서 무한히 가팔라지는 기존 타원호 대신 유한한 끝 기울기의 곡면을 사용해 반사 법선이 더 넓게 분포하도록 한다. 곡면 위치와 법선을 함께 계산하며, 수면을 발광시키거나 흰 띠를 합성하지 않는다. 물·컵의 접촉 처리는 유지한다. 음수 높이도 지원하며, 어느 방향이든 실제 접촉 링 높이에 옆면을 연결해 닫힌 메시를 유지한다. 이 형상은 사진 보정용 근사이며 실제 유체·접촉각 시뮬레이션은 아니다. 설정이 없는 과거 장면은 기존 높이 0.004·폭 0.012의 타원호를 그대로 재현한다.

민트의 위쪽 색상과 무광택 재질은 유지하고 `materials.mint.lower_tint=0.76`을 추가했다. 높이에 따른 부드러운 선형 반사율 텍스처로 아랫부분만 낮추며, 위쪽 약 28%는 원래 색상 그대로다. 실제 메시의 높이 UV와 기존 CPU/CUDA bilinear texture lookup을 사용한다. 재질 색상 보정이며 화면 명암이나 간접광 가중치를 조작하지 않는다. 이 텍스처는 사진에 맞춘 유효 매개변수로, 실제 폼의 색상 분포를 측정한 것은 아니다. 설정을 생략하거나 1로 두면 기존 균일 재질을 재현한다.

상자 앞면은 광택 0.10→0.16, 지수 128→112로 장면 반사를 조금 더 보이게 했다. 천장은 광택 0.34→0.39, 지수 900→1500으로 반사 명암을 좁혀 강조한다. 노출 2.4·display contrast 1.0·광원은 유지한다.

최종 480×360·2048 spp 미리보기의 순수 렌더 시간은 75.148초였다. 모든 새 미리보기와 부분 렌더에는 denoising을 사용하지 않았다. 선택 영역의 수면 띠와 물 몸통의 평균 표시 휘도 차이는 17.76→33.26(사진 37.63)이었고, 민트 윗면은 거의 유지하면서 아랫부분의 표시 휘도는 약 3.5% 낮아졌다. 같은 벽·바닥 영역의 평균 밝기는 약 +0.03%~+0.16% 차이였다. 서로 다른 해상도·spp·사진 정합과 공간 평균의 영향을 받는 확인용 수치이며 화질 점수가 아니다. 원호/타원호와 양·음 높이의 메시 닫힘, 상단색을 유지하는 하부 반사율 UV, CPU/GPU 및 기존 광학 검사를 포함해 전체 테스트 45개가 통과했다.

## 기능별 비교

```powershell
python main.py compare --width 480 --height 360 --spp 144 --max-depth 20 --diffuse-bounces 5 --features indirect shadows reflections refraction textures aa dof absorption --save-linear
```

`outputs/comparison/`에 다음을 만든다.

- `full.png`와 효과별 이미지: 기준과 해당 옵션 하나만 달리해 렌더링
- `features.png`: 효과 on/off 비교 모음
- `detail_*.png`, `details.png`: 같은 좌표에서 자른 확대 비교. nearest-neighbor 확대이며 추가 밝기·노이즈 보정은 없다.
- `reference.png`: 실물 사진 / HW4 OpenGL / HW5 ray tracing
- `results.json`: 각 설정, 렌더링 시간, 광선·삼각형 검사 수, 기준과의 선형 RGB RMSE

사진과 HW4 이미지는 전체 프레임을 같은 크기로 줄이며, 구도나 밝기를 따로 보정하지 않는다. HW4 이미지의 기존 HUD도 보존한다. 특징별 비교는 동일한 해상도·spp·seed·노출을 쓴다. 효과 변경으로 경로가 달라지면 이후 난수 사용도 달라지므로 RMSE는 수렴 오차를 분리한 품질 점수가 아니다. 노이즈가 적은 비교가 필요하면 spp를 늘린다.

## BVH 성능 비교

```powershell
python main.py benchmark --repeats 3 --save-linear
```

기본 128×96, 4 spp, 깊이 12에서 동일한 광학 효과와 seed를 사용한다. BVH/전체 순회를 번갈아 실행한 뒤 중앙값과 속도 비율을 기록한다. 두 렌더의 선형 RGB가 일치하는지도 검사하고, 다르면 명령이 실패한다. `outputs/benchmark/`에 두 PNG, 16배 증폭 차이 이미지, 시간 막대 그림, `timings.json`을 저장한다.

`render_seconds`는 선택한 백엔드의 렌더링 시간이며 파일 저장·JIT·BVH 구축을 제외한다. CUDA에서는 커널 launch·동기화를 포함한 wall time이며 장면 업로드와 진행 이미지 복사는 제외한다. 전송 시간은 별도 필드로 기록한다. CPU 벤치마크 JSON에는 BVH 구축 시간과 구축+렌더 시간도 기록한다. 작은 이미지에서는 준비 비용이 전체 시간의 큰 부분일 수 있다.

## 검증

의존성이 있는 Python 환경에서:

```powershell
python -m unittest discover -s tests -v
```

광학 공식, 전반사와 매질 스택, 양면 삼각형/AABB 교차, 컵·물 메시의 닫힘과 바깥쪽 winding, BVH/전체 순회 교차 일치, 같은 거리의 교차점 처리, bilinear UV 방향, DOF 초점면, 고정 seed 재현성 및 실제 렌더 동등성을 확인한다. 독립적인 작은 장면에서는 실제 emitter까지의 반사 경로, 유전체 앞/뒤 두 경계를 통과하는 경로, umbra/penumbra/완전 조명 영역 및 경로 제한 시 직접광 에너지 일치를 추가로 검사한다. 부피 산란은 자유 비행 거리의 소광 분포, 위상함수의 정규화, 산란 없는 직결광의 감쇠, 자체 발광 없는 매질의 직접광 수신, 얇은 셸의 광학 길이와 굴절률 보정을 확인한다.

## 코드 위치

- `main.py`: Python 진입점
- `code/scene.py`, `scene.json`: 장면/재질/자산 로딩과 메시 구성
- `code/bvh.py`: SAH 구축 및 두 종류 교차 검색
- `code/tracer.py`, `sampling.py`: 카메라, 광학, BSDF, 광원, 경로 적분과 CPU 병렬화
- `code/cuda_kernels.py`: CUDA용 교차·광학·부피 산란·경로 적분과 픽셀 커널
- `code/cuda_backend.py`: GPU 선택, 배열 전송, 타일·샘플 배치, 정밀도와 실행 시간 관리
- `tools/replay_cuda_pixel.py`: 저장된 장면 설정으로 특정 GPU 픽셀만 원래 샘플 수로 재현
- `tools/render_region.py`: 원래 카메라 투영의 일부 영역만 GPU로 렌더링하는 재질·광원 미리보기
- `code/volume.py`: 균질 플라스틱의 산란 거리·등방성 위상함수 및 얇은 셸 광학 길이 근사
- `code/rough_dielectric.py`: 거친 유전체의 GGX visible normal과 correlated Smith 경로 가중치
- `code/cup_geometry.py`, `water_surface.py`: 실제 경계 메시 생성
- `code/denoise.py`: albedo로 나눈 조명을 normal/depth/material guide와 샘플 분산으로 여과하는 à trous 필터
- `code/postprocess.py`: 저장된 PNG의 색 변환 역산, Haar 잔차 기반 노이즈 추정과 세부 보존 후처리. 원본 PNG를 보존한다.
- `code/image_io.py`, `experiments.py`, `cli.py`: 출력·비교·시간 측정·CLI
- `References.md`, `assets/README.md`: 참고 자료, AI 사용, 자산 출처

## 남아 있는 근사와 제출물 범위

유전체 그림자는 광원 샘플까지 직선으로 연결한 경로에 Fresnel·흡수·산란 소광을 누적한다. 산란점에서 광원으로 직접 연결할 때는 뿌연 플라스틱 경계의 수직 입사 Fresnel, 굴절률 제곱 보정과 메시에서 얻은 셸 두께에 따른 광학 길이를 사용한다. 이는 굴절 경계를 포함하는 직접광의 근사이며 정확한 굴절 caustic 적분기나 편향 없는 완전한 부피 적분기는 아니다. 카메라에서 시작한 경로의 자유 비행과 경계 반사·굴절은 실제 부피와 삼각형 경계에서 계산한다. 파장별 분산, 이방성 위상함수, 모션 블러는 포함하지 않는다.

낮은 spp의 간접광에는 Monte Carlo 노이즈가 남는다. `--denoise`는 albedo/normal/depth/material 안내를 쓰는 편향된 후처리이며, 미세 반사나 초점 흐림을 부드럽게 할 수 있다. 원본 PNG/NPY를 항상 함께 보존하고, 성능 비교와 기본 기능별 비교에는 필터를 적용하지 않는다.

`report/HW5_Report.pdf`에 구현 설명·실행법·실물 및 렌더 이미지·추가 기능의 실험·출처를 담았다. `demo/HW5_A1_Poster.pdf`와 `demo/README.md`는 현장 시연 준비용이다. 실제 Demo Day 전시·참여와 ETL 업로드는 사용자가 수행해야 하는 별도 항목이다.

제출 ZIP은 `python tools/package_submission.py`로 만들며 `dist/HW5_Submission.zip`에 코드·자산·사진·보고서·주요 결과·검증 기록을 포함한다. 다른 HW 폴더, 캐시, 임시 파일과 대용량 선형 `.npy`는 제외한다. `python tools/verify.py`는 표준 Python 진입점·테스트·자산과 보고서 파일을 다시 검사한다.
