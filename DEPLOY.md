# Deploy

This site is plain static HTML, CSS, JS, and images. Three pieces of polish
make it GitHub Pages-friendly:

- `.nojekyll` (empty file) — tells GH Pages to skip Jekyll processing so
  underscore-prefixed files and odd folder names pass through untouched.
- `404.html` at the root — GH Pages serves this for any unknown path.
- All internal links use **relative paths** (no leading `/`) so the site
  works whether it's deployed at `https://<user>.github.io/` (user page)
  or `https://<user>.github.io/<repo>/` (project page) or under a custom
  domain.

## Two ways to deploy

### A) Commit the rendered output to a branch (simplest)

1. Run `python3 build.py` from this folder. This regenerates the dynamic
   regions inside `index.html`, `your-soul/index.html`, `your-soul/result.html`,
   `holidays/index.html`, `articles/index.html`, `articles/*.html`,
   `introduction/index.html`, `faqs/index.html`, `horoscopes/index.html`.
2. Commit the contents of this folder to a branch (`main`, or a dedicated
   `gh-pages` branch).
3. In the repo's Settings → Pages, set the source to that branch and the
   folder to `/` (or `/static-site` if you keep this directory inside a
   larger repo).

### B) Build via GitHub Actions

If you'd rather not commit generated files, drop this workflow at
`.github/workflows/pages.yml`:

```yaml
name: Pages
on:
  push:
    branches: [main]
permissions:
  contents: read
  pages: write
  id-token: write
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.x' }
      - run: cd static-site && python3 build.py
      - uses: actions/upload-pages-artifact@v3
        with: { path: static-site }
  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment: github-pages
    steps:
      - uses: actions/deploy-pages@v4
```

Then point Settings → Pages → Source at "GitHub Actions."

## Custom domain

If you want `bigrussiansoul.com` (or similar), add a single-line `CNAME`
file at the static-site root containing the bare domain (`bigrussiansoul.com`)
and configure DNS as the GH Pages docs describe.

## Local preview

`python3 -m http.server 8000` from this folder, then visit
`http://localhost:8000`. Don't open `index.html` directly via `file://` —
browsers won't auto-serve nested `index.html` files that way and you'll see
directory listings instead of pages.

## Rebuild after data edits

The `build.py` script is idempotent. Run it any time you change the JSON in
`assets/data/`, swap any of the images, or just want a fresh randomly-picked
horoscope set on the landing tile.
