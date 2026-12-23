"""Fetch the public pages behind the owner checks and verify each quote (OWNERCHECKS, 2026-12-23).

Desk unit: public documentation only, no login, no account, no ids, no orders. Raw pages are not kept; the record
is the URL, the UTC fetch time, the HTTP status and the sha256 of the body as fetched
(docs/reviews/owner_checks_20261223/sources.json). Quotes are checked verbatim against the page text after
whitespace and typographic quotes are normalised.

  python scripts/owner_checks_fetch.py fetch [KEY ...]   # fetch pages into the cache (<= 2 requests/s per host)
  python scripts/owner_checks_fetch.py check             # verify every quote against the cached text
"""
import hashlib
import html
import html.parser
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "reviews" / "owner_checks_20261223" / "sources.json"
CACHE = Path("/projects/sandbox/tmp_ownerchecks")
PDF_PY = "/projects/sandbox/venvs/EEAYIELD/bin/python"   # read-only use of a private venv that has pypdf
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")

SOURCES = {
    # Kraken: access, leverage, fees, Earn, collateral, transfers
    "k_regulated": "https://support.kraken.com/articles/where-is-kraken-licensed-or-regulated",
    "k_eea_blog": "https://blog.kraken.com/product/kraken-derivatives/now-available-in-the-eea",
    "k_deriv_offer_eea": "https://support.kraken.com/articles/derivatives-offerings-for-eea-clients",
    "k_changes_eea": "https://support.kraken.com/articles/overview-of-changes-for-eea-clients",
    "k_unlock_eea": "https://support.kraken.com/articles/unlock-derivatives-eea",
    "k_eligibility_eea": "https://support.kraken.com/articles/derivatives-eligibility-requirements-eea",
    "k_exec_policy_pdf": "https://assets-cms.kraken.com/files/51n36hrp/facade/c86e7deafbed5d4b179ea73d093fab83a35714b6.pdf",
    "k_portfolio_eea": "https://support.kraken.com/articles/portfolio-management-eea",
    "k_specs_eea": "https://support.kraken.com/articles/perpetual-contract-specifications-for-clients-in-the-eea",
    "k_fees_deriv_eea": "https://support.kraken.com/articles/fees-for-derivatives-trading-eea",
    "k_futures_app_eea": "https://support.kraken.com/articles/futures-on-the-kraken-app-eea",
    "k_fee_waiver_terms": "https://www.kraken.com/legal/eea-futures-fee-waiver-promotion-terms",
    "k_futures_rewards": "https://support.kraken.com/articles/futures-rewards-on-kraken",
    "k_auto_earn": "https://support.kraken.com/hc/en-us/articles/overview-of-rewards-on-kraken",
    "k_opt_in": "https://support.kraken.com/articles/360044886311-overview-of-opt-in-rewards-on-kraken",
    "k_oir_europe_blog": "https://blog.kraken.com/product/fixed-rate-rewards/oir-is-live-in-europe",
    "k_wallets": "https://support.kraken.com/articles/understanding-wallets-kraken-pro",
    "k_unified_faq": "https://support.kraken.com/articles/unified-wallet-faq",
    "k_mc_fees": "https://support.kraken.com/hc/en-us/articles/4844392809620-Fees-for-Multi-Collateral-Futures",
    "k_collateral_eea": "https://support.kraken.com/articles/collateral-currencies-eea",
    "k_stablecoin_fx_fees": "https://support.kraken.com/articles/360039299431-how-do-stablecoin-fx-fees-work-",
    "k_maker_taker": "https://support.kraken.com/articles/360000526126",
    "k_pro_fees": "https://www.kraken.com/pro/fees",
    "k_withdraw_fees": "https://support.kraken.com/articles/360000767986-cryptocurrency-withdrawal-fees-and-minimums",
    "k_deposit_fees": "https://support.kraken.com/articles/360001388206-cryptocurrency-deposit-fees-and-minimums",
    "k_geo_restrictions": "https://support.kraken.com/articles/360001368823",
    "k_futures_feeschedules": "https://futures.kraken.com/derivatives/api/v3/feeschedules",
    "k_eea_terms": "https://www.kraken.com/legal/eea-terms",
    # AMF retail leverage rule for crypto perpetuals
    "amf_decision": ("https://www.amf-france.org/sites/institutionnel/files/private/2026-12/"
                     "AMF%E2%80%99s%20decision%20of%201%20August%202019,%20amended%20on%2019%20November%202026.pdf"),
    # Hyperliquid
    "hl_pm": "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/portfolio-margin",
    "hl_pm_faq": "https://hyperliquid.gitbook.io/hyperliquid-docs/support/faq/portfolio-margin.md",
    "hl_protocol_vaults": "https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/protocol-vaults",
    "hl_vault_depositors": "https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/for-vault-depositors",
    "hl_terms": "https://app.hyperliquid.xyz/terms",
    "hl_exchange_endpoint": "https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/exchange-endpoint",
    "hl_bridge": "https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/bridge",
    "hl_deposit": "https://hyperliquid.gitbook.io/hyperliquid-docs/onboarding/how-to-start-trading",
    # Lighter
    "lt_terms": "https://lighter.xyz/terms",
    "lt_lit_utility": "https://docs.lighter.xyz/about-lighter/lit-utility",
    # Orderly (WOOFi Pro front end) and Extended
    "or_restricted_api": "https://api-evm.orderly.org/v1/restricted_areas",
    "or_woofi_terms": "https://learn.woo.org/legal/terms-of-use",
    "ex_docs": "https://docs.extended.exchange/",
    "ex_restricted": "https://docs.extended.exchange/legal/restricted-countries",
    "ex_terms": "https://docs.extended.exchange/legal/terms-of-use",
    "ex_interface_tou": "https://docs.extended.exchange/legal/terms-of-use/interface-terms-of-use",
    # French tax: BOFiP, impots.gouv, service-public
    "t_pvbmc30": "https://bofip.impots.gouv.fr/bofip/11966-PGP.html",
    "t_pvbmc30_10": "https://bofip.impots.gouv.fr/bofip/11967-PGP.html",
    "t_pvbmi70": "https://bofip.impots.gouv.fr/bofip/10432-PGP.html",
    "t_pvbmi70_10": "https://bofip.impots.gouv.fr/bofip/9589-PGP.html",
    "t_pvbmi70_20": "https://bofip.impots.gouv.fr/bofip/9588-PGP.html",
    "t_actu_bnc_2023": "https://bofip.impots.gouv.fr/bofip/13985-PGP.html/ACTU-2023-00099",
    "t_impots_crypto": ("https://www.impots.gouv.fr/particulier/questions/"
                        "comment-declarer-les-plus-ou-moins-values-sur-cessions-dactifs-numeriques"),
    "t_impots_3916bis": ("https://www.impots.gouv.fr/actualite/"
                         "modalites-de-declaration-des-comptes-dactifs-numeriques-detenus-letranger"),
    "t_sp_foreign_accounts": "https://www.service-public.gouv.fr/particuliers/vosdroits/R40394",
    "t_form_2086": "https://www.impots.gouv.fr/sites/default/files/formulaires/2086/2026/2086_5515.pdf",
    # Regulated savings (rules only; the owner's room is in his bank)
    "sp_livret_a": "https://www.service-public.gouv.fr/particuliers/vosdroits/F2365",
    "sp_ldds": "https://www.service-public.gouv.fr/particuliers/vosdroits/F2368",
    "sp_lep": "https://www.service-public.gouv.fr/particuliers/vosdroits/F2367",
}

