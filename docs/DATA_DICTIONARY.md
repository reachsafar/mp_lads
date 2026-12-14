# Data Dictionary — MPLAD Insight

## Raw Source File: `data/raw/MPLADS.csv`

- **Source**: Public MPLADS works data compiled from official MoSPI / eSAKSHI reporting (`Vonter/india-mplads-works`, `csv/MPLADS.csv`)
- **Format**: Semicolon-delimited (`;`) UTF-8 CSV
- **Row count**: 60,359 rows (including 4,221 exact duplicate rows)
- **Date range (`RECOMMENDED DATE`)**: 2023-04-26 to 2024-03-04
- **Amount unit**: Indian Rupees (INR, ₹)

| Raw Column | Canonical Name | Raw Dtype | Null Count | Null % | Meaning / Notes |
|---|---|---|---:|---:|---|
| `MP NAME` | `mp_name` | str | 0 | 0.00% | Name of the Member of Parliament who recommended the work |
| `WORK` | `work_description` | str | 0 | 0.00% | Description of the recommended work (often prefixed with `NA - `) |
| `CATEGORY` | `work_category` | str | 0 | 0.00% | Category of work (`Normal/Others`, `Repair and Renovation`, `Trust and Society`, `Bar and Associations`) |
| `STATE` | `state` | str | 0 | 0.00% | State or Union Territory name |
| `CONSTITUENCY` | `constituency` | str | 5 | 0.01% | Parliamentary constituency (mostly Lok Sabha; Rajya Sabha rows may be blank or state-level) |
| `IDA` | `implementing_agency` | str | 0 | 0.00% | Implementing District Authority (District Collector / District Magistrate / Deputy Commissioner) |
| `CITY` | *(unmapped extra)* | str | 46,910 | 77.72% | Urban city/town name (applicable to urban works) |
| `WARD` | *(unmapped extra)* | str | 47,056 | 77.96% | Municipal ward (applicable to urban works) |
| `BLOCK` | *(unmapped extra)* | str | 14,169 | 23.47% | Rural development block (applicable to rural works) |
| `VILLAGE` | *(unmapped extra)* | str | 14,165 | 23.47% | Village name (applicable to rural works) |
| `RECOMMENDED DATE` | `recommendation_date` | str (YYYY-MM-DD) | 0 | 0.00% | Date the MP recommended the work |
| `ALLOCATION AMOUNT` | `recommended_amount` | int64 | 0 | 0.00% | Recommended / allocated amount in INR (₹). Range: 0 to 150,000,000; 9 rows have value 0 |
| `IDA APPROVAL` | *(unmapped extra)* | str | 0 | 0.00% | District authority approval status (`Action Pending`, `Approved by IDA`, `Rejected by IDA`) |
| `STATUS` | `status` | str | 811 | 1.34% | Work execution status (`Unsanctioned`, `Sanctioned`, `Completed`, `Ongoing`, or null) |
| `HOUSE` | `house` | str | 0 | 0.00% | House of Parliament (`Lok Sabha` or `Rajya Sabha`) |

## Canonical Fields Not Present in Raw File

| Canonical Name | Status in `MPLADS.csv` | Notes |
|---|---|---|
| `work_id` | Missing | No official work ID column in this export. A deterministic `ROW_XXXXXX` key is generated in cleaning for DB/Power BI joins, clearly not an official eSAKSHI ID. |
| `district` | Missing | Not present as a standalone column (only `CONSTITUENCY`, `IDA`, `CITY`, `BLOCK`, `VILLAGE`). |
| `financial_year` | Missing | Not present as an explicit column (`RECOMMENDED DATE` spans FY 2023–24: 2023-04-26 to 2024-03-04). |
| `sanctioned_amount` | Missing | Only `ALLOCATION AMOUNT` (recommended amount) is present. |
| `expenditure` | Missing | Actual expenditure is not included in this export. |
| `sanction_date` | Missing | Sanction date is not included in this export. |
| `completion_date` | Missing | Completion date is not included in this export. |
