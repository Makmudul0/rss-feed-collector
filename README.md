# rss-feed-collector

Collect items from RSS and Atom feeds into one clean csv.

I use this when I want to watch a few blogs/news sites in one place
instead of opening each one. Put feed urls in a text file, run it,
get a csv sorted by date with duplicates removed.

## Usage

```bash
python3 collect.py feeds.txt -o out.csv
```

Only keep items matching some keywords:

```bash
python3 collect.py feeds.txt --keyword python --keyword scraping -o out.csv
```

`feeds.txt` is one feed url per line, lines starting with `#` are ignored.

Output columns: `source, title, link, published, summary`

## Notes

- No dependencies, only python3 standard library.
- Works with RSS 2.0 and Atom feeds.
- A feed that fails to load is retried a few times, then skipped
  (the rest still get collected).
- HTML tags inside summaries are stripped so the csv stays readable.
- See `sample-output.csv` for what the output looks like.
