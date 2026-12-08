# Live Price Dashboard

Tracks the Bitcoin price in INR and shows it on a live chart.

## Features
- Fetches the price every minute from the CoinGecko API
- Validates and stores prices in MySQL
- Chart that refreshes automatically
- Price alerts (above or below a target)

## Tech Stack
Python, Flask, MySQL, Chart.js

## How to Run
1. Install Python and start MySQL.
2. Run `pip install -r requirements.txt`
3. Set your MySQL password:
   - PowerShell: `$env:DB_PASSWORD="yourpassword"`
   - Mac/Linux: `export DB_PASSWORD="yourpassword"`
4. Run `python market_app.py`
5. Open http://localhost:5000

## Status
Built with AI assistance. Local testing in progress.
