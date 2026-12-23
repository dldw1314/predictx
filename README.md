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
