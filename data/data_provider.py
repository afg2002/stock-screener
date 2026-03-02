"""
Data Provider - Indonesian Stock Data
Using Yahoo Finance API directly
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
from typing import Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import os
import re
import json


class DataProvider:
    """Indonesian Stock Data Provider"""

    # Cache for historical data (ticker -> (data, timestamp))
    _cache: Dict[str, tuple] = {}
    _cache_duration = 300  # 5 minutes cache

    # Known invalid/delisted tickers (404 on Yahoo Finance)
    INVALID_TICKERS = {
        # Delisted or no longer trading
        "TOP.JK",
        "KRES.JK",
        "NETS.JK",
        "MASA.JK",
        "SCTV.JK",
        "WALU.JK",
        "DNSY.JK",
        "GWIH.JK",
        "TELE.JK",
        "MULY.JK",
        "BUKC.JK",
        "KLBF.JK",
        "SRAJ.JK",
        "TAXI.JK",
        "TRUS.JK",
        "PUDP.JK",
        "BNBR.JK",
        "BUKA.JK",
        "DYAN.JK",
        "MREI.JK",
        "PBID.JK",
        "DIKA.JK",
        "MOLL.JK",
        "SIMA.JK",
        "SIPM.JK",
        "ADES.JK",
        "AKKU.JK",
        "BSMI.JK",
        "CLPI.JK",
        "DPNS.JK",
        "DVLA.JK",
        "INPC.JK",
        "ISSP.JK",
        "JAST.JK",
        "LCKM.JK",
        "LMAS.JK",
        "LPCK.JK",
        "MTPK.JK",
        "MYOH.JK",
        "PDES.JK",
        "PKPK.JK",
        "PLIN.JK",
        "POLL.JK",
        "PRAI.JK",
        "PRAS.JK",
        "PTDU.JK",
        "PTPS.JK",
        "RAJA.JK",
        "RIGS.JK",
        "RMBA.JK",
        "SATU.JK",
        "SBBP.JK",
        "SCNP.JK",
        "SIPD.JK",
        "SKBM.JK",
        "SMBR.JK",
        "SMGR.JK",
        "SONI.JK",
        "SRSN.JK",
        "SSMS.JK",
        "SULI.JK",
        "TAMU.JK",
        "TIRA.JK",
        "TRIM.JK",
        "TSPC.JK",
        "UDNL.JK",
        "UNIC.JK",
        "VRNA.JK",
        "WEGE.JK",
        "WOOD.JK",
        "XLON.JK",
        "YELO.JK",
        "ZBRA.JK",
        "ZENP.JK",
        "ZINC.JK",
        # Warrants and rights (not regular stocks)
        "ARTO.JK",
        "BFIL.JK",
        "BRIS.JK",
        "BSSS.JK",
        "CROW.JK",
        "DEFI.JK",
        "DMMX.JK",
        "FILM.JK",
        "FIRE.JK",
        "GAME.JK",
        "HOPE.JK",
        "LUCK.JK",
        "MICE.JK",
        "NICK.JK",
        "PLAY.JK",
        "PURE.JK",
        "RACE.JK",
        "ROCK.JK",
        "SAFE.JK",
        "STAR.JK",
        "TIME.JK",
        "TRUE.JK",
        "VIVA.JK",
        "WISH.JK",
        "ZONE.JK",
    }

    # Cache for validated tickers
    VALID_TICKERS_CACHE: Optional[List[str]] = None

    # Popular Indonesian stocks (top liquid stocks) - cleaned list
    DEFAULT_TICKERS = [
        "BBCA.JK",  # BCA
        "BBRI.JK",  # BRI
        "TLKM.JK",  # Telkom
        "UNVR.JK",  # Unilever
        "ASII.JK",  # Astra
        "HMSP.JK",  # HM Sampoerna
        "SMGR.JK",  # Semen Indonesia
        "PTBA.JK",  # Bukit Asam
        "ANTM.JK",  # Aneka Tambang
        "EXCL.JK",  # XL Axiata
        "MNCN.JK",  # Media Nusantara
        "SCMA.JK",  # Surya Citra
        "LPKR.JK",  # Lippo Karawaci
        "BSDE.JK",  # Bumi Serpong
        "PWON.JK",  # Pakuwon
        "SMRA.JK",  # Summarecon
        "CTRA.JK",  # Ciputra Development
        "WIKA.JK",  # Wika
        "PTPP.JK",  # PP
        "WSKT.JK",  # Waskita
        "ADHI.JK",  # Adhi Karya
        "JSMR.JK",  # Jasa Marga
        "MIRA.JK",  # Mitra Pinasthika
        "KBLI.JK",  # KMI Wire & Cable
        "SCCO.JK",  # Supreme Cable
        "GDYR.JK",  # Goodyear
        "GGRM.JK",  # Gudang Garam
        "BNGA.JK",  # Bank CIMB Niaga
        "BNII.JK",  # Bank Maybank Indonesia
        "BMRI.JK",  # Bank Mandiri
        "BBNI.JK",  # Bank BNI
        "BDMN.JK",  # Bank Danamon
        "NISP.JK",  # Bank NISP OCBC
        "ARNA.JK",  # Arwana Citramulia
        "WEGE.JK",  # Wika Gebrakan
        "PGAS.JK",  # PGAS
        "BUMI.JK",  # Bumi Resources
        "PTRO.JK",  # Petrosea
        "ELSA.JK",  # Elnusa
        "BRPT.JK",  # Barito Pacific
        "ICBP.JK",  # Indofood CBP
        "INDF.JK",  # Indofood
        "INTP.JK",  # Indocement
        "JSMR.JK",  # Jasa Marga
        "KLBF.JK",  # Kalbe Farma
        "MNCN.JK",  # Media Nusantara
        "PPRO.JK",  # PP Property
        "SIDO.JK",  # Industri Jamu
        "TKIM.JK",  # Pabrik Kertas Tjiwi
        "TOWR.JK",  # Sarana Menara Nusantara
        "UNTR.JK",  # United Tractors
        "VIN.JK",  # Visi Media Asia
    ]

    # Extended list of Indonesian stocks (IDX) - more comprehensive
    EXTENDED_TICKERS: Optional[List[str]] = None  # Will be populated from web
    KNOWN_TICKERS_FILE = "./known_tickers.json"
    LAST_UPDATE_FILE = "./ticker_update.json"

    def __init__(self, cache_dir: str = "./cache"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        self.base_url = "https://query1.finance.yahoo.com/v8/finance/chart"

    @classmethod
    def _load_known_tickers(cls) -> set:
        """Load previously known tickers from file"""
        if os.path.exists(cls.KNOWN_TICKERS_FILE):
            try:
                with open(cls.KNOWN_TICKERS_FILE, "r") as f:
                    return set(json.load(f))
            except:
                pass
        return set()

    @classmethod
    def _save_known_tickers(cls, tickers: set):
        """Save known tickers to file"""
        try:
            with open(cls.KNOWN_TICKERS_FILE, "w") as f:
                json.dump(list(tickers), f)
        except:
            pass

    @classmethod
    def _get_last_update(cls) -> Optional[str]:
        """Get last ticker update date"""
        if os.path.exists(cls.LAST_UPDATE_FILE):
            try:
                with open(cls.LAST_UPDATE_FILE, "r") as f:
                    data = json.load(f)
                    return data.get("last_update")
            except:
                pass
        return None

    @classmethod
    def _save_last_update(cls):
        """Save last update timestamp"""
        try:
            with open(cls.LAST_UPDATE_FILE, "w") as f:
                json.dump({"last_update": datetime.now().strftime("%Y-%m-%d")}, f)
        except:
            pass

    @classmethod
    def check_for_new_ipos(
        cls, current_tickers: List[str], fetch_names: bool = False
    ) -> List[Dict]:
        """Check for new IPOs by comparing with known tickers

        Args:
            current_tickers: List of current tickers
            fetch_names: Whether to fetch company names (slower)
        """
        known = cls._load_known_tickers()
        current_set = set(current_tickers)

        new_tickers = current_set - known

        new_ipos = []
        for ticker in new_tickers:
            if ticker not in cls.INVALID_TICKERS:
                ipo_info = {
                    "ticker": ticker,
                    "name": "Fetching..." if fetch_names else "New Stock",
                    "status": "NEW",
                }
                if fetch_names:
                    ipo_info["name"] = cls._get_ticker_name(ticker)
                new_ipos.append(ipo_info)

        return new_ipos

    @classmethod
    def _get_ticker_name(cls, ticker: str) -> str:
        """Try to get ticker name from Yahoo Finance"""
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&range=1d"
            headers = {"User-Agent": "Mozilla/5.0"}
            resp = requests.get(url, headers=headers, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                meta = data.get("chart", {}).get("result", [{}])[0].get("meta", {})
                return meta.get("shortName", meta.get("longName", "Unknown"))
        except:
            pass
        return "Unknown"

    @classmethod
    def add_custom_ticker(cls, ticker: str, validate: bool = True) -> dict:
        """Add a custom ticker (for IPOs not yet in IDX data)

        Args:
            ticker: Ticker symbol (4 letters, with or without .JK)
            validate: Whether to validate on Yahoo Finance first

        Returns:
            dict with 'success', 'message', 'name', 'price' keys
        """
        ticker = ticker.upper()
        if not ticker.endswith(".JK"):
            ticker = f"{ticker}.JK"

        if len(ticker) != 7:
            return {"success": False, "message": "Invalid ticker format"}

        if ticker in cls.INVALID_TICKERS:
            return {"success": False, "message": "Ticker is in invalid list"}

        # Validate on Yahoo Finance
        name = "Unknown"
        price = 0

        if validate:
            try:
                url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&range=1d"
                headers = {"User-Agent": "Mozilla/5.0"}
                resp = requests.get(url, headers=headers, timeout=10)

                if resp.status_code != 200:
                    return {
                        "success": False,
                        "message": "Ticker not found on Yahoo Finance",
                    }

                data = resp.json()
                chart_result = data.get("chart", {}).get("result")

                if not chart_result or len(chart_result) == 0:
                    return {
                        "success": False,
                        "message": "Ticker not available on Yahoo Finance",
                    }

                meta = chart_result[0].get("meta", {})
                price = meta.get("regularMarketPrice", 0)

                if not price or price <= 0:
                    return {
                        "success": False,
                        "message": "Ticker has no valid price data",
                    }

                name = meta.get("shortName", meta.get("longName", "Unknown"))
            except Exception as e:
                return {"success": False, "message": f"Validation error: {str(e)}"}

        # Add to extended tickers
        if cls.EXTENDED_TICKERS and ticker not in cls.EXTENDED_TICKERS:
            cls.EXTENDED_TICKERS.append(ticker)

        # Add to known tickers
        known = cls._load_known_tickers()
        known.add(ticker)
        cls._save_known_tickers(known)

        return {
            "success": True,
            "message": "Ticker added successfully",
            "name": name,
            "price": price,
        }

    @classmethod
    def remove_invalid_ticker(cls, ticker: str):
        """Add ticker to invalid list"""
        ticker = ticker.upper()
        if not ticker.endswith(".JK"):
            ticker = f"{ticker}.JK"

        cls.INVALID_TICKERS.add(ticker)

        if cls.EXTENDED_TICKERS and ticker in cls.EXTENDED_TICKERS:
            cls.EXTENDED_TICKERS.remove(ticker)

    @classmethod
    def should_refresh_tickers(cls) -> bool:
        """Check if ticker list should be refreshed (daily)"""
        last_update = cls._get_last_update()
        if not last_update:
            return True

        today = datetime.now().strftime("%Y-%m-%d")
        return last_update != today

    @classmethod
    def get_all_indonesian_tickers(
        cls, force_refresh: bool = False, check_ipos: bool = True
    ) -> List[str]:
        """Fetch all Indonesian stock tickers from IDX official API

        Args:
            force_refresh: Force refresh even if cached
            check_ipos: Check for new IPOs and notify
        """
        if cls.EXTENDED_TICKERS and not force_refresh:
            return cls.EXTENDED_TICKERS

        print("[*] Fetching Indonesian stock tickers from IDX...")

        try:
            from curl_cffi import requests

            headers = {
                "accept": "application/json, text/plain, */*",
                "Referer": "https://www.idx.co.id/id/perusahaan-tercatat/profil-perusahaan/",
            }

            url = "https://www.idx.co.id/primary/ListedCompany/GetCompanyProfiles?start=0&length=9999"

            response = requests.get(
                url, headers=headers, impersonate="chrome", timeout=60
            )

            if response.status_code == 200:
                data = response.json()
                companies = data.get("data", [])

                tickers = []
                for company in companies:
                    kode_emiten = company.get("KodeEmiten", "")
                    efek_saham = company.get("EfekEmiten_Saham", False)

                    if kode_emiten and len(kode_emiten) == 4 and efek_saham:
                        ticker = f"{kode_emiten}.JK"
                        tickers.append(ticker)

                if tickers:
                    cls.EXTENDED_TICKERS = tickers
                    print(f"[OK] Loaded {len(tickers)} Indonesian tickers from IDX")

                    if check_ipos:
                        new_ipos = cls.check_for_new_ipos(tickers)
                        if new_ipos:
                            print(f"\n*** NEW IPOs DETECTED ({len(new_ipos)}) ***")
                            for ipo in new_ipos[:10]:
                                print(f"  - {ipo['ticker']}: {ipo['name']}")
                            if len(new_ipos) > 10:
                                print(f"  ... and {len(new_ipos) - 10} more")
                            print()

                        cls._save_known_tickers(set(tickers))
                        cls._save_last_update()

                    return tickers

        except ImportError:
            print("[!] curl_cffi not installed, falling back to idxdata3.co.id")
        except Exception as e:
            print(f"[!] Error fetching from IDX: {e}")

        print("[*] Using fallback ticker list...")
        tickers = cls._get_extended_ticker_list()
        cls.EXTENDED_TICKERS = tickers
        return tickers

    @classmethod
    def validate_tickers(cls, tickers: List[str], max_workers: int = 10) -> List[str]:
        """Validate tickers by checking Yahoo Finance availability"""
        print(f"[*] Validating {len(tickers)} tickers...")
        valid = []

        def check_ticker(ticker: str) -> Optional[str]:
            try:
                url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&range=1d"
                headers = {"User-Agent": "Mozilla/5.0"}
                resp = requests.get(url, headers=headers, timeout=10)
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("chart", {}).get("result"):
                        return ticker
            except:
                pass
            return None

        from concurrent.futures import ThreadPoolExecutor, as_completed

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(check_ticker, t): t for t in tickers}
            for future in as_completed(futures):
                result = future.result()
                if result:
                    valid.append(result)

        print(f"[OK] {len(valid)} valid tickers, {len(tickers) - len(valid)} invalid")
        return valid

    @classmethod
    def get_validated_tickers(cls, force_refresh: bool = False) -> List[str]:
        """Get tickers that are validated to work on Yahoo Finance"""
        if cls.VALID_TICKERS_CACHE and not force_refresh:
            return cls.VALID_TICKERS_CACHE

        all_tickers = cls.get_all_indonesian_tickers(force_refresh)
        # Filter out known invalid
        filtered = [t for t in all_tickers if t not in cls.INVALID_TICKERS]
        # For now, return filtered list (full validation takes time)
        cls.VALID_TICKERS_CACHE = filtered
        return filtered

    @classmethod
    def _get_extended_ticker_list(cls) -> List[str]:
        """Get extended hardcoded list of Indonesian stocks"""
        # Comprehensive IDX ticker list
        extended = [
            # Banks
            "BBCA.JK",
            "BBRI.JK",
            "BMRI.JK",
            "BBNI.JK",
            "BNGA.JK",
            "BNII.JK",
            "BDMN.JK",
            "NISP.JK",
            "BTPN.JK",
            "MEGA.JK",
            "BSSI.JK",
            "BSIM.JK",
            "BABA.JK",
            "PNBN.JK",
            "NIRO.JK",
            "MCOR.JK",
            "LBBR.JK",
            "BBTN.JK",
            # Consumer
            "UNVR.JK",
            "HMSP.JK",
            "GGRM.JK",
            "ICBP.JK",
            "INDF.JK",
            "SIDO.JK",
            "KLBF.JK",
            "MBTO.JK",
            "COCO.JK",
            "ROT1.JK",
            "WIIM.JK",
            "DLMN.JK",
            "ULTJ.JK",
            "AMRT.JK",
            "MIDI.JK",
            "MAPB.JK",
            "RANC.JK",
            "CPIN.JK",
            "JPFA.JK",
            "FEST.JK",
            "HOKI.JK",
            "WOOD.JK",
            "SOTS.JK",
            "TOTO.JK",
            "KDSI.JK",
            "KICI.JK",
            "KONI.JK",
            "BELL.JK",
            "ALDO.JK",
            "EKAD.JK",
            # Telecommunication
            "TLKM.JK",
            "EXCL.JK",
            "FREN.JK",
            "ISAT.JK",
            "MORA.JK",
            # Mining & Resources
            "ANTM.JK",
            "PTBA.JK",
            "BUMI.JK",
            "BYAN.JK",
            "ITMG.JK",
            "ADRO.JK",
            "INDY.JK",
            "HRUM.JK",
            "MBAP.JK",
            "MSFT.JK",
            "GEMS.JK",
            "TINS.JK",
            "SUNE.JK",
            "ELSA.JK",
            "PTRO.JK",
            "BESS.JK",
            "OKEL.JK",
            "ZINC.JK",
            "LAVA.JK",
            "CITA.JK",
            "DKFT.JK",
            "CORD.JK",
            "KRES.JK",
            "SMF.JK",
            # Steel & Metal
            "KRAS.JK",
            "TLSI.JK",
            "LPSI.JK",
            "ANJL.JK",
            "JKSW.JK",
            "PTSP.JK",
            "INCO.JK",
            "NICL.JK",
            "ZONE.JK",
            "BMAS.JK",
            "PICO.JK",
            "NDST.JK",
            # Construction & Infrastructure
            "ASII.JK",
            "WIKA.JK",
            "PTPP.JK",
            "WSKT.JK",
            "ADHI.JK",
            "JSMR.JK",
            "PWON.JK",
            "SMRA.JK",
            "LPKR.JK",
            "BSDE.JK",
            "CTRA.JK",
            "PPRU.JK",
            "DPRD.JK",
            "MMLU.JK",
            "DICL.JK",
            "KIJA.JK",
            "KIOS.JK",
            "OMRE.JK",
            "GWSA.JK",
            "BAPA.JK",
            "BEKS.JK",
            "BKDP.JK",
            "BLTZ.JK",
            "BMGR.JK",
            # Automotive
            "MIRA.JK",
            "AISA.JK",
            "BAMU.JK",
            "BRAM.JK",
            "HEAL.JK",
            "IMAS.JK",
            "INDS.JK",
            "JECC.JK",
            "LCKM.JK",
            "LENS.JK",
            "MMIX.JK",
            "MPRD.JK",
            "NIPS.JK",
            "NUSA.JK",
            "PRAS.JK",
            "RAWJ.JK",
            "SCDM.JK",
            "SIMP.JK",
            "SMSM.JK",
            "SQMI.JK",
            "SURE.JK",
            "TRIS.JK",
            "TRST.JK",
            "TURI.JK",
            # Real Estate
            "DUTI.JK",
            "EMTK.JK",
            "GTRA.JK",
            "IPAC.JK",
            "LPCK.JK",
            "MDLN.JK",
            "NCLA.JK",
            "DILD.JK",
            "LAND.JK",
            "MBSM.JK",
            "MTLA.JK",
            "PANR.JK",
            "POLA.JK",
            "PSAB.JK",
            "RODI.JK",
            "RUSS.JK",
            "SCPI.JK",
            "SIIP.JK",
            "TIRT.JK",
            "TURI.JK",
            "URBN.JK",
            "WTFG.JK",
            "ELTY.JK",
            "FMII.JK",
            # Energy
            "PGAS.JK",
            "PERT.JK",
            "PTTEP.JK",
            "AKRA.JK",
            "ELNUSA.JK",
            "ENRG.JK",
            "HARIT.JK",
            "KOPI.JK",
            "LPGI.JK",
            "META.JK",
            "MTFN.JK",
            "PETR.JK",
            # Healthcare
            "HEAL.JK",
            "KLBF.JK",
            "INVS.JK",
            "MIKA.JK",
            "PEHA.JK",
            "SILO.JK",
            "TCID.JK",
            "VRNA.JK",
            "ZORA.JK",
            "APIC.JK",
            "BIKA.JK",
            "BINA.JK",
            # Media & Entertainment
            "MNCN.JK",
            "SCMA.JK",
            "VIN.JK",
            "EMTK.JK",
            "LTNY.JK",
            "MDIA.JK",
            "NETV.JK",
            "RIGS.JK",
            "SCTV.JK",
            "TRIL.JK",
            "VIVA.JK",
            "WIFI.JK",
            # Technology
            "BBNI.JK",
            "BTEL.JK",
            "DART.JK",
            "DGIK.JK",
            "DNSY.JK",
            "GTSI.JK",
            "IBMN.JK",
            "IMJX.JK",
            "KOBX.JK",
            "LPLI.JK",
            "MTDL.JK",
            "NETS.JK",
            "NXSN.JK",
            "OCAP.JK",
            "PGJO.JK",
            "PJTG.JK",
            "PTPW.JK",
            "RILS.JK",
            "SAMF.JK",
            "SOTS.JK",
            "TDEX.JK",
            "TGRM.JK",
            "UNIQ.JK",
            "WICO.JK",
            # Others
            "BRPT.JK",
            "TPIA.JK",
            "SMGR.JK",
            "INTP.JK",
            "TOWR.JK",
            "UNTR.JK",
            "TKIM.JK",
            "APEX.JK",
            "BIPI.JK",
            "BKSL.JK",
            "CMNP.JK",
            "DEWA.JK",
            "DOID.JK",
            "ESSA.JK",
            "GAMA.JK",
            "GWIH.JK",
            "HADE.JK",
            "IBFN.JK",
            "IGAR.JK",
            "IIBK.JK",
            "INDR.JK",
            "IPOL.JK",
            "ITUN.JK",
            "JATT.JK",
            "JPRS.JK",
            "JSTM.JK",
            "KEEN.JK",
            "KFLM.JK",
            "KOBE.JK",
            "KPAL.JK",
            "LIMA.JK",
            "LINC.JK",
            "LUGU.JK",
            "MAMI.JK",
            "MASA.JK",
            "MIKA.JK",
            "MLBI.JK",
            "MPO.JK",
            "MWIC.JK",
            "NCAA.JK",
            "NEMO.JK",
            "NIND.JK",
            "NLYT.JK",
            "NRCA.JK",
            "OLIV.JK",
            "PALM.JK",
            "PAMG.JK",
            "PAPU.JK",
            "PDPP.JK",
            "PGLI.JK",
            "PJTK.JK",
            "PKPK.JK",
            "PLAS.JK",
            "PNRL.JK",
            "POOL.JK",
            "PPRO.JK",
            "PRAS.JK",
            "PSDM.JK",
            "PSGO.JK",
            "PTHM.JK",
            "PXNL.JK",
            "PYFA.JK",
            "RALS.JK",
            "RELI.JK",
            "RICM.JK",
            "RIMO.JK",
            "RMBA.JK",
            "SBAT.JK",
            "SDMU.JK",
            "SHIP.JK",
            "SIIP.JK",
            "SILO.JK",
            "SIMA.JK",
            "SIPM.JK",
            "SKBM.JK",
            "SKLT.JK",
            "SLIS.JK",
            "SMAR.JK",
            "SPMA.JK",
            "SRIL.JK",
            "SSIA.JK",
            "SSTO.JK",
            "STTP.JK",
            "SUGI.JK",
            "TAHUN.JK",
            "TIFA.JK",
            "TINS.JK",
            "TOBA.JK",
            "TOKS.JK",
            "TOMI.JK",
            "TONI.JK",
            "TOYS.JK",
            "PIAT.JK",
            "TRIM.JK",
            "TUGU.JK",
            "UNIC.JK",
            "UNIT.JK",
            "VOKS.JK",
            "WALU.JK",
            "WICO.JK",
            "WIIM.JK",
            "WIMA.JK",
            "WINS.JK",
            "WISM.JK",
            "XCID.JK",
            "YELO.JK",
            "ZAWA.JK",
            "ZBRA.JK",
            # Newer listings
            "AMMN.JK",
            "CUAN.JK",
            "BREN.JK",
            "PANI.JK",
            "DSSA.JK",
            "MORA.JK",
            "BRMS.JK",
            "DCII.JK",
            "ITMG.JK",
            "TOP.JK",
            "DOID.JK",
            "SRSN.JK",
            "NUSA.JK",
            "BFIN.JK",
            "BTPS.JK",
            "JCI.JK",
            "BBHI.JK",
            "LPGI.JK",
        ]

        # Remove duplicates and sort
        return list(set(extended))

    def _fetch_chart_data(
        self, ticker: str, interval: str = "1m", range_param: str = "1d"
    ) -> Optional[Dict]:
        """Fetch chart data from Yahoo Finance API directly"""
        # Skip known invalid tickers silently
        if ticker in self.INVALID_TICKERS:
            return None

        try:
            url = f"{self.base_url}/{ticker}?interval={interval}&range={range_param}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            if "404" not in str(e):
                pass
            return None
        except Exception:
            return None

    def get_stock_info(
        self, ticker: str, interval: str = "1m", range_param: str = "1d"
    ) -> Optional[Dict]:
        """Get detailed stock info using Yahoo Finance API directly

        Args:
            ticker: Stock ticker symbol (e.g., 'BRPT.JK')
            interval: Time interval (1m, 5m, 15m, 1h, 1d, 1wk, 1mo)
            range_param: Time range (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
        """
        try:
            data = self._fetch_chart_data(
                ticker, interval=interval, range_param=range_param
            )

            if not data or "chart" not in data or "result" not in data["chart"]:
                return None

            result = data["chart"]["result"]
            if not result:
                return None

            result = result[0]
            meta = result.get("meta", {})
            indicators = result.get("indicators", {})
            quote = indicators.get("quote", [{}])[0] if indicators.get("quote") else {}

            # Extract price data from quote
            opens = quote.get("open", [])
            highs = quote.get("high", [])
            lows = quote.get("low", [])
            closes = quote.get("close", [])
            volumes = quote.get("volume", [])

            # Get current price - prefer last close from quote, fallback to meta
            current_price = meta.get("regularMarketPrice", 0)
            if closes:
                # Find last non-None close price
                for c in reversed(closes):
                    if c is not None:
                        current_price = c
                        break

            # Get previous close from meta
            previous_close = meta.get("previousClose", 0)

            # Get open price - first non-None value
            open_price = 0
            if opens:
                for o in opens:
                    if o is not None:
                        open_price = o
                        break

            # Get day high/low - use meta if available, otherwise calculate from quote
            day_high = meta.get("regularMarketDayHigh", 0)
            day_low = meta.get("regularMarketDayLow", 0)

            if not day_high and highs:
                valid_highs = [h for h in highs if h is not None]
                if valid_highs:
                    day_high = max(valid_highs)

            if not day_low and lows:
                valid_lows = [l for l in lows if l is not None]
                if valid_lows:
                    day_low = min(valid_lows)

            # Get volume - use meta if available, otherwise from quote
            volume = meta.get("regularMarketVolume", 0)
            if not volume and volumes:
                for v in reversed(volumes):
                    if v is not None:
                        volume = v
                        break

            return {
                "ticker": ticker.replace(".JK", ""),
                "full_ticker": ticker,
                "name": meta.get("shortName", meta.get("longName", "N/A")),
                "price": current_price,
                "previous_close": previous_close,
                "open": open_price,
                "day_high": day_high,
                "day_low": day_low,
                "volume": volume,
                "avg_volume": meta.get("averageDailyVolume3Month", 0),
                "market_cap": meta.get("marketCap", 0),
                "pe_ratio": 0,  # Not available in chart API
                "eps": 0,  # Not available in chart API
                "dividend_yield": 0,  # Not available in chart API
                "52w_high": meta.get("fiftyTwoWeekHigh", 0),
                "52w_low": meta.get("fiftyTwoWeekLow", 0),
                "sector": "N/A",  # Not available in chart API
                "industry": "N/A",  # Not available in chart API
            }
        except Exception as e:
            print(f"[!] Error fetching {ticker}: {e}")
            return None

    def get_historical_data(
        self, ticker: str, period: str = "1y", use_cache: bool = True
    ) -> Optional[pd.DataFrame]:
        """Get historical price data using Yahoo Finance API directly with caching"""

        # Check cache first
        cache_key = f"{ticker}_{period}"
        if use_cache and cache_key in self._cache:
            cached_data, cached_time = self._cache[cache_key]
            if time.time() - cached_time < self._cache_duration:
                return cached_data

        try:
            # Map period to range parameter
            period_map = {
                "1d": "1d",
                "5d": "5d",
                "1mo": "1mo",
                "3mo": "3mo",
                "6mo": "6mo",
                "1y": "1y",
                "2y": "2y",
                "5y": "5y",
                "10y": "10y",
            }

            range_param = period_map.get(period, "1y")

            # Use appropriate interval based on range
            if range_param in ["1d", "5d"]:
                interval = "1m"
            elif range_param in ["1mo", "3mo"]:
                interval = "1h"
            else:
                interval = "1d"

            data = self._fetch_chart_data(
                ticker, interval=interval, range_param=range_param
            )

            if not data or "chart" not in data or "result" not in data["chart"]:
                return None

            result = data["chart"]["result"]
            if not result:
                return None

            result = result[0]
            timestamps = result.get("timestamp", [])
            indicators = result.get("indicators", {})
            quote = indicators.get("quote", [{}])[0] if indicators.get("quote") else {}

            # Build DataFrame
            df_data = {
                "Open": quote.get("open", []),
                "High": quote.get("high", []),
                "Low": quote.get("low", []),
                "Close": quote.get("close", []),
                "Volume": quote.get("volume", []),
            }

            df = pd.DataFrame(df_data)

            if timestamps:
                df.index = pd.to_datetime(timestamps, unit="s")

            # Cache the result
            if use_cache:
                self._cache[cache_key] = (df, time.time())

            return df
        except Exception:
            return None

    def get_multiple_stocks(
        self, tickers: List[str], show_progress: bool = True
    ) -> Dict[str, Dict]:
        """Get data for multiple stocks in parallel"""
        results = {}

        def fetch_ticker(ticker):
            return ticker, self.get_stock_info(ticker)

        total = len(tickers)
        completed = 0

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {executor.submit(fetch_ticker, t): t for t in tickers}

            for future in as_completed(futures):
                ticker, data = future.result()
                completed += 1

                if data:
                    results[ticker] = data

                if show_progress:
                    print(
                        f"\r[*] Fetching data: {completed}/{total} stocks...",
                        end="",
                        flush=True,
                    )

        if show_progress:
            print(f"\r[OK] Fetched data for {completed}/{total} stocks           ")

        return results

    def get_sector_performance(self) -> Dict[str, Dict]:
        """Get sector performance data"""
        sectors = {
            "Finance": ["BBCA.JK", "BBRI.JK", "BMRI.JK", "BNI.JK"],
            "Consumer": ["UNVR.JK", "HMSP.JK", "GGRM.JK"],
            "Infrastructure": ["TLKM.JK", "EXCL.JK", "FREN.JK"],
            "Mining": ["ANTM.JK", "PTBA.JK", "BUMI.JK"],
            "Construction": ["WIKA.JK", "PTPP.JK", "WSKT.JK"],
            "Automotive": ["ASII.JK", "MIRA.JK"],
            "Real Estate": ["LPKR.JK", "BSDE.JK", "SMRA.JK"],
        }

        sector_data = {}

        for sector, tickers in sectors.items():
            stocks = self.get_multiple_stocks(tickers, show_progress=False)

            if stocks:
                prices = [s["price"] for s in stocks.values() if s and s["price"]]
                if prices:
                    sector_data[sector] = {
                        "avg_price": np.mean(prices),
                        "stocks_count": len(stocks),
                        "stocks": stocks,
                    }

        return sector_data

    def get_market_summary(self) -> Dict:
        """Get overall market summary"""
        main_indices = ["^JKSE", "BBCA.JK", "BBRI.JK", "TLKM.JK"]

        summary = {}
        for ticker in main_indices:
            data = self.get_stock_info(ticker)
            if data:
                summary[ticker] = data

        return summary

    @classmethod
    def get_ihsg_price(cls) -> Optional[Dict]:
        """Get IHSG (Jakarta Composite Index) price"""
        try:
            url = "https://query1.finance.yahoo.com/v8/finance/chart/%5EJKSE?interval=1d&range=1d"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                result = data.get("chart", {}).get("result", [{}])[0]
                meta = result.get("meta", {})

                price = meta.get("regularMarketPrice", 0)
                prev_close = meta.get("previousClose", 0)
                change = price - prev_close if price and prev_close else 0
                change_pct = (change / prev_close * 100) if prev_close > 0 else 0

                return {
                    "price": price,
                    "prev_close": prev_close,
                    "change": change,
                    "change_pct": change_pct,
                }
        except:
            pass
        return None

    def get_top_movers(
        self,
        tickers: Optional[List[str]] = None,
        limit: int = 10,
        scan_all: bool = False,
    ) -> Dict:
        """Get top gainers and losers

        Args:
            tickers: List of tickers to scan (optional)
            limit: Number of top gainers/losers to return
            scan_all: If True, scan ALL Indonesian stocks
        """
        if tickers is None:
            if scan_all:
                tickers = self.get_all_indonesian_tickers()
            else:
                tickers = self.DEFAULT_TICKERS[:30]

        stocks = self.get_multiple_stocks_parallel(tickers, show_progress=True)

        gainers = []
        losers = []

        for ticker, info in stocks.items():
            if info is None:
                continue

            price = info.get("price", 0)
            prev_close = info.get("previous_close", 0)

            if prev_close > 0 and price > 0:
                pct_change = ((price - prev_close) / prev_close) * 100

                stock_data = {
                    "ticker": info.get("ticker", ticker.replace(".JK", "")),
                    "full_ticker": ticker,
                    "name": info.get("name", "N/A"),
                    "price": price,
                    "previous_close": prev_close,
                    "change_pct": pct_change,
                    "volume": info.get("volume", 0),
                }

                if pct_change > 0:
                    gainers.append(stock_data)
                elif pct_change < 0:
                    losers.append(stock_data)

        gainers.sort(key=lambda x: x["change_pct"], reverse=True)
        losers.sort(key=lambda x: x["change_pct"])

        return {
            "gainers": gainers[:limit],
            "losers": losers[:limit],
            "total_scanned": len(stocks),
        }

    def get_multiple_stocks_parallel(
        self, tickers: List[str], show_progress: bool = True, max_workers: int = 20
    ) -> Dict[str, Dict]:
        """Get data for multiple stocks in parallel with optimized speed"""
        results = {}

        def fetch_ticker(ticker: str) -> tuple:
            return ticker, self.get_stock_info(ticker)

        total = len(tickers)
        completed = 0

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(fetch_ticker, t): t for t in tickers}

            for future in as_completed(futures):
                ticker, data = future.result()
                completed += 1

                if data:
                    results[ticker] = data

                if show_progress and completed % 50 == 0:
                    print(
                        f"\r[*] Fetching: {completed}/{total} stocks ({len(results)} valid)",
                        end="",
                        flush=True,
                    )

        if show_progress:
            print(
                f"\r[OK] Fetched {len(results)}/{total} valid stocks                    "
            )

        return results


# Indonesian Stock Constants
SECTOR_MAPPING = {
    "BBCA.JK": "Finance",
    "BBRI.JK": "Finance",
    "BMRI.JK": "Finance",
    "BNI.JK": "Finance",
    "UNVR.JK": "Consumer",
    "HMSP.JK": "Consumer",
    "GGRM.JK": "Consumer",
    "TLKM.JK": "Infrastructure",
    "EXCL.JK": "Infrastructure",
    "ASII.JK": "Automotive",
    "ANTM.JK": "Mining",
    "PTBA.JK": "Mining",
    "WIKA.JK": "Construction",
    "PTPP.JK": "Construction",
}
