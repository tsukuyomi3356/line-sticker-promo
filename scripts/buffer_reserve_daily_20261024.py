#!/usr/bin/env python3
"""Compatibility entry point; daily behavior is implemented once."""
import os
os.environ['PROMO_DATE']='2026-10-24'
from buffer_reserve_daily import main
if __name__=='__main__':
    import sys
    try: main()
    except Exception as exc:
        print('STOPPED_SAFE: '+str(exc)[:240],flush=True)
        sys.exit(1)
