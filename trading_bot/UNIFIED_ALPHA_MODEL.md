# 🏛️ Unified Alpha Scoring Model - Master Signal Filter

## Overview

The **Unified Alpha Scoring Model** is the master signal filter that consolidates all trading metrics into a single, coherent framework. It eliminates the need for multiple competing signal generators and provides a unified decision-making process.

**Total Points Available: 200 (Trend Context 100 + Micro-Execution 100)**

---

## Architecture: Two-Phase Framework

### Phase 1: TREND CONTEXT (100 pts) - Sets the Market Bias
Sets the directional bias and confirms the macro environment is favorable.

| Component | Points | Weight | Purpose |
|-----------|--------|--------|---------|
| **HTF Structure** | 40 | 20% | Daily/4H/1H alignment |
| **Volume CVD** | 30 | 15% | Buy/Sell confirmation |
| **Funding Gravity** | 30 | 15% | 72h funding sentiment |

### Phase 2: MICRO-EXECUTION (100 pts) - Times the Entry
Identifies the precise moment to enter while filtering toxic orderflow.

| Component | Points | Weight | Purpose |
|-----------|--------|--------|---------|
| **Micro-Price** | 40 | 20% | Fair price prediction |
| **VPIN Toxicity** | 30 | 15% | Order flow safety |
| **Leaky Bucket** | 30 | 15% | Momentum exhaustion |

---

## Component Details

### 1️⃣ HTF Structure (40 pts) - 20% Weight

**Metric**: Binary trend alignment across Daily (20), 4H (10), and 1H (10)

**Calculation**:
- Daily: Is price > 200-EMA on daily? +20 if yes, 0 if no
- 4-Hour: Is price > 50-EMA on 4H? +10 if yes, 0 if no
- 1-Hour: Is price > 20-EMA on 1H? +10 if yes, 0 if no
- **Total: 0-40 points**

**Why It Works**:
Ensures your bot isn't "fighting the tide." If Daily and 4H are bearish, the bot refuses aggressive longs even if 1H microstructure is bullish.

**Example**:
```
LONG trade request:
- Daily: Bullish ✓ (+20)
- 4H: Bullish ✓ (+10)
- 1H: Bullish ✓ (+10)
= 40/40 (STRONG BIAS) → Direction favorable
```

---

### 2️⃣ Volume CVD (30 pts) - 15% Weight

**Metric**: Cumulative Volume Delta (sum of aggressive buy vol - aggressive sell vol)

**Calculation**:
```
CVD = Σ(Buy Volume) - Σ(Sell Volume)
Score = +30 if (price_moving_up ∧ cvd_positive) ∨ (price_moving_down ∧ cvd_negative)
Score = 0 if divergence (Bull/Bear Trap detected)
Score = 15 if no data available
```

**Why It Works**:
Confirms the price move is "real." If price is rising but CVD is dropping, it's a **Bearish Divergence** (Bull Trap).

**Example**:
```
LONG signal with rising price:
- CVD is positive: +30 (HIGH CONVICTION)
- CVD is negative: 0 (BEAR TRAP - skip trade)
```

**Divergence Warning**:
```
⚠️ DIVERGENCE DETECTED: Price rising but CVD falling
→ Bull trap. Skip trade or reduce size.
```

---

### 3️⃣ Funding Gravity (30 pts) - 15% Weight

**Metric**: Cumulative funding rate over 72 hours

**Calculation**:
```
Cumulative = Σ(FundingRates_72h)
Average = Cumulative / 72h_periods

If LONG trade:
  Score = +30 if avg_funding < -0.001 (negative = getting paid)
  Score = 0 if avg_funding > +0.001 (positive = paying)
  Score = 15 if neutral (abs < 0.0001)

If SHORT trade:
  Score = +30 if avg_funding > +0.001 (positive = getting paid)
  Score = 0 if avg_funding < -0.001 (negative = paying)
  Score = 15 if neutral (abs < 0.0001)
```

**Why It Works**:
High positive funding acts as "gravity" for longs, making it expensive to stay in the trade. You want to trade in the direction the market is paying for.

**Example**:
```
LONG trade with 72h avg funding = -0.005:
→ Market is paying longs (negative funding)
→ +30 points (DIRECTIONAL ADVANTAGE)

SHORT trade with 72h avg funding = +0.010:
→ Market is paying shorts (positive funding)
→ +30 points (DIRECTIONAL ADVANTAGE)
```

---

### 4️⃣ Micro-Price (40 pts) - 20% Weight

**Metric**: Volume-Weighted Mid-Price

**Formula**:
$$P_{micro} = \frac{P_{ask} \cdot V_{bid} + P_{bid} \cdot V_{ask}}{V_{bid} + V_{ask}}$$

