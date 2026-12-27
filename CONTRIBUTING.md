# Building the research site

Run the following from the repository root with Python 3.9 or newer.

```sh
python3 -B tools/build.py
python3 -B tools/check.py
python3 -B -m unittest discover -s tests -v
```

Open `_site/index.html`. The site uses relative paths and works as local
files or under a Pages project path. On the home chart, select a square
to open that starting state in the report. Each case has its own link.

## Evidence and presentation

- [Study files](studies/libero-object-v1/) and the
  [downloadable ZIP](studies/faultline-libero-object-v1-results.zip)
  describe the same edition. The build checks the ZIP digest, member
  list, file contents and SHA256SUMS before running the recount.
- [Templates](web/) supply site navigation, a chart computed from the
  paired starts and instructions for browsing the report online.
  The downloadable report stays identical to the offline original.
- Edit the [Study tab](web/text/article.html) independently of the archived
  write-up. The builder fills in the headline and the two linked ketchup
  examples, using the placement outcomes and times in `starts.csv`.
- The [methods fragment](web/text/methods.html) renders the archived methods
  Markdown. `python3 tools/render.py` refreshes only that fragment with
  Pandoc. Use `python3 tools/render.py --check` to compare it with a fresh
  render. This edition used Pandoc 3.8.3. Normal builds run offline with
  the standard library.
- Review any revised study, archive and digests together. Preserve the
  original design, distinguish follow-ups from planned measures and
  check the intended use of any new material.
- The [share metadata](web/metadata.html) uses absolute URLs for link
  previews. The article shows the 50 ketchup layouts. The other pages
  show the 33 differences across all 500 layouts. Keep both 1200 × 630
  PNG charts consistent with the paired starts and [reuse terms](LICENSE.md).
- The site checker validates local links, share metadata, chart dimensions,
  case IDs, evidence downloads and the output file list. It runs offline.

## Pages

[Research site](.github/workflows/pages.yml) runs the checks on pull requests
and pushes to main. A manual run with a blank input also checks only.

For an approved publication, set the research repository’s Pages source
to **GitHub Actions**. Run the workflow on `main` with the full reviewed
commit SHA. Only that path packages `_site/`. The separate deployment job
rechecks the tip of `main` before deploying to the `github-pages` environment.
It has no package, release or tag steps.

GitHub Pages exposes the site publicly. A push to a public repository
also exposes its source, even with deployment disabled. Review the repository
contents before the first public push.
