# RIDGE Rendering Benchmark Protocol

This document describes the benchmarking procedure used to record the Unity editor and X-Plane 12 performance measurements archived under `benchmarks/`.

## Unity benchmark

1. Copy or keep `Unity_Scripts/RIDGEBenchmarkRecorder.cs` in the Unity project's `Assets/Scripts` folder.
2. Open the generated RIDGE Unity scene in the target Unity Editor version (`Unity 2022.3.62f1` for the archived runs).
3. Load the generated terrain tiles, buildings, roads, and vegetation.
4. Add `RIDGEBenchmarkRecorder` to an always-active scene object, such as the main camera or an empty object named `RIDGE_Benchmark`.
5. In the Inspector, set `Warmup Seconds = 10` and `Sample Seconds = 60`.
6. Disable VSync, leave the target frame rate uncapped, and keep the camera/viewpoint fixed during sampling (1920 × 1080 Game view on Windows).
7. Press Play and do not interact with the scene until the benchmark completes.
8. Collect the JSON summary written by `RIDGEBenchmarkRecorder` (archived under `benchmarks/unity/`).
9. The archived study records consist of **one editor-mode run per platform configuration** (macOS and Windows). Average FPS divides frame count by accumulated frame duration; 1% low FPS is the reciprocal of the average of the slowest `ceil(0.01n)` frame times.

## What the Unity recorder outputs

The JSON summary includes:

- Unity version, platform, CPU, RAM, GPU, and operating system.
- Average FPS and 1% low FPS over the 60 s measurement window (after the 10 s warm-up).
- Terrain tile count, tile ground dimensions in meters, and heightmap resolution.
- Building object count, terrain tree instance count, road renderer count, and road mesh triangle count.
- Total MeshRenderer count and MeshFilter triangle count.
- Peak allocated, reserved, and graphics-driver memory reported in MiB ($2^{20}$ bytes).

## X-Plane benchmark

X-Plane's `Log.txt` records simulator version, hardware, loaded scenery packages, and DSF terrain triangle counts. Session frame rates are recorded via X-Plane's built-in **Data Output → Frame rate → Disk File** (`f-act,_/sec`) and summarized with `tools/parse_xplane_fps_data.py`:

- Average FPS is the mean of retained positive finite `f-act,_/sec` records.
- First-percentile logged FPS is the sorted sample at zero-based index `floor(0.01n)`.
- For the archived macOS stream (`benchmarks/xplane/mac/xplane_fps_data_mac_20260708.txt`), all 2,046 positive finite records were retained (`0` excluded).
- For the archived Windows stream (`benchmarks/xplane/windows/xplane_fps_data_windows_20260711.txt`), the initial 511 startup/warm-up records (~30.0 s) were excluded, leaving 1,440 retained records (`--skip-initial-records 511`).

Unity editor and X-Plane 12 benchmark results are reported separately because their rendering backends, loaded scene extents, and object inventories differ.