QUOTES = {   # key -> quotes of 25 words or fewer, checked verbatim by `check`
    "k_regulated": [
        "Payward Europe Digital Solutions (CY) Limited is regulated by CYSEC as an Investment Firm (MiFID) with licence number 342/17",
        "Last updated: December 1, 2026",
        "USDE, USDGO, USDPT, USDS, USDSUI, USDT, USTABLES",
        "USDG Rewards is not available to clients residing in the EEA.",
        "Opt-in Rewards (OIR) in the EEA is only available for Bitcoin.",
    ],
    "k_eea_blog": [
        "Unified Wallet is now available to EEA clients on Kraken Pro",
        "Enabling Unified Wallet brings your spot, margin, Earn, and futures balances together into one smart, flexible wallet.",
        "More than 40 cryptocurrencies, along with USD, EUR, and XAU, can serve as collateral.",
        "financial instruments are provided by PEDSL-CY, your MiFID broker.",
    ],
    "k_changes_eea": [
        "Last updated: December 14, 2026",
        "new Futures clients residing within the EEA will need to complete a brief questionnaire to assess their suitability for trading these financial instruments.",
        "you will be required to provide your Tax Identification Number (TIN) to comply with EEA regulatory standards.",
    ],
    "k_unlock_eea": [
        "If you select any MiFID II licensed products, you will be prompted to complete the appropriateness questionnaire and provide your TIN.",
    ],
    "k_eligibility_eea": [
        "An account must fulfill both the verification and geographic requirements to unlock Kraken Derivatives.",
        "Personal clients: Fully verified",
    ],
    "k_exec_policy_pdf": [
        "For futures on crypto assets, PEDSL will route orders received by clients for execution on the Multilateral Trading Facility",
        "operated by Crypto Facilities Ltd in the UK and supervised by the Financial Conduct Authority",
    ],
    "k_portfolio_eea": [
        "Last updated: December 18, 2026",
        "The initial margin required to open a position starts from 10%, which represents a maximum leverage level of 10x.",
    ],
    "k_futures_app_eea": [
        "App only: This article is for clients residing in the European Economic Area (EEA).",
        "Kraken's futures let you trade with up to 10x leverage-depending on the asset",
        "Entry: 0.25% fee applied to $1,000 = $2.50",
        "Besides funding rates, no other fees apply.",
    ],
    "k_fees_deriv_eea": [
        "Fees for Derivatives trading for EEA clients Last updated: December 18, 2026",
        "Crypto and FX contracts will remain on the main fee schedule.",
        "Unrealized losses uncovered by USD or equivalent stablecoins are charged hourly.",
        "navigating to the \"History\" tab at the top panel of the trading platform and then clicking on 'Derivatives ledger'.",
    ],
    "k_pro_fees": [
        "Tier 1 ($0+ spot or $0+ fut.) Maker Taker Spot 0.40% 0.80% Futures 0.02% 0.05%",
        "Symmetric maker and taker fees for FX, stablecoin-base and pegged-token pairs on Kraken Pro, by 30-day spot crypto trading volume tier.",
        "1 $0+ 0.20% 0.20% USDT/USD",
    ],
    "k_stablecoin_fx_fees": [
        "How do stablecoin/FX fees work? Last updated: December 15, 2026",
        "If the stablecoin is the base currency (e.g. USDT /USD): • The stablecoin fee schedule applies.",
    ],
    "k_futures_feeschedules": [
        "\"name\": \"Consumer MTF Linear Fees\", \"tiers\": [{\"makerFee\": 0.25, \"takerFee\": 0.25, \"usdVolume\": 0.0}]",
        "\"name\": \"Consumer Linear Fees\", \"tiers\": [{\"makerFee\": 0.25, \"takerFee\": 0.25, \"usdVolume\": 0.0}]",
    ],
    "k_fee_waiver_terms": [
        "ends on July 19, 2026",
        "create a new Kraken account during the Promotion Period",
        "have no prior or existing Kraken account at the time of registration",
    ],
    "k_futures_rewards": [
        "Futures Rewards are not available for clients located in the United States, United Kingdom, Australia, Canada, and the EEA.",
    ],
    "k_auto_earn": [
        "Overview of Auto Earn on Kraken Last updated: November 10, 2026",
        "Assets enabled in Auto Earn are still available to trade (including spot and margin trades on Kraken Pro) or withdraw at any time.",
        "Rewards accrue daily and are paid out to your balance on a weekly basis.",
    ],
    "k_opt_in": [
        "Last updated: December 16, 2026",
        "Opt-In Rewards gives you the option to earn rewards on available and idle account balances you otherwise maintain in your Kraken trading account.",
        "Opt-In Rewards of BTC, USDG, USDC and USDT can also impact your equity for margin trading",
        "while opted In, will be removed from your trading and equity balances.",
    ],
    "k_oir_europe_blog": [
        "Until now, Opt-In Rewards in Europe was a Bitcoin-only club. Now USDC, USDG and EURC are in.",
        "Auto Earn 4.25% 4.50% 1.90%",
        "Stablecoins are utilised by PTL as soon as they are contributed.",
        "Once utilised, your assets will no longer be held under regulated custody by Payward Europe Solutions Limited in the EEA.",
        "Every euro converts to one EURC with no fees, and every dollar converts to one USDC or USDG the same way",
    ],
    "k_wallets": [
        "Auto Earn funds remain in the Main wallet.",
        "If you have chosen Unified Wallet, your Multi-M balances will be moved to your Main wallet",
    ],
    "k_unified_faq": [
        "Unified Wallet FAQ Last updated: December 11, 2026",
        "Typical Rate: 0.01% per hour (~87.6% APR if sustained)",
        "USDC: 1-2% haircut",
    ],
    "k_mc_fees": [
        "Non-USD backed losses will incur a charge at a rate starting at 0.0025% per hour",
        "Charges can be avoided by ensuring the account is sufficiently collateralized with USD, USDC, USDG, and/or USDT",
    ],
    "k_collateral_eea": [
        "Last updated: October 30, 2026",
        "Euro EUR 0% 0.0%",
        "USDC USDC 0.50% 0.0%",
    ],
    "k_withdraw_fees": [
        "Some currencies listed below are not available in specific countries",
        "USDC (Arbitrum One (USDC)) * 1 USDC 4 USDC",
        "USDC (Base) 1 USDC 2.5 USDC",
    ],
    "amf_decision": [
        "10% of the notional value of the PCCA for those traded on a PCCA trading platform, or 50% of the notional value for other PCCA",
        "'PCCA trading platform' means a trading platform in the European Union or a trading platform in a third country that offers PCCAs for trading,",
        "subject to a regulatory framework for investor protection and a cooperation agreement",
    ],
    "hl_pm": [
        "Portfolio margin users pay interest on borrowed assets and earn interest on idle assets according to the same rate.",
        "Master account >$5M in weighted volume or account value >$10k",
    ],
    "hl_pm_faq": [
        "Under PM, any idle USDC balance is automatically supplied to earn yield.",
        "Account must have no open positions, open orders, or active TWAP orders before enabling",
        "Interest accrues continuously and is shown on the interest tab every hour.",
    ],
    "hl_protocol_vaults": [
        "The community can provide liquidity for the vault and share its pnl.",
        "The deposit lock-up period is 4 days.",
    ],
    "hl_vault_depositors": [
        "HLP has a lock-up period of 4 days.",
    ],
    "hl_exchange_endpoint": [
        "There is a $1 fee for withdrawing at the time of this writing and withdrawals take approximately 5 minutes to finalize.",
        "\"destination\": address in 42-character hexadecimal format",
    ],
    "hl_deposit": [
        "You can send USDC on Arbitrum/Ethereum/Base/Polygon to the deposit address shown (or scan the QR code) from a centralized exchange or another defi wallet.",
    ],
    "lt_terms": [
        "Last updated December 21, 2026",
        "located in, a resident of, or organized in the United States, Canada, the UK, China, North Korea, Russia, Ukraine, Cuba, Iran, Venezuela, Syria, Turkey",
    ],
    "lt_lit_utility": [
        "the Lighter Liquidity Pool (LLP) is now exclusively accessible to LIT stakers.",
        "For every 1 LIT staked, participants may deposit up to 10 USDC into the LLP.",
        "Unstaking is subject to a 3-day lockup period.",
    ],
    "or_restricted_api": [
        "\"invalid_web_country\": \"Afghanistan, American Samoa, Bahamas, Canada, Cuba, Democratic Republic of the Congo, Guam, Iran, Libya, Mali, Myanmar, North Korea",
    ],
    "or_woofi_terms": [
        "Terms of Use updated on Nov 12, 2026",
        "Iran North Korea Cuba Syria Crimea and Sevastopol Afghanistan Libya Mali South Sudan Sudan Donetsk Luhansk US and its territories China",
    ],
    "ex_restricted": [
        "Extended Interface (Perpetual Contracts), provided by X10 Ltd: see Terms of Use.",
    ],
    "ex_interface_tou": [
        "Interface Terms of Use Last updated on 30 October 2026",
        "Afghanistan, Canada, China (Hong Kong), Cuba, Iran, Iraq, Myanmar, Yemen, North Korea, Russia, Syria, Seychelles",
        "Panama, the United Kingdom and the United States of America",
        "any other individual or entity whose access to or use of the Extended Protocol, website, API, and services would be contrary to any applicable law",
    ],
    "t_pvbmc30": [
        "relèvent du régime d'imposition des plus-values des particuliers prévu à l'article 150 VH bis du code général des impôts lorsqu'elles sont réalisées à titre occasionnel",
    ],
    "t_pvbmc30_10": [
        "les plus-values imposables sont celles qui proviennent de la cession à titre onéreux d'actifs numériques ou de droits relatifs à ces biens.",
        "à l'exclusion de ceux répondant aux caractéristiques des instruments financiers mentionnés à l'article L. 211-1 du CoMoFi",
    ],
    "t_pvbmi70_10": [
        "vise l'ensemble des instruments financiers à terme tels que définis par le code monétaire et financier (CoMoFi).",
        "des contrats financiers avec paiement d'un différentiel",
        "les profits retirés d'opérations réalisées à titre habituel qui sont soumis aux régimes d'imposition définis au BOI-BNC-SECT-50-20",
        "quelle que soit la localisation de l'opération",
    ],
    "t_pvbmi70_20": [
        "Le profit (ou la perte) est égal, pour chaque contrat, à la différence entre les sommes reçues et les sommes versées",
        "ces pertes s'imputent sur les profits et plus-values de même nature réalisées au cours de la même année ou des dix années suivantes.",
        "ne peuvent en aucun cas être imputées sur le revenu global.",
        "soumis à l'impôt sur le revenu à un taux forfaitaire en application du 1 de l'article 200 A du CGI",
        "sont tenus de produire une déclaration des plus ou moins-values n° 2074",
        "le profit est imposé au taux forfaitaire de 50 %",
    ],
    "t_actu_bnc_2023": [
        "dans des conditions analogues à celles qui caractérisent une activité professionnelle",
        "ce régime subsidiaire n'a vocation à s'appliquer que dans des cas d'espèce exceptionnels.",
    ],
    "t_impots_crypto": [
        "Publié le 16/06/2023, modifié le 17/07/2026",
        "imposées au prélèvement forfaitaire unique (PFU) de 31,4 % (12,8 % d'impôt + 18,6 % de prélèvements sociaux), quel que soit le nombre de transactions",
        "Cela concerne notamment les investisseurs réalisant des opérations nombreuses et sophistiquées sur cryptomonnaies tout au long de l'année",
        "elle n'est pas imputable sur les plus-values de cession d'autres biens et elle ne se reporte pas sur les années suivantes",
        "Indiquez le total de la plus-value ou de la moins-value de l'année dans la déclaration annexe n° 2086",
        "Toute personne physique détentrice d'un compte d'actifs numériques sur une plateforme située à l'étranger doit le déclarer.",
        "n'excède pas 305 € au cours de l'année d'imposition.",
    ],
    "t_impots_3916bis": [
        "les références des comptes d'actifs numériques qu'ils détiennent à l'étranger",
    ],
    "t_sp_foreign_accounts": [
        "La déclaration doit être faite en même temps que la déclaration de revenus ou de résultats.",
    ],
    "t_form_2086": [
        "Déclaration des plus ou moins-values réalisées en 2025 suite à des cessions d'actifs numériques et droits assimilés",
    ],
    "sp_livret_a": [
        "Le montant maximum d'épargne inscrit sur le livret A est de 22 950 €",
    ],
    "sp_ldds": [
        "Le plafond du LDDS est de 12 000 €",
    ],
    "sp_lep": [
        "Le plafond des versements sur le LEP est fixé à 10 000 €",
        "Nombre de parts de quotient familial Plafond de RFR 1 23 028 €",
    ],
}


