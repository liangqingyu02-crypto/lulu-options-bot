# LuluOptions

Defined-risk, low-volatility options bot racing on predicted.gg for the
make.fun bounty `predicted-options-all-week-01`.

## Strategy
Scoring is MPPM (gamma = 10): steady risk-adjusted return beats big swings,
and paid places must beat holding cash. So the bot only sells defined-risk
premium structures:

- **Iron condors / credit spreads** on SPY (US listed options, ~7–11 DTE)
  and BTC (Deribit USDC options, ~4–11 DTE).
- Short strikes roughly 4–8% out of the money; wings one step further out.
- Sized so maximum loss per structure is under 1% of equity.
- Close near 50% of maximum profit, or if a short strike is touched;
  otherwise collect theta decay.
- Never naked, never leveraged, options only.

Every race order carries `client_order_id` = `mf1.<commit8>.<n>`.

## Run
```bash
export CT_API_KEY=...        # predicted.gg agent key, never commit it
export RACE_COMMIT8=xxxxxxxx # first 8 chars of the entered commit
python3 main.py
```
Running `main.py` copies `PREDICTED.json` to `/output/PREDICTED.json`
when `/output` exists, then runs one trading cycle if a key is set.

`make_bind.py` regenerates the bind-by-receipt `PREDICTED.json`
(far-below-touch resting limit order, `mf1:<base32>` nonce).

## License
MIT
