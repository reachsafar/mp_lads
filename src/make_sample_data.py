"""Generate synthetic SAMPLE MPLADS data with documented planted anomalies.

Used ONLY for pipeline testing and demonstrating rules (R1-R6) when real data
lacks fields like expenditure or sanction_date. Every file generated here is
labelled SAMPLE in both its filename and its `data_source` column.
"""

import pandas as pd
from src.config import resolve_path


def build_sample_dataframe() -> pd.DataFrame:
    """Create a small, deterministic synthetic DataFrame with clean + planted anomaly rows."""
    rows = [
        # --- Clean baseline rows (enough per category for IQR >= 8) ---
        {
            "work_id": "SAMPLE_W001", "state": "Maharashtra", "district": "Pune",
            "constituency": "Pune", "mp_name": "Sample MP A", "house": "Lok Sabha",
            "financial_year": "2022-23", "work_category": "Roads",
            "work_description": "Construction of CC road at Village A",
            "implementing_agency": "PWD Pune",
            "recommended_amount": "500000", "sanctioned_amount": "5,00,000",
            "expenditure": "450000", "recommendation_date": "2022-05-10",
            "sanction_date": "2022-06-15", "completion_date": "2023-01-20",
            "status": "Completed",
        },
        {
            "work_id": "SAMPLE_W002", "state": "maharashtra", "district": "pune ",
            "constituency": "Pune", "mp_name": "Sample MP A", "house": "Lok Sabha",
            "financial_year": "2022-23", "work_category": "roads",
            "work_description": "Construction of approach road at Village B",
            "implementing_agency": "PWD Pune",
            "recommended_amount": "540000", "sanctioned_amount": "Rs 540000",
            "expenditure": "540000", "recommendation_date": "12/05/2022",
            "sanction_date": "20/06/2022", "completion_date": "10/02/2023",
            "status": "Work Completed",
        },
        {
            "work_id": "SAMPLE_W003", "state": "Maharashtra", "district": "Nagpur",
            "constituency": "Nagpur", "mp_name": "Sample MP B", "house": "Lok Sabha",
            "financial_year": "2023-24", "work_category": "Roads",
            "work_description": "Repair of village link road at Hingna",
            "implementing_agency": "ZP Nagpur",
            "recommended_amount": "550000", "sanctioned_amount": "550000",
            "expenditure": "300000", "recommendation_date": "2023-07-01",
            "sanction_date": "2023-08-10", "completion_date": "",
            "status": "Ongoing",
        },
        {
            "work_id": "SAMPLE_W004", "state": "Karnataka", "district": "Bengaluru Rural",
            "constituency": "Chikkballapur", "mp_name": "Sample MP C", "house": "Lok Sabha",
            "financial_year": "2023-24", "work_category": "Roads",
            "work_description": "Asphalting of main street in Devanahalli",
            "implementing_agency": "PRED Bengaluru",
            "recommended_amount": "520000", "sanctioned_amount": "520000",
            "expenditure": "400000", "recommendation_date": "2023-09-01",
            "sanction_date": "2023-10-05", "completion_date": "",
            "status": "In Progress",
        },
        {
            "work_id": "SAMPLE_W005", "state": "Karnataka", "district": "Mysuru",
            "constituency": "Mysuru", "mp_name": "Sample MP D", "house": "Lok Sabha",
            "financial_year": "2023-24", "work_category": "Roads",
            "work_description": "Culvert and drainage road work at Nanjangud",
            "implementing_agency": "PWD Mysuru",
            "recommended_amount": "480000", "sanctioned_amount": "480000",
            "expenditure": "480000", "recommendation_date": "2023-06-01",
            "sanction_date": "2023-07-15", "completion_date": "2024-01-10",
            "status": "Completed",
        },
        {
            "work_id": "SAMPLE_W006", "state": "Tamil Nadu", "district": "Madurai",
            "constituency": "Madurai", "mp_name": "Sample MP E", "house": "Lok Sabha",
            "financial_year": "2023-24", "work_category": "Roads",
            "work_description": "Paver block road at Melur Ward 4",
            "implementing_agency": "DRDA Madurai",
            "recommended_amount": "510000", "sanctioned_amount": "510000",
            "expenditure": "250000", "recommendation_date": "2023-11-01",
            "sanction_date": "2023-12-01", "completion_date": "",
            "status": "Ongoing",
        },
        {
            "work_id": "SAMPLE_W007", "state": "Bihar", "district": "Patna",
            "constituency": "Patna Sahib", "mp_name": "Sample MP F", "house": "Lok Sabha",
            "financial_year": "2023-24", "work_category": "Roads",
            "work_description": "Brick soling road at Danapur",
            "implementing_agency": "DM Patna",
            "recommended_amount": "490000", "sanctioned_amount": "490000",
            "expenditure": "", "recommendation_date": "2023-12-10",
            "sanction_date": "2024-01-15", "completion_date": "",
            "status": "Pending",
        },
        {
            "work_id": "SAMPLE_W008", "state": "Rajasthan", "district": "Jaipur",
            "constituency": "Jaipur", "mp_name": "Sample MP G", "house": "Rajya Sabha",
            "financial_year": "2023-24", "work_category": "Roads",
            "work_description": "Interlocking tile road at Sanganer",
            "implementing_agency": "ZP Jaipur",
            "recommended_amount": "530000", "sanctioned_amount": "530000",
            "expenditure": "530000", "recommendation_date": "2023-05-05",
            "sanction_date": "2023-06-10", "completion_date": "2023-11-30",
            "status": "Completed",
        },
        # --- Small category (< 8 works) to test R5 group-size skip ---
        {
            "work_id": "SAMPLE_W009", "state": "Kerala", "district": "Kochi",
            "constituency": "Ernakulam", "mp_name": "Sample MP H", "house": "Lok Sabha",
            "financial_year": "2023-24", "work_category": "Drinking Water",
            "work_description": "Overhead water tank at Aluva",
            "implementing_agency": "KWA Ernakulam",
            "recommended_amount": "800000", "sanctioned_amount": "800000",
            "expenditure": "700000", "recommendation_date": "2023-06-01",
            "sanction_date": "2023-07-01", "completion_date": "2024-01-15",
            "status": "Completed",
        },
        {
            "work_id": "SAMPLE_W010", "state": "Kerala", "district": "Kochi",
            "constituency": "Ernakulam", "mp_name": "Sample MP H", "house": "Lok Sabha",
            "financial_year": "2023-24", "work_category": "Drinking Water",
            "work_description": "Tube well and handpump at Perumbavoor",
            "implementing_agency": "KWA Ernakulam",
            "recommended_amount": "9500000", "sanctioned_amount": "9500000",
            "expenditure": "9000000", "recommendation_date": "2023-07-01",
            "sanction_date": "2023-08-01", "completion_date": "2024-02-01",
            "status": "Completed",
        },
        # --- Planted Anomaly R1_OVERSPEND ---
        {
            "work_id": "SAMPLE_A01", "state": "Maharashtra", "district": "Pune",
            "constituency": "Pune", "mp_name": "Sample MP A", "house": "Lok Sabha",
            "financial_year": "2022-23", "work_category": "Roads",
            "work_description": "Widening of internal road at Kothrud",
            "implementing_agency": "PWD Pune",
            "recommended_amount": "500000", "sanctioned_amount": "500000",
            "expenditure": "625000", "recommendation_date": "2022-08-01",
            "sanction_date": "2022-09-01", "completion_date": "2023-03-15",
            "status": "Completed",
        },
        # --- Planted Anomaly R2_LONG_ONGOING (> 730 days as of 2024-03-31) ---
        {
            "work_id": "SAMPLE_A02", "state": "Uttar Pradesh", "district": "Lucknow",
            "constituency": "Lucknow", "mp_name": "Sample MP I", "house": "Lok Sabha",
            "financial_year": "2021-22", "work_category": "Roads",
            "work_description": "Construction of link road at Mohanlalganj",
            "implementing_agency": "PWD Lucknow",
            "recommended_amount": "500000", "sanctioned_amount": "500000",
            "expenditure": "150000", "recommendation_date": "2021-06-01",
            "sanction_date": "2021-07-15", "completion_date": "",
            "status": "Ongoing",
        },
        # --- Planted Anomaly R3_NO_EXPENDITURE (> 365 days, expenditure == 0) ---
        {
            "work_id": "SAMPLE_A03", "state": "Bihar", "district": "Gaya",
            "constituency": "Gaya", "mp_name": "Sample MP J", "house": "Lok Sabha",
            "financial_year": "2022-23", "work_category": "Roads",
            "work_description": "Rural road repair at Bodh Gaya",
            "implementing_agency": "DM Gaya",
            "recommended_amount": "500000", "sanctioned_amount": "500000",
            "expenditure": "0", "recommendation_date": "2022-06-01",
            "sanction_date": "2022-07-01", "completion_date": "",
            "status": "Ongoing",
        },
        # --- Planted Anomaly R4_NEAR_DUPLICATE (pair with SAMPLE_W001) ---
        {
            "work_id": "SAMPLE_A04", "state": "Maharashtra", "district": "Pune",
            "constituency": "Pune", "mp_name": "Sample MP A", "house": "Lok Sabha",
            "financial_year": "2022-23", "work_category": "Roads",
            "work_description": "Construction of CC road at Village A.",
            "implementing_agency": "PWD Pune",
            "recommended_amount": "500000", "sanctioned_amount": "500000",
            "expenditure": "450000", "recommendation_date": "2022-05-15",
            "sanction_date": "2022-06-20", "completion_date": "2023-02-01",
            "status": "Completed",
        },
        # --- Planted Anomaly R5_HIGH_COST_IQR (extreme outlier in Roads) ---
        {
            "work_id": "SAMPLE_A05", "state": "Gujarat", "district": "Ahmedabad",
            "constituency": "Ahmedabad East", "mp_name": "Sample MP K", "house": "Lok Sabha",
            "financial_year": "2023-24", "work_category": "Roads",
            "work_description": "High-specification arterial road at Sanand",
            "implementing_agency": "R&B Ahmedabad",
            "recommended_amount": "5000000", "sanctioned_amount": "5000000",
            "expenditure": "4800000", "recommendation_date": "2023-08-01",
            "sanction_date": "2023-09-01", "completion_date": "2024-02-20",
            "status": "Completed",
        },
        # --- Planted Anomaly R6_ENTRY_ERROR (negative amount + sanction before recommendation) ---
        {
            "work_id": "SAMPLE_A06", "state": "Odisha", "district": "Cuttack",
            "constituency": "Cuttack", "mp_name": "Sample MP L", "house": "Lok Sabha",
            "financial_year": "2023-24", "work_category": "Roads",
            "work_description": "Drainage and road repair at Salipur",
            "implementing_agency": "DRDA Cuttack",
            "recommended_amount": "500000", "sanctioned_amount": "-250000",
            "expenditure": "100000", "recommendation_date": "2023-10-15",
            "sanction_date": "2023-09-01", "completion_date": "",
            "status": "Ongoing",
        },
    ]
    df = pd.DataFrame(rows)
    # Add one exact duplicate of SAMPLE_W001 to verify exact deduplication
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    return df


def generate_sample_csv(path: str = "data/raw/SAMPLE_mplads_works.csv") -> pd.DataFrame:
    """Write the synthetic SAMPLE CSV to disk and return the DataFrame."""
    out = resolve_path(path)
    df = build_sample_dataframe()
    df.to_csv(out, index=False)
    return df


if __name__ == "__main__":
    df = generate_sample_csv()
    print(f"Generated SAMPLE dataset with {len(df)} rows at data/raw/SAMPLE_mplads_works.csv")
