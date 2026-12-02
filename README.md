# Solana Trailing Stop-Loss Bot (Python, runs on Android Termux)

**Protect any Solana token you hold with a trailing stop.** The stop follows the price *up*, and if the price falls a set % below its highest point, the bot sells automatically into USDC or SOL. Lock in gains on memecoins without watching charts all day. One Python file, best execution via [Jupiter](https://jup.ag), runs on your phone with Termux or on a VPS.

- ✅ Pure Python: **no Rust, no solders, no compiling**
- ✅ Trailing stop that moves up with the price, never down
- ✅ Optional take-profit, partial sells, and "arm only after +X%" mode
- ✅ Waits for on-chain confirmation and prints a Solscan link
- ✅ Paper mode to test risk-free first

## ⚡ Fastest install (one command)

```bash
pip install solana-termux-bots
```

Then run **`sol-trailing-stop`** with the settings shown below. It's also on [PyPI](https://pypi.org/project/solana-termux-bots/).

## 📱 Install from source (Android Termux or any Linux)

```bash
pkg install python git -y        # Termux. On Linux: sudo apt install python3 git
pip install pure25519            # pure-Python signing: no Rust, no compiling
git clone https://github.com/tata870333-sudo/solana-trailing-stop-python
cd solana-trailing-stop-python
```

Get a **free Jupiter API key** at https://portal.jup.ag (needed for quotes).

## ▶️ Run

```bash
read -rsp "Private key (hidden): " SOL_PRIVATE_KEY && export SOL_PRIVATE_KEY   # never type the key into a command
read -rsp "Jupiter API key (hidden): " JUP_API_KEY && export JUP_API_KEY
export TARGET_MINT="DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"   # token you hold (BONK here)
export TRAIL_PCT="10"      # sell if it drops 10% from its highest point
export SELL_TO="USDC"      # or SOL
python3 trailing_stop.py
```

**Try it risk-free first:** add `export DRY_RUN=1` to run in paper mode. The bot tracks real live prices and shows exactly when it *would* sell, but never sends a transaction.

| Setting | Default | Meaning |
|---|---|---|
| `TARGET_MINT` | (required) | Mint address of the token you hold |
| `TRAIL_PCT` | `10` | Sell when the value drops this % below its highest point |
| `SELL_TO` | `USDC` | What to sell into: `USDC` or `SOL` |
| `SELL_PCT` | `100` | % of your balance to sell when triggered (e.g. `50` = half) |
| `TP_PCT` | `0` (off) | Also sell at this % gain from the start |
| `ACTIVATE_PCT` | `0` (off) | Only arm the stop after this % gain, so early dips don't trigger it |
| `POLL_SEC` | `15` | Seconds between price checks |
| `DRY_RUN` | `0` | `1` = paper mode: real prices, no transactions sent |
| `PAPER_USD` | `100` | In paper mode, pretend to hold this many dollars of the token |
| `SOL_RPC_URL` | public mainnet | Use a free Helius/QuickNode URL for reliability |

**Example:** you hold BONK worth $100. It climbs to $130, so the stop is now at $117 (10% below the high). If BONK falls back to $117, the bot sells and you keep the gain. If a sell fails on-chain, it retries on the next check.

Keep it running after you close Termux: `pkg install tmux`, run `tmux`, start the bot, then press `Ctrl+B` then `D`.

## ⚠️ Read before running

- **Use a fresh wallet** with only what you can afford to lose. Your private key stays on your device and is only used to sign locally.
- Trading bots can and do lose money. Memecoins are extremely volatile. This is not financial advice.
- Start small (the defaults are tiny on purpose) and watch it for a day.

## 💸 Fee transparency

Swaps routed through this bot include a **0.50% (50 bps) platform fee** on pairs involving SOL or USDC, collected on-chain by Jupiter. It supports continued development. You can see it in the code (`FEE_BPS`) and in every quote. Nothing else is charged.

## 🔗 More free Solana bots (same setup, all Termux-ready)

| Bot | What it does |
|---|---|
| [solana-auto-dca-python](https://github.com/tata870333-sudo/solana-auto-dca-python) | Buy any token on a schedule (dollar-cost averaging) |
| [solana-copy-trader-python](https://github.com/tata870333-sudo/solana-copy-trader-python) | Mirror a wallet's buys and sells automatically |
| [solana-dip-sniper-python](https://github.com/tata870333-sudo/solana-dip-sniper-python) | Buy dips, auto take-profit |
| [solana-trailing-stop-python](https://github.com/tata870333-sudo/solana-trailing-stop-python) | Trailing stop-loss: lock in gains automatically |
| [solana-whale-watch-python](https://github.com/tata870333-sudo/solana-whale-watch-python) | Whale alerts on your phone + optional auto-buy |
| [solana-rebalancer-python](https://github.com/tata870333-sudo/solana-rebalancer-python) | Keep your wallet at fixed % (e.g. 50% SOL / 50% USDC) |

Prefer tapping to typing? Swap in your browser: **https://web-rosy-five-czezijxz7z.vercel.app**

⭐ **If this saved you time, star the repo** so other Termux traders can find it.
