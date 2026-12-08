# Voltage monitoring charts

Small pandas + matplotlib tool that turns a CSV of patient voltage readings into one chart per patient, with the normal range shaded and out-of-range readings marked, plus a summary table.

![example](charts/patient_P01.png)

```
pip install pandas matplotlib
python voltage_viz.py data.csv --low 0.5 --high 1.5 --out charts/
python voltage_viz.py --demo     # runs on synthetic data
```

- Cleans the data: parses timestamps, drops rows with missing or non-numeric values and duplicate readings, sorts per patient.
- Exports PNG (150 dpi) and SVG per patient, and `summary.csv` (readings, mean/min/max, count and % out of range).
- Column names configurable with `--cols patient,time,value`.

The demo data is synthetic. No real patient data is included.
