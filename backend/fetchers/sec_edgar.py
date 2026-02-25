import asyncio
import json
import urllib.request
from .base import BaseFetcher

class SecEdgarFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, target: str, email: str = "argus_system@example.com"):
        super().__init__(name, is_vital)
        # Target could be a CIK or a Ticker string
        self.target = str(target)
        self.email = email
        
    async def fetch_data(self) -> dict:
        def fetch():
            try:
                from edgar import Company, set_identity
                # edgartools requires an identity set for SEC rate limiting
                set_identity(self.email)
                
                # Init the entity and fetch the 13F-HR
                entity = Company(self.target)
                filings = entity.get_filings(form="13F-HR")
                
                if not filings:
                    return {"price": 0.0, "change": 0.0}
                    
                latest_13f = filings.latest()
                
                if not latest_13f:
                    return {"price": 0.0, "change": 0.0}
                    
                # Extract the holdings dataframe
                # Note: This operation can be heavy as it parses the XML
                holdings_df = latest_13f.obj().holdings
                
                if holdings_df is None or holdings_df.empty:
                    return {"price": 0.0, "change": 0.0}
                
                import pandas as pd
                import math
                
                # Ensure the column exists depending on the edgartools parsed structure
                value_col = 'value' if 'value' in holdings_df.columns else holdings_df.columns[3]
                
                # SEC XML sometimes returns strings for values, preventing arithmetic. Force numeric.
                total_value = pd.to_numeric(holdings_df[value_col], errors='coerce').fillna(0).sum()
                
                # As a generic proxy, return log10 of the AUM as the price metric, 
                # and total number of unique positions as change proxy
                scaled_aum = math.log10(total_value + 1) if total_value > 0 else 0.0
                num_positions = len(holdings_df)
                
                return {
                    "price": float(scaled_aum * 10), # Scale to a visible metric size
                    "change": float(num_positions)   # Position count momentum
                }
                
            except Exception as e:
                import logging
                logging.error(f"edgartools Error [{self.name}]: {e}")
                return {"price": 0.0, "change": 0.0}
                
        return await asyncio.to_thread(fetch)
