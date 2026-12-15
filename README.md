# Volley 2026 — Season Wrap-Up site

A static, beach-volleyball-themed site for the 2026 season wrap-up. Plain HTML, CSS and JavaScript — no build step needed to host it, and no server-side code.

## Preview locally

```bash
cd volley-2026-site
python3 -m http.server 8000
```

Then open <http://localhost:8000>.

## Publish with GitHub Pages

The site is already static, so GitHub Pages can serve it as-is.

> **Upload the whole folder, not just `index.html`.** The page needs
> `assets/style.css` and `assets/app.js` to look and behave correctly. If they
> are missing, GitHub Pages will show plain, unstyled HTML. When using GitHub's
> web uploader, drag in `index.html`, the entire `assets/` folder and
> `.nojekyll` together.

1. Put the contents of this folder in a repository (the folder itself can be the repo root).
2. Commit and push to GitHub.
3. In the repository, open **Settings → Pages**.
4. Under **Build and deployment**, choose **Deploy from a branch**.
5. Pick your branch (usually `main`) and the folder that contains `index.html` (usually `/ (root)`), then save.
6. GitHub will publish the site at `https://<username>.github.io/<repository>/`.

The included `.nojekyll` file tells GitHub Pages to serve every asset as-is, including files and folders that start with an underscore.

If the site lives in a subfolder of a larger repository, choose that subfolder as the Pages folder, or add a small GitHub Actions workflow that uploads the folder as a Pages artifact.

## Project layout

```
volley-2026-site/
├── index.html                     # generated page
├── build.py                       # regenerates index.html from the wrap-up + CSV
├── .nojekyll
└── assets/
    ├── style.css                  # the beach
    ├── app.js                     # filters, navigation, reveals, counters
    ├── favicon.svg
    └── volley-2026-wrap-up.md     # downloadable source wrap-up
```

## Regenerating the page

`build.py` reads the wrap-up markdown and the fee-sharing CSV from the parent folder and rewrites `index.html`. It only uses the Python standard library.

```bash
cd volley-2026-site
python3 build.py
```

The downloadable copy in `assets/volley-2026-wrap-up.md` is a snapshot; update it if the source markdown changes:

```bash
cp "../Volley 2026 Season Wrap-up.md" assets/volley-2026-wrap-up.md
```
