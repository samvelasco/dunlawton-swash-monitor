# Dunlawton South swash-zone monitoring

Dashboard and code for swash-zone monitoring at Dunlawton South Beach (Volusia County, Florida): a live beach camera, the NOAA tide gauge (station 8721138), and the four management statuses (Distant, Approaching, Near, Inundated).

**Interface:** https://samvelasco.github.io/dunlawton-swash-monitor/ (GitHub Pages; Settings > Pages > Deploy from branch > `main` / root)

## Repository layout
| Path | Contents |
|---|---|
| `index.html`, `style.css`, `app.js`, `assets/`, `data/` | The dashboard (static site, no build step) |
| `tools/` | Helpers that write `data/latest_status.json` for the Live tab |
| `code/python/` | Original workflow scripts: training, segmentation, alignment, perspective correction, boundary extraction |
| `code/R_figures/` | Original R scripts and data for the manuscript figures |
| `start_dashboard.bat` | Windows helper that serves the dashboard locally at http://localhost:8000 |

## Status of the live pipeline (please read)
- The dashboard itself, the replay of 22 and 24 June 2025, the camera/class-map frames and the NOAA tide gauge are complete.
- The **Live status** tab shows "No result yet" until `data/latest_status.json` is written. Writing it requires the trained segmentation model from the manuscript workflow (`beach_segmentation_model_...`), which is not in this repository.
- `tools/watch_pipeline.py` chains your original scripts (alignment, classification, rectification, V3 boundary tracing) to produce that file automatically. It has **not** been validated end to end against the manuscript readings (`code/R_figures/data/swash_readings.csv`), and its image-to-world calibration (the 12 GCP pixel positions) assumes the aligned 1152 x 720 frame. Check it against known frames before relying on its output.
- Local view: run `start_dashboard.bat` (or `python -m http.server 8000` in this folder). Opening `index.html` directly will not work, because the page fetches JSON files.

---

## Dashboard details

Static site (HTML, CSS, JavaScript; no build step) for GitHub Pages.

- **Beach camera:** YouTube live embed (video ID `3hwTkO_5KXo`, set in `index.html`).
- **Tide gauge:** NOAA CO-OPS station 8721138, fetched in the visitor's browser (predictions; observed water level when the station provides it).
- **Management status:** Distant (> 14 m), Approaching (7 to 14 m), Near (0 to 7 m), Inundated (at or past the lane edge).

## Tabs
1. **Live:** YouTube stream, the latest status from `data/latest_status.json`, and the NOAA tide gauge.
2. **Camera and class map:** 29 camera and class map frames from 22 June 2025 (`assets/frames/`, listed in `data/frames.json`).
3. **Camera vs tide gauge:** top-down swash line at transects T1 to T3 against the tide curve, for 22 and 24 June 2025 (`data/replay.json`).
4. **How it works:** the five workflow steps for the 16:09 frame (`assets/step*.jpg`).

The page does not run the segmentation model; your Python workflow must write `data/latest_status.json` (format below).

## Publish on GitHub Pages
1. Create a repository and upload the contents of this folder (keep `index.html` at the top level).
2. Settings > Pages > Build and deployment > Deploy from a branch > `main` / `(root)`.
3. The site appears at `https://<user>.github.io/<repo>/`.

## Feeding live status
Write this file at the end of each workflow run and push it (or publish it with a scheduled GitHub Action):
```json
{"updated": "2026-11-20T18:30:00Z", "swash_line_m": 12.4, "swash_limit_m": 9.8, "status": "Approaching"}
```
`status` is computed from the closest of the two distances: > 14 Distant, > 7 Approaching, > 0 Near, otherwise Inundated. Results older than 30 minutes are shown as stale.

## Notes
- If the YouTube owner disables embedding, the page shows a link to the stream instead.
- Replay tide curves are interpolated from the high/low predictions in `data/replay.json`.

## Updating the Live status from the camera workflow
`tools/publish_status.py` reads the table written by `extract_lines_make_excel_overlay_V3.py` (`water_wet_distance_meters.xlsx`), takes the closest point of the swash line and swash limit to the lane edge, and writes `data/latest_status.json`.

```
python tools/publish_status.py --input "C:/path/to/water_wet_distance_meters.xlsx"
python tools/publish_status.py --input table.xlsx --image-time "2026-11-23 11:10"   # time of the camera image (EDT/EST)
python tools/publish_status.py --input table.xlsx --push                            # also commit and push for GitHub Pages
```
Distances must be metres seaward of the lane edge. If your table is positive landward, add `--flip`. The Live tab marks results older than 30 minutes.

## Automatic updates from a folder of frames
`tools/watch_pipeline.py` watches a folder of camera frames. For the newest frame it aligns it to the reference view, classifies every pixel with your model, rectifies the class map to metres, traces the swash line and swash limit with the functions from your `extract_lines_make_excel_overlay_V3.py`, and writes `data/latest_status.json`.

```
pip install tensorflow opencv-python numpy pandas openpyxl matplotlib
python tools/watch_pipeline.py --frames-dir C:/frames --model C:/models/beach_segmentation_model.h5 ^
    --v3-script C:/.../python/extract_lines_make_excel_overlay_V3.py --reference C:/.../Imagen_1.png --debug-dir C:/debug
```
- `--file <frame>` processes one frame and exits (use this first to check the result).
- `--debug-dir` saves the class map and rectified image for each frame so you can look at them.
- `--push` commits and pushes the status file after each frame (GitHub Pages).
- `--input-scale` is the number the pixel values are divided by before the model (255, as in your scripts).
- `--flip` reverses the sign if your V3 distances are positive toward land.
- The patch size K is read from the model, so it does not have to match the script's `KERNEL_SIZE`.

Status uses the closest point of the swash line and swash limit anywhere along the traced profile (up to 1200 points), not only at transects T1 to T3.
Getting frames: this script does not download from YouTube. Save frames into the folder with your usual capture method.