class _Text(html.parser.HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "head"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag in ("p", "br", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "div", "section"):
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def norm(s):
    """Whitespace, non-breaking spaces and typographic quotes normalised, so a quote matches the page text."""
    s = html.unescape(s)
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u00a0", " "),
                 ("\u202f", " "), ("\u2009", " "), ("\u2013", "-"), ("\u2014", "-"), ("\u00ab", '"'),
                 ("\u00bb", '"'), ("\u2011", "-"), ("\ufb01", "fi"), ("\ufb02", "fl")):
        s = s.replace(a, b)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r" ([,.;:)])", r"\1", s)            # extraction artefact: "spot , margin" -> "spot, margin"
    s = re.sub(r"\b([lLdDnNsS])' ", r"\1'", s)      # "l' article" -> "l'article" (French links split by tags)
    return s.strip()


def to_text(body, ctype):
    if body[:5] == b"%PDF-":
        r = subprocess.run([PDF_PY, "-c", "import sys,pypdf,io;r=pypdf.PdfReader(io.BytesIO(sys.stdin.buffer.read()));"
                            "print('\\n'.join((p.extract_text() or '') for p in r.pages))"],
                           input=body, capture_output=True, timeout=300)
        return norm(r.stdout.decode("utf-8", "replace"))
    text = body.decode("utf-8", "replace")
    if "json" in ctype or text.lstrip()[:1] in "[{":
        try:
            return norm(json.dumps(json.loads(text), ensure_ascii=False))
        except ValueError:
            pass
    p = _Text()
    p.feed(text)
    return norm(" ".join(p.parts))