**Calculation**:
```
P_micro = (ask_price * bid_volume + bid_price * ask_volume) / (bid_vol + ask_vol)

Price_delta_pct = (P_micro - mark_price) / mark_price * 100

If direction == LONG:
  Score = +40 if price_delta_pct > +0.05% (micro-price above mark = bullish)
  Score = +20 if abs(price_delta_pct) < 0.05% (neutral)
  Score = +10 if price_delta_pct < -0.05% (opposed)

If direction == SHORT:
  Score = +40 if price_delta_pct < -0.05% (micro-price below mark = bearish)
  Score = +20 if abs(price_delta_pct) < 0.05% (neutral)
  Score = +10 if price_delta_pct > +0.05% (opposed)
```

**Why It Works**:
It's a 1-10 second "lookahead." If the bid side is stacked, P_micro will be higher than the mid-price, indicating an imminent upward tick. Perfect for timing entries.

**Example**:
```
LONG trade with bid_vol = 50 BTC, ask_vol = 10 BTC:
- Large bid stack indicates bullish pressure
- P_micro > mark_price (bullish prediction)
- +40 points (OPTIMAL ENTRY TIMING)
```

---

### 5️⃣ VPIN Toxicity (30 pts) - 15% Weight

**Metric**: Order Flow Imbalance (Probability of Informed Trading)

**Calculation**:
```
VPIN = |Aggressive_Buy_Vol - Aggressive_Sell_Vol| / Total_Volume

If VPIN > 0.6:
  Toxicity = "Critical" if VPIN > 0.8, "High" if VPIN > 0.6
  Score = 0
  Special: Reduce other component scores by 50% (safety multiplier)
  Trend = "deteriorating"

If VPIN 0.4-0.6:
  Toxicity = "Moderate"
  Score = 15
  Trend = "elevated"

If VPIN < 0.4:
  Toxicity = "Low"
  Score = 30
  Trend = "improving"
```

**Why It Works**:
Acts as a **Safety Multiplier**. High toxicity means informed traders are active. When VPIN > 0.6:
- Halve Micro-Price score (from 40 → 20)
- Halve Leaky Bucket score (from 30 → 15)
- This prevents entering toxic orderflow

**Example**:
```
VPIN = 0.75 (HIGH TOXICITY):
- Score = 0
- Reduce Micro-Price: 40 → 20
- Reduce Leaky Bucket: 30 → 15
- Micro-Execution total: 20 + 0 + 15 = 35 (instead of 70)
- Trade becomes WEAK conviction → WAIT instead of TAKE
```

---

### 6️⃣ Leaky Bucket (30 pts) - 15% Weight

**Metric**: Momentum Accumulator with Exponential Decay

**Calculation**:
```
Bucket_level = Current_bucket_value (0-100%)

Saturation levels:
- If bucket > 80%: "Critical" (momentum exhausted)
  Score = 0, Signal = "EXHAUSTION"
- If bucket 60-80%: "High" (overextended)
  Score = 10, Signal = "EXTENDED"
- If bucket 40-60%: "Moderate" (building)
  Score = 20, Signal = "BUILDING"
- If bucket < 40%: "Low" (fresh)
  Score = 30, Signal = "FRESH"

Update rule:
bucket[t] = bucket[t-1] * (1 - decay_rate)^Δt + intensity
decay_rate = 5% per second
intensity = recent_trade_volume_normalized
```

**Why It Works**:
Detects exhaustion. When the bucket overflows (saturation > 80%), the trend is likely over-extended. Use this to:
- **Block entries** into extended moves (score → 0)
- **Trigger exits** on critical saturation

**Example**:
```
Bucket saturation after sustained buying: 85%
- Momentum is exhausted
- Score = 0
- WARNING: "Momentum exhausted. Reversal likely imminent."
- Trade recommendation → AVOID (unless other factors override)
```

---

## Recommendation Logic

The model produces 4 possible recommendations:

| Score Range | Conviction | Recommendation | Action |
|-------------|-----------|-----------------|--------|
| **160-200** | STRONG | TAKE_TRADE | Execute immediately |
| **120-160** | MODERATE | TAKE_TRADE | Execute with normal position sizing |
| **80-120** | WEAK | WAIT | Skip this signal, wait for next |
| **0-80** | VERY WEAK | AVOID | Skip, don't trade |

### Kill Switches (Force AVOID):
1. **VPIN Critical** (>0.8): "Toxic orderflow detected"
2. **Leaky Bucket Critical** (>80%): "Exhaustion imminent"
3. **CVD Divergence + Low Score** (<10): "Bull/Bear trap detected"

---

## Workflow: Filter → Confirm → Execute

```
┌─────────────────────────────────────────┐
│ FILTER: Structure + Funding             │
│ Set bias: "Look for LONGS" or "SHORTS"  │
└────────────────┬────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────┐
│ CONFIRM: CVD + VPIN                     │
│ Check if flow is healthy & non-toxic    │
│ If CVD bearish & VPIN low → HIGH-CONVICTION
└────────────────┬────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────┐
│ EXECUTE: Micro-Price + Leaky Bucket     │
│ Time entry at perfect micro-moment      │
│ Block if bucket exhausted               │
└─────────────────────────────────────────┘
```

---

