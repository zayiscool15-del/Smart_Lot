# SmartLotSU | Campus parking directory
A Flask and SQLite course version of Isaiah Anderson’s SmartLotSU prototype. Browse selected Winston-Salem State University lots, search by lot code, filter by published designation, and open the university map from a lot’s detail page. The catalog does not track available spaces or current eligibility.

## Run locally
Requires Python 3.12 or later. In PowerShell, run:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest -v
.venv\Scripts\python.exe -m flask --app app run
```

On macOS/Linux replace the first command with `python3 -m venv .venv` and the interpreter on the remaining lines with `.venv/bin/python`. Open http://127.0.0.1:5000. Try `LSW` and the Commuter filter. Open the result, then try an unknown code and use Clear filters.

## Docker and Render
```sh
docker build -t smartlotsu .
docker run --rm -p 8000:8000 smartlotsu
```

Open http://localhost:8000 and http://localhost:8000/health. Push the committed project to a dedicated GitHub repository and connect it in Render as a Blueprint using `render.yaml`. Render builds the Dockerfile, injects `PORT`, and uses `/health` for checks. Free instance storage can reset. SQLite is recreated from tracked `data.json` at startup, so a persistent disk is unnecessary for this read-only directory. Use the new Render service URL in the final report and verify search, the detail page, and `/health` on that URL. The previous Netlify prototype is separate.


## API and data
- `GET /api/lots?q=LSW&category=commuter` returns matching lot IDs, designations, and the campus map URL.
- `GET /health` reads the catalog and reports status and lot count.
- `lot(code)` and `designation(code,category)` model shared designations. Modify `data.json` and redeploy to refresh the directory.
- Sources: [WSSU parking guidance](https://www.wssu.edu/about/offices-and-departments/business-and-auxiliary-services/parking-transportation/helpful-hints.html), [WSSU parking map legend](https://wssu.edu/about/offices-and-departments/business-and-auxiliary-services/parking-transportation/_Files/documents/campus-map.pdf), and [WSSU campus map](https://map.wssu.edu/). The guidance page supplies the commuter list. Shared and historical map designations are reference information. Follow posted signs and current university guidance.
