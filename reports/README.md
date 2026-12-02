# Analysis outputs

Run the analysis pipeline after placing the required Olist CSV files in `data/`:

```bash
python src/analyze.py
```

The script generates:
- Monthly and category performance tables.
- Customer-level RFM scores and segment summaries.
- Cohort retention table.
- Summary metrics in JSON.
- RFM and cohort-retention charts in `reports/figures/`.

Generated outputs are written locally. They can be committed to Git when they are useful for documenting a reproducible project run. Raw source CSVs remain excluded from version control.