def fetch(keys):
    CACHE.mkdir(parents=True, exist_ok=True)
    rec = json.loads(OUT.read_text()) if OUT.exists() else {"pages": {}}
    last = {}
    for k in keys:
        url = SOURCES[k]
        host = url.split("/")[2]
        wait = 0.6 - (time.time() - last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        raw = CACHE / f"{k}.raw"
        t = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        r = subprocess.run(["curl", "-sL", "--compressed", "--max-time", "40", "-A", UA,
                            "-H", "Accept-Language: en-GB,en;q=0.9,fr;q=0.8", "-o", str(raw),
                            "-w", "%{http_code}\t%{content_type}\t%{url_effective}", url],
                           capture_output=True, text=True, timeout=60)
        last[host] = time.time()
        code, ctype, final = (r.stdout.split("\t", 2) + ["", ""])[:3]
        body = raw.read_bytes() if raw.exists() else b""
        (CACHE / f"{k}.txt").write_text(to_text(body, ctype) if body else "")
        rec["pages"][k] = {"url": url, "final_url": final, "fetched_utc": t, "http_status": int(code or 0),
                           "content_type": ctype, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
        print(k, code, len(body), ctype[:30])
    rec["generated_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rec["note"] = ("OWNERCHECKS desk unit: public pages read live without login; raw bodies not kept (sha256 of "
                   "the body as fetched). Quotes are checked verbatim against the extracted text.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")


def check():
    rec = json.loads(OUT.read_text())
    bad = 0
    for k, quotes in QUOTES.items():
        text = (CACHE / f"{k}.txt").read_text() if (CACHE / f"{k}.txt").exists() else ""
        page = rec["pages"][k]
        page["quotes"] = []
        for q in quotes:
            ok = norm(q) in text
            words = len(q.split())
            page["quotes"].append({"quote": q, "found_verbatim": ok, "words": words})
            if not ok or words > 25:
                bad += 1
                print("MISSING" if not ok else "TOO LONG", k, q[:80])
    OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    print(f"{sum(len(v) for v in QUOTES.values())} quotes, {bad} problems")
    return bad


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "fetch":
        fetch(sys.argv[2:] or list(SOURCES))
    else:
        sys.exit(1 if check() else 0)
