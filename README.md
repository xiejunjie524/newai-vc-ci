# NewAI

An independent technology newsroom at https://newai.vc.ci/.
Source repository and Cloudflare Pages project: `newai-vc-ci`.

The first screen is a working news feed for cars, consumer electronics, AI,
developer tools, hardware, industry, and science. Stories retain their source
titles, short excerpts, publication dates, and original links. Saved stories
stay in the browser. No reader account or paid inference is required.

## Refresh and preview

```powershell
python -m pip install -r requirements.txt
python scripts/build.py
python -m http.server 8892 --bind 127.0.0.1 --directory public
```

`python scripts/build.py --cached` rebuilds the stored edition without fetching
feeds. A failed collection of fewer than two sources preserves the old edition.
Images are downloaded, resized to WebP, and served locally.

GitHub Actions refreshes public feeds every six hours, at 02:37, 08:37, 14:37,
and 20:37 Beijing time. GitHub may delay scheduled jobs. Successful updates are
committed to this repository, and the connected Cloudflare Pages project deploys
only `public/`. The build requires no Cloudflare or news-provider secret.

`tools/manage.mjs` is a local administration helper. It reads existing authorized
credentials only in memory and restricts writes to this exact domain and project.
Administration tools, QA reports, source data, and credentials are not deployed.
