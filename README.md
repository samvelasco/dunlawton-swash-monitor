# Dunlawton South Swash-Zone Monitor

[![Open the dashboard: live camera, tide gauge, and swash-zone status](https://img.shields.io/badge/Open_the_dashboard-samvelasco.github.io-0b5cad?style=for-the-badge)](https://samvelasco.github.io/dunlawton-swash-monitor/)

Dashboard link: <https://samvelasco.github.io/dunlawton-swash-monitor/>

## Abstract

The swash zone is the part of the beach that is alternately covered and uncovered by the uprush and backwash of waves. Its landward reach marks how far the sea is actually reaching onto the beach, so inundation occurs when the swash zone reaches or crosses a management boundary, such as the edge of a driving lane or other area in use. Inundation matters because it puts people and vehicles at risk, damages infrastructure, limits beach access, and affects the coastal habitat that managers aim to protect, yet it is rarely measured where and when it happens. This work converts an existing public beach-camera stream at Dunlawton South Beach, Volusia County, Florida, into an inundation detection tool that measures the distance from the swash zone to a management boundary, the edge of the driving lane. Each camera frame is aligned to a fixed view, labeled pixel by pixel as sea, wet sand, dry sand, sky, or object, and converted to a bird's-eye-view map in meters. The swash zone is traced in each frame, and its distance to the edge of the driving lane is measured along three cross-shore transects spaced along the beach. The closest distance is assigned to one of four categories: Distant, Approaching, Near, or Inundated. The workflow processes about 11 images per minute (5.3 seconds per image) and was compared with NOAA tide predictions for 22 and 24 June 2025. A dashboard places the live camera, the NOAA tide gauge (station 8721138), and the current category on one page, giving managers a clear status without specialized training or software.

## How the system works

![Animated walkthrough of the workflow for one camera frame from 22 June 2025 at 16:09 EDT. A top-down view shows the sea in blue, three transects labeled T1, T2 and T3, the swash line in magenta, and colored bands for each management status. A list on the right steps through: 1 camera image, 2 class map, 3 swash line and limit, 4 rectified view in meters, 5 management status.](docs/workflow.gif)

One camera frame from 22 June 2025, 16:09 EDT, followed from image to status.

| Step | What happens | Original script |
|---|---|---|
| 1. Camera image | A frame is taken from the stream and aligned to a fixed reference view. | `code/python/Resize_Crop_Iamges.py` |
| 2. Class map | Every pixel is labeled as sea, wet sand, dry sand, sky, or object. | `code/python/Segmentation_Prediction_Beach_5_categories.py` |
| 3. Swash line and limit | The water edge (swash line) and the upper wet-sand edge (swash limit) are traced. | `code/python/extract_lines_make_excel_overlay_V3.py` |
| 4. Rectified view in meters | The image is converted to a top-down map, so pixels become meters. | `code/python/Beach_Perspective_Correction.py` |
| 5. Management status | The distance from the driving-lane edge is read at three transects (T1 to T3) and converted to a status. | `tools/publish_status.py` |

## Management statuses

The status is based on the closest distance between the swash zone and the driving-lane edge, measured seaward.

| Status | Distance from the lane edge | Meaning |
|---|---|---|
| Distant | More than 14 m | The swash zone is far from the driving lane. |
| Approaching | 7 to 14 m | The swash zone is getting closer. |
| Near | 0 to 7 m | The swash zone is close to the driving lane. |
| Inundated | 0 m or less | The swash line and swash limit have reached or passed the lane edge. |

## What the dashboard shows

| Tab | Contents |
|---|---|
| Live | The YouTube camera stream, the current management status, and the NOAA tide gauge. |
| Camera and class map | 29 camera frames from 22 June 2025 beside the matching class maps. |
| Camera vs tide gauge | The swash line at transects T1 to T3 plotted against the tide curve for 22 and 24 June 2025. |
| How it works | The five workflow steps, shown one at a time. |

## Viewing the dashboard

- Online: open the link at the top of this page.
- On a Windows computer: double-click `start_dashboard.bat`. It starts a small local web server and opens <http://localhost:8000>.
- On any computer: run `python -m http.server 8000` in this folder, then open <http://localhost:8000>.

Opening `index.html` directly from the folder does not work, because the page loads its data from JSON files.

## Live updates

The camera workflow ends by writing one small file, `data/latest_status.json`. The Live tab reads it every minute and shows the status, the distance, and the time. Results older than 30 minutes are marked as older.

```json
{"updated": "2026-11-20T18:30:00Z", "swash_line_m": 12.4, "swash_limit_m": 9.8, "status": "Approaching"}
```

Until a new result is published, the Live tab shows the last analysed observation from the study record, labeled with its date and marked as not live.

Two helper scripts connect the workflow to the dashboard:

`tools/publish_status.py` reads the table written by the boundary-extraction script (`water_wet_distance_meters.xlsx`) and writes `data/latest_status.json`.

```
python tools/publish_status.py --input "C:/path/to/water_wet_distance_meters.xlsx"
python tools/publish_status.py --input table.xlsx --image-time "2026-11-23 11:10"
python tools/publish_status.py --input table.xlsx --push
```

- `--image-time` sets the time of the camera image (Eastern time).
- `--push` commits and pushes the file so the website updates.
- `--flip` reverses the sign if the table measures positive toward land.

`tools/watch_pipeline.py` watches a folder of saved camera frames and runs steps 1 to 5 on the newest frame automatically.

```
pip install tensorflow opencv-python numpy pandas openpyxl matplotlib
python tools/watch_pipeline.py --frames-dir C:/frames --model C:/models/beach_segmentation_model.h5 ^
    --v3-script code/python/extract_lines_make_excel_overlay_V3.py --reference C:/path/to/Imagen_1.png --debug-dir C:/debug
```

- `--file <frame>` processes a single frame and exits.
- `--debug-dir` saves the class map and rectified image for each frame, for visual checks.
- `--push` publishes the result after each frame.

Before results are used in publications, compare the output with known frames, such as the readings in `code/R_figures/data/swash_readings.csv`.

## Data sources

- Camera: Dunlawton South Beach Cam, YouTube live stream (video ID `3hwTkO_5KXo`).
- Tides: [NOAA Tides & Currents station 8721138](https://tidesandcurrents.noaa.gov/stationhome.html?id=8721138), read by the browser from the NOAA CO-OPS API. This station provides high and low tide predictions, and the page interpolates between them.

If the stream owner turns off embedding, the page shows a link to the stream instead.

## Repository contents

| Path | Contents |
|---|---|
| `index.html`, `style.css`, `app.js` | The dashboard. It is a static site with no build step. |
| `assets/`, `data/` | Images, class-map frames, and the JSON files that feed the dashboard. |
| `tools/` | Helper scripts that write the live status file. |
| `code/python/` | Original workflow scripts: training, segmentation, alignment, perspective correction, boundary extraction. |
| `code/R_figures/` | Original R scripts and data for the manuscript figures. |
| `docs/workflow.gif` | The animated workflow shown above. |
| `start_dashboard.bat` | Windows shortcut for viewing the dashboard locally. |

## Publishing with GitHub Pages

1. Open the repository Settings, then Pages.
2. Under Build and deployment, choose Deploy from a branch.
3. Select the `main` branch and the `/ (root)` folder, then save.
4. After a minute or two the site is available at `https://<username>.github.io/<repository>/`.
