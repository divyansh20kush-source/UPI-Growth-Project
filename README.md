# UPI Growth Analytics Pipeline (NPCI)

An end-to-end data analytics pipeline tracking India's Unified Payments Interface (UPI) growth across **6 fiscal years (68 unique months)** using **Python (pandas)**, **MySQL**, and **Power BI**.

## Overview

This project automates the extraction, cleaning, database loading, SQL analysis, and visualization of monthly NPCI UPI transaction statistics—covering transaction volume, transaction value, average ticket size, live banks, and growth/seasonality trends.

## Tech Stack

* **Python:** `pandas`, `python-dotenv` (ETL, cleaning, data validation)
* **Database:** MySQL (`upi_analytics.upi_monthly_stats` with upsert logic)
* **BI & Visualization:** Power BI Desktop (DAX measures, KPI cards, trend charts)
* **Version Control:** Git & GitHub

## Project Structure

```text
UPI-Growth-Project/
├── data/
│   └── clean/
│       └── upi_monthly_clean.csv      # Cleaned dataset (68 months)
├── sql/                               # MySQL schema & analytical queries (YoY, MoM, seasonality, rolling avg)
├── 01_clean_upi_data.py               # Data cleaning & transformation script
├── 02_load_to_mysql.py                # MySQL upsert loader (reads credentials from .env)
├── UPI Growth Dashboard.pbix          # Power BI report & semantic model
├── .gitignore                         # Ignores .env, Data_raw/, Python cache, and Power BI lock files
└── README.md
