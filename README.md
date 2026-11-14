# Ball Pen MES

The project HMI is `mes_hmi.py`. Start it with:

```powershell
python mes_hmi.py
```

The PDF report button stays locked until every configured work order has reached its target. Once enabled, it saves a timestamped report in the current Windows user's `Downloads` folder. The report includes KPI cards, quantity progress and yield indicators, configured work orders, the rejection log, and pen/component genealogy and traceability. Long tables continue across pages with repeated column headings.

PDF creation uses the Python standard library; no PDF package is required.
