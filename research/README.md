# Research mode

The reading app is one use of the pipeline. The same code can turn a folder of
PDFs into a **section-level dataset of discourse features**, for work in
computational social science, science of science, or applied linguistics.

## Quick start

```bash
python research/batch.py papers/ --out research/out/corpus.csv
python research/batch.py papers/ --sections --out research/out/corpus.csv
```

The first command writes one row per paper. The second also writes
`corpus_sections.csv`, one row per section.

## Paper-level columns

| Column | Meaning |
| --- | --- |
| `pages`, `words`, `sentences` | size |
| `avg_sent_len`, `median_sent_len`, `long_sent_ratio` | sentence rhythm |
| `lexical_density` | content words / all words |
| `nominalization_per_100w` | -tion / -ment / -ity density |
| `passive_per_100w` | passive constructions per 100 words |
| `hedges_per_100w`, `boosters_per_100w` | epistemic stance |
| `citations`, `citations_per_1000w` | citation density |
| `background_share` … `conclusion_share` | share of paragraphs per rhetorical move |
| `top_terms` | 12 highest-value terms (semicolon separated) |

## Section-level columns

`file, title, section_index, depth, heading, type, words, sentences, claim,
dominant_point_kind, n_points, terms`

`claim` is the section's topic sentence; `dominant_point_kind` is one of
`counter / evidence / claim`.

## Notes

- Scanned PDFs are skipped and listed at the end.
- No network, no API keys. Everything runs locally.
- The rhetorical move shares are heuristic (cue phrases + section prior), not a
  trained classifier. They are meant for **descriptive** corpus work, and should
  be validated against a hand-coded sample before being used as a measurement.
- If you build on this, please cite the software (see `CITATION.cff`).
