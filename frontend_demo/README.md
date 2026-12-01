# Frontend demo data (not published)

**DEMO ONLY — every headline, score and reading in this folder is invented.** These files were moved out of `docs/`, because everything under `docs/` is published on GitHub Pages.

- `sample_risk_output.json`: Jay's original layout sample.
- `make_demo_data.py`: generator for a larger simulated demo file. It writes `frontend_demo/demo_risk_output.json`, which is git-ignored.

To view a demo file locally, serve the repository root and point the page at it:

```
python3 -m http.server 8000
# open http://localhost:8000/docs/index.html?data=../frontend_demo/sample_risk_output.json
```

The published page reads only `docs/data/risk_output.json`. That file is built by `docs/data/export_risk_output.py` from the scoring v1.3-indicator outputs.

## Enterprise-wide mock-up (illustrative)

`make_mock_enterprise.py` writes `docs/data/mock_enterprise_output.json`: the real Nov 2 export plus three invented Enterprise-wide cards (EW-TP-01, EW-STR-01, EW-IT-01, from `Capstone_Project/reports/enterprise_chain_hypotheses_v1.csv`). It only reads `docs/data/risk_output.json`. Coverage for the mock families is changed inside the mock file only.

```
python3 frontend_demo/make_mock_enterprise.py
cd docs && python3 -m http.server 8000
# open http://localhost:8000/index.html?data=mock_enterprise
```

With `?data=mock_enterprise` the page adds an "Enterprise-wide" tab, an "Illustrative mock-up" banner and an "Illustrative" tag on the mock cards. Without the parameter the page is unchanged. The mock file is git-ignored, so it is never published on GitHub Pages; build it locally before the discussion. If the file is missing, `?data=mock_enterprise` shows a message saying how to build it.