## Integration in Orchestrator

### Imports
```python
from signals import UnifiedAlphaScorer

# In orchestrator.__init__():
self.unified_alpha = UnifiedAlphaScorer(
    ohlcv_manager,
    orderbook_manager,
    exchange_data_manager,
    trades_manager
)
```

### Usage in Signal Loop
```python
# Calculate unified alpha score
alpha_score = self.unified_alpha.calculate_unified_alpha_score(
    coin=symbol,
    direction=signal['direction']  # 'LONG' or 'SHORT'
)

# Store for audit trail
signal['alpha_score'] = alpha_score['total_score']
signal['alpha_conviction'] = alpha_score['conviction']
signal['alpha_recommendation'] = alpha_score['recommendation']

# Apply recommendation
if alpha_score['recommendation'] == 'AVOID':
    logger.warning(f"Trade REJECTED. Critical conditions detected.")
    continue

if alpha_score['recommendation'] == 'WAIT':
    logger.info(f"Waiting for better conditions.")
    continue

if alpha_score['recommendation'] == 'TAKE_TRADE':
    # Execute trade
    result = await order_manager.execute_trade_batch_order(...)
```

---

## Logging Output Example

```
======================================================================
[UNIFIED ALPHA] Calculating master score for BTC (LONG)
======================================================================

[TREND CONTEXT] Phase 1: Setting Market Bias...
  [1/6] HTF Structure: 40/40 (STRONG BIAS)
        Daily: ✓, 4H: ✓, 1H: ✓
  [2/6] Volume CVD: 30/30 (HIGH_CONVICTION)
        15m slope: 0.0245, 1h slope: 0.0183
  [3/6] Funding Gravity: 30/30 (FAVORABLE)
        72h cumulative: -0.0082
        Direction alignment: DIRECTIONAL ADVANTAGE

[MICRO-EXECUTION] Phase 2: Timing the Entry...
  [4/6] Micro-Price: 40/40 (BULLISH)
        Fair value: $42,125.50 vs mark: $42,120.00
        Imbalance: 2.15x
  [5/6] VPIN Toxicity: 30/30 (LOW)
        VPIN value: 0.28, Trend: improving
  [6/6] Leaky Bucket: 30/30 (FRESH)
        Saturation level: 25.0%
        Momentum signal: FRESH

======================================================================
[FINAL DECISION]
  Total Score: 200.0/200
  Trend Context: 100.0/100
  Micro-Execution: 100.0/100
  Conviction: STRONG
  Recommendation: TAKE_TRADE
  Direction Bias: LONG
======================================================================
```

---

## Configuration Tuning

All thresholds can be tuned in `config.yaml`:

```yaml
alpha_scoring:
  # HTF Structure weights
  daily_weight: 0.50    # Daily EMA period weight
  h4_weight: 0.25
  h1_weight: 0.25
  
  # CVD divergence tolerance
  cvd_divergence_threshold: 0.05  # 5% price/CVD slope difference
  
  # VPIN thresholds
  vpin_high_threshold: 0.60
  vpin_critical_threshold: 0.80
  vpin_reduction_multiplier: 0.50
  
  # Leaky bucket decay
  bucket_decay_rate: 0.05  # 5% per second
  bucket_critical_level: 80  # % saturation
  
  # Score thresholds
  strong_conviction_threshold: 160
  moderate_conviction_threshold: 120
  weak_conviction_threshold: 80
```

---

## Backtesting with Unified Alpha

When backtesting, log all 6 components for analysis:

```python
# After each trade:
logger.info({
    'timestamp': now,
    'coin': symbol,
    'htf_structure': alpha_score['components']['htf_structure']['score'],
    'cvd_volume': alpha_score['components']['cvd_volume']['score'],
    'funding_gravity': alpha_score['components']['funding_gravity']['score'],
    'micro_price': alpha_score['components']['micro_price']['score'],
    'vpin_toxicity': alpha_score['components']['vpin_toxicity']['score'],
    'leaky_bucket': alpha_score['components']['leaky_bucket']['score'],
    'total_score': alpha_score['total_score'],
    'conviction': alpha_score['conviction'],
    'recommendation': alpha_score['recommendation'],
    'actual_outcome': 'WIN' | 'LOSS' | 'BREAK_EVEN'
})
```

This allows you to:
1. Identify which components correlate most with wins
2. Tune weights for maximum win rate
3. Find optimal score thresholds for your trading style

---

## Summary

The **Unified Alpha Scoring Model** is the single source of truth for all trading decisions. It:

✅ **Consolidates** all 6 metrics into one coherent score  
✅ **Eliminates** competing signal generators  
✅ **Filters** toxic orderflow with VPIN safety multiplier  
✅ **Confirms** real moves with CVD divergence detection  
✅ **Times** entries with micro-price lookahead  
✅ **Prevents** exhaustion trades with leaky bucket saturation  
✅ **Provides** audit trail for every decision  

**The model is live and active as the master signal filter. All trading decisions flow through this unified framework.**
