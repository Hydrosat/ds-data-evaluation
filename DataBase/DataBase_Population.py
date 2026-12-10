import pandas as pd
from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv

load_dotenv()

database_url = os.getenv("DATABASE_URL")
engine = create_engine(database_url)

Campaigns = pd.read_excel(".data/populate_test.xlsx",
                                  sheet_name = "test_campaign")
Companies = pd.read_excel(".data/populate_test.xlsx",
                                  sheet_name = "test_company")
Relationship = pd.read_excel(".data/populate_test.xlsx",
                                  sheet_name = "company_campaign")

Devices = pd.read_excel(".data/populate_test.xlsx",sheet_name = "test_devices")
Fields = pd.read_excel(".data/populate_test.xlsx", sheet_name = "test_fields")

with engine.begin() as connection:
    Campaigns.to_sql("campaigns", connection, index=False, if_exists="append")
    Companies.to_sql("companies", connection, index=False, if_exists="append")
    Devices.to_sql("devices", connection, index=False, if_exists="append")
    Fields.to_sql("fields_metadata", connection, index=False, if_exists="append")

    Campaigns_ids = pd.read_sql(
        text("""SELECT campaign_id AS campaign_id, name AS name_campaign FROM campaigns"""), connection,
    )
    Companies_ids = pd.read_sql(
        text("""SELECT company_id AS company_id, name AS name_company FROM companies"""), connection,
    )

    junction_rows = Relationship.merge(Campaigns_ids, on="name_campaign", how="left", validate="many_to_one")
    junction_rows = junction_rows.merge(Companies_ids, on="name_company", how="left", validate="many_to_one")

    junction_rows = (junction_rows[["campaign_id", "company_id"]].drop_duplicates())
    junction_rows.to_sql("company_campaigns", connection, index=False, if_exists="append")

