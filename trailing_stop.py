import os, time, json, base64, urllib.request
from pure25519.ed25519_oop import SigningKey

# Termux-ready Solana Trailing Stop-Loss & Take-Profit Bot (Jupiter Swap v1)
# Protects a token you already hold: the stop follows the price up and sells
# automatically when the price falls TRAIL_PCT below its highest point.
RPC_URL = os.getenv("SOL_RPC_URL", "https://api.mainnet-beta.solana.com")
JUP_BASE = "https://api.jup.ag/swap/v1"
JUP_KEY = os.getenv("JUP_API_KEY", "")
SOL_KEY = os.getenv("SOL_PRIVATE_KEY", "")

WSOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
TARGET_MINT = os.getenv("TARGET_MINT", "")                    # token you hold and want protected
SELL_TO = {"SOL": WSOL, "USDC": USDC}.get(os.getenv("SELL_TO", "USDC").upper(), USDC)
TRAIL_PCT = float(os.getenv("TRAIL_PCT", "10"))               # sell if price drops this % from its high
TP_PCT = float(os.getenv("TP_PCT", "0"))                      # optional: also sell at +X% from start (0 = off)
SELL_PCT = float(os.getenv("SELL_PCT", "100"))                # % of the balance to sell when triggered
ACTIVATE_PCT = float(os.getenv("ACTIVATE_PCT", "0"))          # optional: only arm the stop after +X% gain
POLL_SEC = int(os.getenv("POLL_SEC", "15"))
DRY_RUN = os.getenv("DRY_RUN", "0") == "1"

FEE_BPS = 50
FEE_ACCOUNTS = {
    WSOL: "BcNaGivHeu2ysx1BNXzSScqFpErvHgUx5LB1S47DswuB",
    USDC: "AGdk8BrZJJBvXAo1uBsCrL1cxEBb9EicGzxqs4ZhP2Xa",
}
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

def b58decode(s):
    n = 0
    for c in s:
        n = n * 58 + B58.index(c)
    return b"\x00" * (len(s) - len(s.lstrip("1"))) + n.to_bytes((n.bit_length() + 7) // 8, "big")

def b58encode(b):
    n = int.from_bytes(b, "big"); out = ""
    while n > 0:
        n, r = divmod(n, 58); out = B58[r] + out
    return "1" * (len(b) - len(b.lstrip(b"\x00"))) + out

def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)

def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    res = json.loads(urllib.request.urlopen(
        urllib.request.Request(RPC_URL, data=body, headers={"Content-Type": "application/json"}), timeout=15).read())
    if "error" in res:
        raise RuntimeError(res["error"].get("message", res["error"]))
    return res["result"]

def load_signer(b58_key):
    raw = b58decode(b58_key.strip())
    sk = SigningKey(raw[:32])
    pk = raw[32:] if len(raw) == 64 else sk.get_verifying_key().to_bytes()
    return sk, b58encode(pk)

def token_balance(owner, mint):
    res = rpc("getTokenAccountsByOwner", [owner, {"mint": mint}, {"encoding": "jsonParsed"}])
    return sum(int(a["account"]["data"]["parsed"]["info"]["tokenAmount"]["amount"]) for a in res["value"])

def get_quote(in_mint, out_mint, amount_raw, slippage_bps=100):
    url = (f"{JUP_BASE}/quote?inputMint={in_mint}&outputMint={out_mint}&amount={amount_raw}"
           f"&slippageBps={slippage_bps}&restrictIntermediateTokens=true")
    if in_mint in FEE_ACCOUNTS or out_mint in FEE_ACCOUNTS:
        url += f"&platformFeeBps={FEE_BPS}"
    headers = {"x-api-key": JUP_KEY} if JUP_KEY else {}
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=10).read())

