# Profile maintenance

Edit README.md outside the OPEN_SOURCE markers. The header and animated calendar have light and dark versions. The calendar uses the dates and activity levels from the public GitHub contributions page. Each column begins on Sunday. A brief amber trail follows the bee. Install Pillow with `python -m pip install "Pillow>=10.1"` before running tests or refreshing the animated GIF with `python scripts/pollinator.py`. Keep preview.html beside the assets directory.

The daily workflow runs at 02:17 UTC and also supports manual dispatch. It uses the built-in GitHub token to count public pull requests and issues outside the profile owner's account. Merged pull requests are a subset of submitted pull requests. The repository count covers both issues and pull requests.

To rebuild from the saved snapshot and preview locally, run these commands from the repository root.

```sh
python scripts/gen_open_source.py --update-readme
python -m unittest discover -s tests
python scripts/gen_preview.py --offline
```

Open preview.html in a browser. GitHub controls the final table and typography. To change the counter layout, edit readme_block in scripts/gen_open_source.py.
