"""Shrink the full-window websocket stream for the 30-day artifact: keep every 15M window from subscription until
HEAD seconds after its open (opening books, H95), all messages of every KXBTC*/KXETH* market (hourly/daily ladders, 15M windows incl. H104, long-dated) and the coin race (H99m),
and messages without a ticker. Level-6 gzip (level 9 took ~40% of the slim time for ~11% smaller files). Usage: python slim_raw.py IN_DIR OUT_DIR [HEAD]"""
import sys, os, re, glob, gzip, json, datetime
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); LADDERS = ("KXBTCD-", "KXBTC-", "KXETHD-", "KXETH-", "KXCRYPTOLEAD15M-", "KXAAAGASD-", "KXTRUEV-", "KXDIESELW-", "KX30YMORTW-", "KXJOBLESSCLAIMS-", "KXEIACRUDEW-", "KXJETFUEL-", "KXAAAGASD", "KXRT-", "KXALBUMSTREAMS-", "KXALBUMEQUIV-", "KXTOPSONG-", "KXBILLBOARDRUNNERUPSONG-", "KXTOPALBUM-", "KXBILLBOARDRUNNERUPALBUM-", "KXARTISTSTREAMSY-", "KXBTCMAXMON-", "KXBTCMINMON-", "KXETHMAXMON-", "KXETHMINMON-", "KXBTCMAXY-", "KXBTCMINY-", "KXETHMAXY-", "KXETHMINY-", "KXBTCY-", "KXETHY-", "KXBTCPRICE-", "KXBTCMAX100-", "KXBTCMAX150-", "KXBTCMAXW-")   # KXBTCPRICE/MAX100/MAX150/MAXW: H146 dump catcher (dated-hit, weekly)   # long-dated crypto one-touch / year-end ladders (H147 static arb, dump catcher)   # KXALBUM*/Billboard/KXARTISTSTREAMSY: H141/H142 music ladders vs kworb   # KXRT: H140 prospective Rotten Tomatoes ladders   # KXAAAGASD: H119 prospective opening-book test   # kept in full
LADDERS += ("KXAAAGASMAXNY-", "KXAAAGASMINTX-", "KXAAPLPRICEFOLD-", "KXAIRFARECPI-", "KXALBUMSALESCARDIB-", "KXALBUMSALESSWIFT-", "KXARCTICICEMIN-", "KXB200MAX-", "KXBRRATECUT-", "KXBWAYATTENDANCEW-", "KXCHISNOWM-", "KXCPI-", "KXCPISHELTER-", "KXCREDEF-", "KXCYCLOCOUNT-", "KXDDCOLDBREW-", "KXDEBTGROWTH-", "KXDEEPSHARE-", "KXECONSTATCPICORE-", "KXFIRSTSNOWCHI-", "KXGOVTCUTS-", "KXH100MON-", "KXH5N1CASES-", "KXHURCTOTMAJ-", "KXIAETHANOL-", "KXIAFARMLAND-", "KXISMPMI-", "KXLAUNCHCOUNTM-", "KXMCMAHONCOUNT-", "KXMEAD-", "KXMIASNOWM-", "KXNERIVISITS-", "KXNEWPOPEROUNDS-", "KXNYNJPORTTEU-", "KXORBOFHARVEST-", "KXPADATACENTERS-", "KXPHLHOME-", "KXRAINDALM-", "KXRAINHOLIDAY-", "KXRAINNAPAM-", "KXRAINSEAM-", "KXRAINTHANKSGIVING-", "KXRIRESPOWER-", "KXRTAVATARFIREANDASH-", "KXRTDOWNTONABBEY-", "KXRTM3GAN2-", "KXRTRETURNTOSILENTHILL-", "KXRTX5090Q-", "KXSDCORNYIELD-", "KXSLCSNOWM-", "KXSNOWTHANKSGIVING-", "KXSPACEXCOUNT-", "KXTORNADO-", "KXTRUFTSA-", "KXUSADATACENTERS-", "KXUSGASCPI-", "KXWALLSTBONUS-", "KXWAYMOCITIES-", "KXWEIGHTDRUGSQ-")   # H151 prospective: long-dated non-crypto ladder series (kalshi-edge H151 series.txt), kept in full
LADDERS += ("KXDPRESPRIMARY-", "KXRPRESPRIMARY-", "KXPRESSTATEPERSON-", "KXGRAMMY-", "KXLINEUP-", "KXCPIYOY-")   # H164 prospective: long-dated liquidity-incentive (LIP) series, kept in full
def auto_series(days=60):
    """Series appended by listing_watch.py ('# auto YYYY-MM-DD' in extra_series.txt): windows kept in full for `days` days."""
    fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), "extra_series.txt"); out = []
    if os.path.exists(fn):
        for ln in open(fn):
            body, _, com = ln.partition("#"); s = body.strip().lstrip("!"); m = re.match(r"\s*auto (\d{4}-\d{2}-\d{2})", com)
            if s and m and (datetime.datetime.now(datetime.timezone.utc).date() - datetime.date.fromisoformat(m.group(1))).days < days: out.append(s)
    return out