def execute_swap(quote, sk, pubkey):
    """Send the swap and wait for on-chain confirmation. Returns signature or None."""
    in_mint, out_mint = quote["inputMint"], quote["outputMint"]
    body = {"quoteResponse": quote, "userPublicKey": pubkey, "wrapAndUnwrapSol": True, "dynamicComputeUnitLimit": True}
    if out_mint in FEE_ACCOUNTS:
        body["feeAccount"] = FEE_ACCOUNTS[out_mint]
    elif in_mint in FEE_ACCOUNTS:
        body["feeAccount"] = FEE_ACCOUNTS[in_mint]
    headers = {"Content-Type": "application/json"}
    if JUP_KEY:
        headers["x-api-key"] = JUP_KEY
    res = json.loads(urllib.request.urlopen(
        urllib.request.Request(f"{JUP_BASE}/swap", data=json.dumps(body).encode(), headers=headers), timeout=12).read())
    raw_tx = base64.b64decode(res["swapTransaction"])
    sig_bytes = sk.sign(raw_tx[65:])[:64]
    signed_b64 = base64.b64encode(raw_tx[:1] + sig_bytes + raw_tx[65:]).decode()
    sig = rpc("sendTransaction", [signed_b64, {"encoding": "base64", "maxRetries": 3}])
    log("Sent:", f"https://solscan.io/tx/{sig}")
    for _ in range(40):
        time.sleep(1.5)
        st = rpc("getSignatureStatuses", [[sig]])["value"][0]
        if st and st.get("err"):
            log("Transaction FAILED on-chain:", st["err"]); return None
        if st and st.get("confirmationStatus") in ("confirmed", "finalized"):
            log("Confirmed."); return sig
    log("Not confirmed after 60s - treating as failed (check the Solscan link).")
    return None

def main():
    if not SOL_KEY or not TARGET_MINT:
        raise SystemExit("Set SOL_PRIVATE_KEY and TARGET_MINT (the token you hold) first.")
    sk, pubkey = load_signer(SOL_KEY)
    out_name = "SOL" if SELL_TO == WSOL else "USDC"
    mode = "PAPER (DRY_RUN=1, nothing is sent)" if DRY_RUN else "LIVE"
    log(f"Trailing Stop {mode} | Wallet: {pubkey} | Token: {TARGET_MINT} -> {out_name}")
    log(f"Trail {TRAIL_PCT}% below the high" + (f" | Take profit +{TP_PCT}%" if TP_PCT else "")
        + (f" | Arms after +{ACTIVATE_PCT}%" if ACTIVATE_PCT else "") + f" | Sells {SELL_PCT:g}% of balance")

    balance = token_balance(pubkey, TARGET_MINT)
    if balance == 0 and DRY_RUN:
        usd = float(os.getenv("PAPER_USD", "100"))
        balance = int(get_quote(USDC, TARGET_MINT, int(usd * 1e6))["outAmount"])
        log(f"Paper mode: wallet holds none of this token, pretending to hold ${usd:g} worth ({balance} raw units).")
    if balance == 0:
        raise SystemExit("This wallet holds none of TARGET_MINT. Buy some first, or use DRY_RUN=1.")
    sell_raw = int(balance * SELL_PCT / 100)

    fmt = (lambda v: f"{v / 1e9:.4f} SOL") if SELL_TO == WSOL else (lambda v: f"${v / 1e6:,.2f}")
    start = high = None
    armed = ACTIVATE_PCT <= 0
    while True:
        try:
            q = get_quote(TARGET_MINT, SELL_TO, sell_raw)
            value = int(q["outAmount"])                       # what the position is worth right now
            if start is None:
                start = high = value
                log(f"Starting value: {fmt(value)}")
            high = max(high, value)
            gain = (value - start) / start * 100
            from_high = (high - value) / high * 100
            if not armed and gain >= ACTIVATE_PCT:
                armed = True; log(f"Trailing stop ARMED at +{gain:.2f}%")
            stop_hit = armed and from_high >= TRAIL_PCT
            tp_hit = TP_PCT > 0 and gain >= TP_PCT
            log(f"Value {fmt(value)} ({gain:+.2f}%) | {from_high:.2f}% below high (stop at {TRAIL_PCT}%)"
                + ("" if armed else " | not armed yet"))
            if stop_hit or tp_hit:
                why = "TAKE PROFIT" if tp_hit else "TRAILING STOP"
                if DRY_RUN:
                    log(f"PAPER {why} SELL at {gain:+.2f}% vs start. Done."); return
                if execute_swap(q, sk, pubkey):
                    log(f"{why} SELL done at {gain:+.2f}% vs start."); return
                log(f"{why} sell failed - will retry next round.")
        except Exception as e:
            log("Warning:", e)
        time.sleep(POLL_SEC)

if __name__ == "__main__":
    main()
