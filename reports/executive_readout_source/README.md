# Rebuild the leadership brief

Run from the project root in the Python 3.11 development environment. The [generator](build.py) loads the validated incremental estimates, city change breakdown, payment cohorts and weekly recovery from [analytical outputs](../../analysis/results/). It draws text and vector charts directly. The narrative describes this fixed export. Recheck its rounded statements before using a different dataset.

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_readout
.\.venv\Scripts\python.exe -X utf8 reports/executive_readout_source/build.py
pdfinfo reports/executive_readout.pdf
pdftoppm -scale-to 1130 -png reports/executive_readout.pdf reports/executive_readout_preview/page
```

The same command builds [the submission report](../submission_report.pdf) from the two-page brief, datasets/questions.md and analysis/business_questions_results.csv. Run database/tests/business.py first to verify the SQL. The landing page shows the matched four-city estimates for this fixed study.

The script uses Segoe UI regular and bold from Windows by default. On another system, set `READOUT_FONT_R` and `READOUT_FONT_B` to available regular and bold TrueType files supporting ₹. The script checks the page count, A4 dimensions and INR extraction. Review [page one](../executive_readout_preview/page-1.png) and [page two](../executive_readout_preview/page-2.png) after any change. Poppler supplies pdfinfo and pdftoppm.
