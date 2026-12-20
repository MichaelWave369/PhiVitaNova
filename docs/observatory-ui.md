# Living Research Observatory client

The observatory source is under `studio/`. Use Node.js 22.12+ and the committed
lockfile:

    cd studio
    npm ci --ignore-scripts --no-audit --no-fund
    npm test
    npm run build

The resulting `studio/dist` is static output for the Python loopback application
server. No dev server, external API, account or runtime CDN is required. The
browser client deliberately fetches only fixed, relative same-origin API
endpoints, sends no credentials, follows no redirects, and does not interpolate
markup or use imported user data. A result may be exported only via the local
browser download after a user click. The client does not send exports anywhere.

| Endpoint | Contract |
|---|---|
| POST /api/run | JSON object with `station`, uint32 integer `seed`, integer `steps` from 8 to 256, finite `scale` from 0.25 to 2. Station IDs are `r01`–`r08` or `integrity`. |
| Successful run result | JSON object containing matching `station`, nonempty `classification`, `series` (equal-length finite numeric lists, up to 257 values), `metrics` object, `limitations` string or string array, `receipt` and `guardian`. The client preserves and exports the complete successful result. |
| GET /api/{models,evidence,history} | JSON record array or the array wrapped in an object at the matching key. Display capped to 100 records; loopback server is authoritative for persisted history. |

Charts show traces and their min/max; a run can be pinned and compared on the
same scale only to the same station with matching channels and tick counts.
Displayed data are simulations, not measurements, diagnoses or treatment
predictions. Uncertainty is displayed as supplied by the model, not estimated
from the plotted series. Client-side validation is usability defense; the
backend is responsible for admission, limits and persistence.

The pure tests cover request bounds, malformed result rejection, stable chart
coordinates and safe metadata handling. Optional browser fixture (not an
engine or full-system test): after building, run
`python tests/browser_fixture.py /path/to/trusted/chromium` from `studio/` with
Python Playwright installed. The fixture server binds only to loopback on a
temporary ephemeral port and stops on completion.
