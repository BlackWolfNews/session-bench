# Example: @BlackWolfNews first public run

Stripped `submit.json` from a real run (1,226 scored episodes). No transcripts, no complaint quotes.

`sheets.html` is the shareable HTML (blog / GitHub Pages). PNG cards are generated locally with Chrome; not committed (they include the same numbers).

Compare locally:

```bash
python3 -m session_bench finish -o ./run
# then diff run/submit.json against this file
```