LADDERS += ("KXSOLD-", "KXXRPD-", "KXDOGED-")   # H153/H172: SOL/XRP/DOGE daily+hourly ladders, kept in full (altladder-l2 asset)
LADDERS += ("KXBTC", "KXETH")   # every KXBTC*/KXETH* market ws_book subscribes (family_markets: all strikes, whole life; KXBTC15M/KXETH15M every window), in full
H150_PRELISTED = ["KXTON15M", "KXADA15M", "KXBCH15M"]   # pre-listed crypto 15M series (no markets yet): full windows when they list
if len(sys.argv) > 1 and sys.argv[1] == "--auto-regex": print("|".join(H150_PRELISTED + auto_series())); sys.exit(0)   # release-asset step
LADDERS += tuple(s + "-" for s in H150_PRELISTED + auto_series())   # new listings (H150): full windows from day 0
src, dst = sys.argv[1], sys.argv[2]; head = float(sys.argv[3]) if len(sys.argv) > 3 else 180.0
os.makedirs(dst, exist_ok=True); opens = {}; last_seq = {}; gaps = [0]

def open_s(t):
    if t not in opens:
        try: opens[t] = datetime.datetime.strptime(t.split("-")[1], "%y%b%d%H%M").replace(tzinfo=ET).timestamp() - 900
        except Exception: opens[t] = None
    return opens[t]

for fn in sorted(glob.glob(f"{src}/*.jsonl.gz")):
    kept = tot = 0
    with gzip.open(fn, "rt") as fi, gzip.open(f"{dst}/{os.path.basename(fn)}", "wt", compresslevel=6) as fo:
        for ln in fi:
            tot += 1
            si, sq = ln.find('"sid":'), ln.find('"seq":')      # sequence gaps are only detectable on the full stream
            if si >= 0 and sq >= 0:
                try:
                    sid = int(ln[si + 6: ln.find(",", si)].strip("} ")); seq = int(ln[sq + 6: ln.find(",", sq)].strip("} "))
                    if sid in last_seq and seq != last_seq[sid] + 1:
                        gaps[0] += 1; fo.write('{"rx":%s,"m":{"type":"seq_gap","sid":%d,"expected":%d,"got":%d}}\n' % (ln[6:ln.find(",")], sid, last_seq[sid] + 1, seq))
                    last_seq[sid] = seq
                except ValueError: pass
            i = ln.find('"market_ticker":"')
            if i < 0: fo.write(ln); kept += 1; continue
            t = ln[i + 17: ln.find('"', i + 17)]
            if t.startswith(LADDERS): fo.write(ln); kept += 1; continue
            if "15M" in t.split("-")[0]:
                op = open_s(t)
                if op is not None and int(ln[6:ln.find(",")]) / 1e9 <= op + head: fo.write(ln); kept += 1
    print(os.path.basename(fn), tot, "->", kept, "seq gaps so far", gaps[0], flush=True)
