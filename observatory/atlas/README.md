# World map, source registry and page list

`build.py` counts the journal notices in `docs/network.gz` by place, day and type, and writes `docs/atlas.json`. It also writes `docs/sources.html` from the source audit in `observatory/source-coverage.json`, and `docs/pages.html` from `pages.json`. The site build runs it after the daily refresh, so each map names the exact release it counted. The three files are not kept in Git.

```bash
python3 observatory/atlas/build.py              # write them, then serve docs/
python3 observatory/atlas/build.py --check      # recount every place, day and type a second way
python3 observatory/atlas/build.py --raw FILE   # recount from the original CSV, after checking its SHA-256
node --test scripts/atlas.test.cjs
```

| File | What it holds |
| --- | --- |
| `pages.json` | Every page once, in groups. A new page that is not listed appears under New pages |
| `sources.json` | A plain name, one sentence and the pages that use each source. Later checks carry their date |
| `shapes.py` | Turns Natural Earth outlines into `docs/atlas-shapes.json` with the Equal Earth projection |

## Counting rules

1. A record that names several countries counts once in each and once in the world total, so country counts add up to more than the world.
2. Country is where the authors worked. It is not nationality.
3. A count grows with how much a country publishes and how carefully its record is corrected. The rate view divides by articles, shows a 95% interval and leaves a place unshaded when its interval is wide.
4. No country is ranked, and no place is described as clean.

Outlines are from [Natural Earth](https://www.naturalearthdata.com/), public domain. The projection is Equal Earth, by Šavrič, Patterson and Jenny (2018), so areas compare fairly.
