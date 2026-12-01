# Grain Storage Rotation Check

Reconcile synthetic bulk lots against dated usage and report inventory and unfilled requests by grade.

![Excerpt from the synthetic sample run](docs/demo.webp)

## Run the sample

Use Python 3.11 or newer. Run these commands from the project directory.

```sh
python app.py sample.json
python check.py
```

The report balances whole kilograms by grade and by lot. All dates use YYYY-MM-DD. Requests without a lot draw from the oldest available receipts of the same grade. A recorded lot is checked as entered and flagged when older stock is available. Stock received on a later date never fills an earlier movement. Same-day movements run in input order. The sample includes a rotation exception and two partial fills.

The project uses the Python standard library. The sample data is synthetic. Replace `sample.json` with another file that follows the same format.
