# Ball Pen MES

The project HMI is `mes_hmi.py`. Start it with:

```powershell
python mes_hmi.py
```

Use **Export PDF Report** in the top toolbar to save a timestamped production report in the current Windows user's `Downloads` folder. The report includes HMI status, configured and pending work orders, production totals and yield, the rejection log, and pen/component genealogy and traceability.

PDF creation uses the Python standard library; no PDF package is required.
