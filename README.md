# PredictX

[Open PredictX](https://dldw1314.github.io/predictx/) on GenLayer StudioNet. Browse freely. Wallet writes require test network fees. No entry fee, deposits or cash rewards. Picks and addresses are public.

Sports uses official Fantasy Premier League data. Select Sports and Create to load upcoming matches through a read-only simulation of the Sourcecheck discovery contract, with saved fixture suggestions as fallback. Football.py checks the exact match, teams and UTC kickoff at creation and settlement. Yes means home win. Draws and away wins count as No. Voting closes at kickoff. Anyone can request settlement after the feed marks the result final. Rescheduled or mismatched fixtures cannot settle under the original terms. Historical replays are unranked.

Crypto uses BTC/USD candles from Coinbase, Bitstamp and Bitfinex. See PredictX.py for the spread policy. The leaderboard derives ten points per correct pick from the latest 100 markets per contract. Practice mode is local and simulated.

## Evidence

- [Contracts and discovery addresses](network.json)
- [Five additional live football markets](markets.json)
- [Football pre-match votes and completed replay](football.json)
- [BTC deployment and settlement](studio.json)

The real pre-match test was still pending at publication. Only the historical football replay was settled. Test transactions used SDK accounts. Browser checks use a mock wallet.

Run python -m unittest test_predict test_football for offline rules. For rebuilding, use npm install then npm run build. With Python Playwright and Chrome, run python football_ui.py to exercise the public reads locally. The SDK scripts studio.py and football_run.py are testnet write tools for separate fresh environments only. Never delete the archived evidence to rerun them.

## Market lifecycle

Trending shows open voting. Pending holds closed markets until the contract records a winner. Resolved contains confirmed outcomes. Crypto and Sports retain the history. The countdown uses the browser clock. Contract execution enforces the actual deadline.

The settlement workflow checks both contracts at minutes 07, 22, 37 and 52 UTC each hour, subject to GitHub scheduling delays. It runs on main only. It uses a fresh test account and requests StudioNet test funding only when needed. No personal wallet or repository signing secret is used. Run python settle.py for a read-only scan, or python settle.py --submit to send eligible settlement requests with genlayer-py 0.19.0.

BTC waits two candle intervals from voting close. Football preflights the contract against the official final result. Incomplete or changed fixtures remain pending. A missing price consensus is retried in later runs. Manual settlement stays available. The workflow checks transaction execution and reads the market back. It makes at most four attempts per category per run. GitHub Actions availability, test funding, RPCs and data sources can delay settlement.

Run python -m unittest test_predict test_football test_settle and python lifecycle_ui.py for deadline and UI regression checks.
