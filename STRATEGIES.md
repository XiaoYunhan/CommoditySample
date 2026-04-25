# Corn, Rice, and Palm Oil Fundamental Trading Strategy Plan

Research date: 2026-04-24  
Trading scope: spot, forwards, and futures only  
Products: corn/maize, rice, crude palm oil and palm oil complex  
Primary objective: build a clean fundamental strategy portfolio that can be converted into timestamp-safe data pipelines and backtests.

This file consolidates the two original root research notes and adds higher-priority current sources, data engineering rules, and a first strategy portfolio. It is not investment advice.

## 1. Data Sources

### 1.1 Source Priority

Use sources in this order. Do not add generic home pages unless they contain data, release calendars, official reports, or reproducible methodology.

| Rank | Source type | Reliability | Trading importance | Use in system |
|---:|---|---|---|---|
| 1 | Exchange and official price/position data | Highest for traded instruments | Highest | Futures prices, contract specs, volume, open interest, position risk |
| 2 | Official government/intergovernmental balance sheets | Highest for fundamentals | Highest | Production, ending stocks, exports, imports, stock-to-use, release events |
| 3 | Official weather/climate and crop monitoring | High | High | Weather regime, crop-stage stress, flood/drought signals |
| 4 | Official or quasi-official industry statistics | High when methodology is stable | High for palm oil and rice | MPOB, FAO rice prices, AMIS, crop monitors |
| 5 | Market surveys and reputable press | Medium | High around events | Consensus, policy shocks, trade flow color |
| 6 | Academic papers and working papers | Medium to high for methods | Medium | Feature engineering, forecasting benchmarks, model risk warnings |
| 7 | Bank/consulting/private reports | Medium | Medium | Narrative and scenario design only unless data is reproducible |

### 1.2 Tradable Instruments and Market Data

| Product | Primary futures | Contract notes | Data priority |
|---|---|---|---|
| Corn | CBOT Corn Futures (ZC) | CME describes corn futures as one of the most liquid grain contracts; use actual contract-level data for spreads and roll analysis. | CME settlement/volume/OI, CFTC COT, local cash basis, export FOB prices |
| Rice | CBOT Rough Rice Futures (ZR) | Lower liquidity than corn; strategy capacity and slippage must be conservative. | CME ZR data, U.S. cash rice, FAO export prices, Thai/Vietnam/India/Pakistan FOB |
| Palm oil | Bursa Malaysia FCPO | Contract size is 25 metric tons; listed in MYR; spot month, next 11 months, then alternates up to 36 months. | Bursa FCPO, MPOB, CPO FOB, USD/MYR, soybean oil, gasoil/crude |

Key links:

- CME Corn Futures: https://www.cmegroup.com/markets/agriculture/grains/corn.contractSpecs.html
- CME Rough Rice Futures: https://www.cmegroup.com/markets/agriculture/grains/rough-rice.contractSpecs.html
- Bursa FCPO: https://www.bursamalaysia.com/trade/our_products_services/derivatives/commodity_derivatives/crude_palm_oil_futures
- CFTC historical COT files: https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm

### 1.3 Official Balance Sheet and Report Sources

| Priority | Source | Products | Frequency | Why it matters | Link |
|---:|---|---|---|---|---|
| 1 | USDA WASDE | Corn, rice, oilseeds/vegetable oils | Monthly, 12:00 ET | Main global and U.S. supply-demand event. USDA publishes 2026 release dates and XML/Excel/Text/PDF. | https://www.usda.gov/about-usda/general-information/staff-offices/office-chief-economist/commodity-markets/wasde-report |
| 1 | Historical WASDE CSV | Corn, rice, oilseeds | Monthly archive from Apr 2010 | Critical because values are preserved as reported at publication time, useful for avoiding revision look-ahead. | https://www.usda.gov/historical-wasde-report-data-3 |
| 1 | USDA FAS PS&D | All three | Monthly/annual | Official historical supply-demand series after revisions; useful for current official history, not event-surprise history. | https://apps.fas.usda.gov/psdonline |
| 1 | USDA FAS Grain: World Markets and Trade | Corn, rice | Monthly | Global trade, major exporters/importers, origin competition. | https://apps.fas.usda.gov/psdonline/circulars/grain.pdf |
| 1 | USDA FAS Oilseeds: World Markets and Trade | Palm oil, soybean oil | Monthly | Palm oil and substitute vegetable oil balance sheet and price context. | https://apps.fas.usda.gov/psdonline/circulars/oilseeds.pdf |
| 1 | USDA FAS World Agricultural Production | Corn, rice, palm-related countries | Monthly | Country production changes and weather explanations. | https://apps.fas.usda.gov/psdonline/circulars/production.pdf |
| 1 | USDA ERS Feed Outlook | Corn | Monthly | U.S. corn stocks, feed/residual, ethanol and price outlook. | https://www.ers.usda.gov/publications/pub-details?pubid=114042 |
| 1 | USDA ERS Rice Outlook | Rice | Monthly | U.S. and global rice balance sheet, prices, exports, stocks. | https://www.ers.usda.gov/publications/pub-details?pubid=114057 |
| 1 | USDA NASS Quick Stats / Crop Progress | Corn, rice | Weekly/seasonal | Acreage, stocks, production, crop progress, condition. API requires key. | https://quickstats.nass.usda.gov/api |
| 1 | USDA FAS GAIN | All three | Irregular/country reports | Country attaché reports for Brazil, Argentina, India, Indonesia, Malaysia, Thailand, Vietnam. | https://www.fas.usda.gov/data/search?reports%5B0%5D=report_type%3A10251 |
| 2 | FAO Cereal Supply and Demand Brief | Corn, rice | Monthly | Global cereal production, utilization, stocks, trade, maize/rice context. | https://www.fao.org/worldfoodsituation/csdb/en |
| 2 | FAO Rice Price Update | Rice | Monthly | Export prices from major origins and FAO All Rice Price Index; 2026 release calendar available. | https://www.fao.org/markets-and-trade/commodities/rice/fao-rice-price-update |
| 2 | AMIS Market Monitor | Maize, rice, soybeans, vegetable oils context | Ten times/year | Cross-agency view of markets, policy, futures, fertilizer and vegetable oils. | https://www.amis-outlook.org/market-monitor |
| 2 | MPOB Monthly Release | Palm oil | Monthly | Malaysia production, exports, imports, closing stocks, prices. Core FCPO event source. | https://bepi.mpob.gov.my/index.php/monthly-release |
| 2 | World Bank Commodity Markets | Energy, fertilizers, ags | Monthly/quarterly | Macro commodity, fertilizer, energy, and price series context. | https://www.worldbank.org/en/research/commodity-markets |

### 1.4 Weather, Crop, and Climate Sources

| Source | Products | Frequency | Trading use | Link |
|---|---|---:|---|---|
| NOAA CPC ENSO Diagnostic Discussion | All three | Monthly | ENSO regime, especially U.S. corn, India/SE Asia rice, and palm oil rainfall risk. April 2026 has Final La Nina Advisory / El Nino Watch. | https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso_advisory/ensodisc.shtml |
| NOAA CPC official ENSO probabilities | All three | Monthly | Numeric regime probabilities. April 2026 shows El Nino odds rising from 61% in May-Jul to above 90% by late 2026 seasons. | https://cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/probabilities.php |
| IRI ENSO forecast | All three | Monthly | Model-based cross-check; useful when CPC and IRI diverge. | https://iri.columbia.edu/our-expertise/climate/forecasts/enso/current/ |
| GEOGLAM Crop Monitor for AMIS | Corn, rice | Monthly | Remote-sensing crop condition and country-level risk flags. | https://www.cropmonitor.org/crop-monitor-for-amis |
| FAO GIEWS Crop Prospects | Corn, rice | Three times/year plus briefs | Weather and food security shocks by country. | https://www.fao.org/giews/reports/crop-prospects/en/ |
| WMO State of the Global Climate 2025 | All three | Annual | Long-run risk context; not a trading signal by itself. | https://wmo.int/publication-series/state-of-global-climate/state-of-global-climate-2025 |

### 1.5 Report Storage and Conversion Policy

- Store official PDFs in the relevant product `reports/` folder only when they are needed for extraction or audit.
- Keep original PDFs unchanged.
- Convert PDFs to text/CSV only when the output will feed a parser or feature table.
- Store converted tables under `data/cleaned/` with `source_url`, `downloaded_at`, `release_ts`, and parser version.
- Do not store generic commentary that cannot be traced to a report date or source URL.

## 2. Current Fundamental Baselines

### 2.1 Cross-Product Baseline

The current market backdrop is not uniformly bullish despite weather risks. FAO's April 2026 Cereal Supply and Demand Brief describes comfortable global cereal supplies: world cereal stocks are forecast at a record 951.5 million tonnes and the world cereal stocks-to-use ratio at 32.2%. It also notes maize trade near 192.9 million tonnes, with Brazil and the United States selling at record pace, while 2026 international rice trade is forecast at 60.0 million tonnes, down from the 2025 record.

AMIS April 2026 adds a macro shock channel: energy and fertilizer uncertainty can move agricultural markets even when grain supplies are comfortable. This matters because corn and palm oil both connect to biofuels, while fertilizer costs affect corn acreage and yields.

World Bank commodity updates should be used as macro context, not direct signals. In April 2026, World Bank reported a sharp March energy index rise and a 26.2% fertilizer increase, while its October 2025 outlook still projected lower global commodity prices into 2026. The strategy implication is to model energy/fertilizer as a conditional risk factor rather than assume a single macro direction.

### 2.2 Corn

Corn has the best combination of data quality, futures liquidity, and strategy depth.

Current baseline:

- U.S. corn balance is loose versus recent tight regimes. ERS January 2026 had U.S. 2025/26 corn ending stocks above 2.2 billion bushels after record production; April 2026 Feed Outlook remains a key monthly update.
- USDA WASDE is the main monthly event and must be timestamped at 12:00 ET release time.
- South America is a major swing factor. Brazil safrinha weather, CONAB/USDA revisions, Argentina production, and export competitiveness can reprice CBOT expectations.
- Weather risk is most tradable in U.S. pollination and Brazil safrinha windows. Weather signals must be filtered by inventory regime and crop stage.

Primary tradable strategy family:

1. WASDE/NASS balance-sheet surprise.
2. Pollination and safrinha weather risk premium.
3. Calendar spread and basis/carry tightness.
4. Export competitiveness versus Brazil/Argentina/Black Sea.

### 2.3 Rice

Rice is fundamentally important but less clean as a futures strategy because CBOT rough rice liquidity is limited and Asian FOB prices often matter more.

Current baseline:

- USDA ERS April 2026 says U.S. all-rice 2025/26 ending stocks rose to 55.3 million cwt, the highest since 1985/86, driven by lower long-grain exports and lower domestic/residual use.
- FAO April 2026 sees world rice production at a record 563.3 million tonnes, with world rice stocks forecast at an all-time high of 219.3 million tonnes.
- IRRI's September 2025 brief argues India's public rice reserves were nearly three times official buffer norms and that the end of export bans had already cut rice prices materially.
- India is again a price-setting origin. Low Indian FOB prices pressure Thai, Vietnamese, and Pakistani offers.

Primary tradable strategy family:

1. India export policy and surplus regime.
2. Thai/Vietnam/India/Pakistan FOB relative value.
3. Import tender shocks from Indonesia, Philippines, and African buyers.
4. Hydrology/monsoon risk, but only when policy buffers and stocks do not neutralize it.

Rice should start as a monitoring and low-frequency strategy set unless reliable executable spot/forward data is available.

### 2.4 Palm Oil

Palm oil has the clearest monthly fundamental event structure through MPOB and a strong policy/biofuel channel through Indonesia.

Current baseline:

- MPOB monthly release is the core FCPO event: production, exports, imports, and closing stocks.
- Indonesia's 2026/27 palm oil production is forecast by USDA Indonesia at 48 million metric tons, up from 46.7 million, but exportable surplus depends on B40/B50 biodiesel policy and levies.
- OCBC's 1H 2026 commodities outlook expects supportive early-2026 demand from India/China restocking and Ramadan/Chinese New Year, with more balanced demand later; it also flags CPO-soybean oil spread and Indonesia's B40-to-B50 path.
- Palm oil weather effects are lagged. Dryness can affect output 3-12 months later; floods affect harvest and logistics more immediately.

Primary tradable strategy family:

1. MPOB inventory surprise and calendar spreads.
2. Indonesia biodiesel mandate/export levy policy.
3. CPO-soybean oil and CPO-gasoil spreads.
4. ENSO/IOD/rainfall lagged production model.

## 3. Reports and Analysis Priority List

### 3.1 Read First: Highest Importance and Reliability

| Priority | Report | Products | Why read first |
|---:|---|---|---|
| 1 | USDA WASDE latest PDF/XML/Excel | Corn, rice, oilseeds | Official monthly balance-sheet event and release timestamp anchor. |
| 2 | Historical WASDE CSV | Corn, rice, oilseeds | Report-as-released values for event studies. |
| 3 | USDA ERS Feed Outlook | Corn | U.S. corn demand/stocks interpretation and monthly tables. |
| 4 | USDA ERS Rice Outlook | Rice | U.S./global rice stocks, exports, prices. |
| 5 | USDA FAS Grain WMT | Corn, rice | Trade flows and origin competition. |
| 6 | USDA FAS Oilseeds WMT | Palm oil | Vegetable oil balances and palm/soy oil substitution. |
| 7 | MPOB Monthly Release | Palm oil | Best monthly fundamental event for FCPO. |
| 8 | FAO Rice Price Update | Rice | Monthly FOB export prices and FARPI. |
| 9 | FAO Cereal Supply and Demand Brief | Corn, rice | Official global supply/trade/stocks cross-check. |
| 10 | NOAA CPC ENSO discussion/probabilities | All three | Weather regime and event calendar. |

### 3.2 Country Reports to Track

| Product | Countries | Reports | Variables |
|---|---|---|---|
| Corn | United States | NASS Crop Progress, Acreage, Grain Stocks; ERS Feed Outlook; Export Sales | Planting, conditions, yield, stocks, feed/residual, ethanol, exports |
| Corn | Brazil | USDA FAS GAIN, CONAB, weather, SECEX exports | Safrinha production, ethanol demand, exports, BRL |
| Corn | Argentina | USDA FAS GAIN, exchange/export policy, weather | Production, export quotas/taxes, crop stress |
| Rice | India | USDA FAS GAIN, MSP/procurement/stocks/export rules, IRRI brief | Export availability, government stocks, policy shocks |
| Rice | Thailand/Vietnam | USDA FAS GAIN, FAO prices, exporter data, hydrology | FOB spreads, crop conditions, export competition |
| Rice | Indonesia/Philippines | USDA FAS GAIN, import tenders, domestic policy | Import demand, tender shocks, policy buffering |
| Palm oil | Malaysia | MPOB, USDA FAS GAIN, weather | Production, stocks, exports, yields, labor/logistics |
| Palm oil | Indonesia | USDA FAS GAIN, biodiesel annual, levy/tax rules, GAPKI | Production, domestic biodiesel, exportable surplus |
| Palm oil | India/China | Import data, landed margins, vegetable oil stocks | Price-sensitive demand and substitution |

### 3.3 Methods Papers Worth Using

Use these for modeling design, not as direct trading recommendations.

| Priority | Paper/report | Main use |
|---:|---|---|
| 1 | Wang & Zhang, 2026, "The Promise of Time-Series Foundation Models for Agricultural Forecasting" | TSFM benchmark. Uses USDA ERS monthly prices from 1997-2025; reports Time-MoE gains including corn improvement versus ERS benchmark. |
| 2 | OECD, 2025, "Biofuels and trade policies to mitigate food price shocks" | Policy shock modeling. Shows biofuel feedstock cuts and trade restrictions can materially affect maize/vegetable oil prices under extreme shocks. |
| 3 | Celik & Celik, 2025, hybrid agricultural commodity forecasting | Baseline set: ARIMA, VAR, LSTM, stochastic simulation. Useful for crisis regime testing. |
| 4 | Wu et al., 2025, interpretable agricultural futures combination forecasting | Feature selection and interpretable ML benchmark for futures. |
| 5 | Theofilou et al., 2025, staple crop ML review | Model selection and literature map for corn/rice crop prices. |
| 6 | Corn-specific Lasso-XGBoost-SHAP papers | Interpretable corn feature design: supply-demand, substitutes, policy. |
| 7 | Rice price ARIMA/Prophet/RF/XGBoost studies | Useful for low-frequency rice spot/FOB forecasting, but must add execution constraints. |
| 8 | Palm oil factor/forecasting reviews and RF/LSTM climate papers | Feature list: soybean oil, rapeseed oil, crude/gasoil, FX, stocks, weather, exports. |

## 4. Fundamental Factor Framework

### 4.1 Balance Sheet Factors

Core variables:

- Planted area and harvested area.
- Yield and production estimates.
- Domestic use, feed/residual, food/industrial, ethanol/biodiesel.
- Exports, imports, export sales, shipments.
- Ending stocks.
- Stocks-to-use ratio.
- Country contribution to global revisions.

Signals:

```text
stocks_to_use = ending_stocks / total_use
inventory_days = ending_stocks / annual_use * 365
revision = current_report_value - previous_report_value
revision_z = revision / rolling_std(revision)
surprise = actual_report_value - market_consensus
surprise_z = surprise / rolling_std(surprise)
```

If consensus is unavailable, use revision surprise as a weaker substitute and label it as such.

### 4.2 Weather and Disaster Factors

Weather is never a universal bullish/bearish signal. It must be mapped to product, region, crop stage, inventory regime, and available forecasts.

Corn:

- U.S. Corn Belt pollination: June-July.
- Brazil safrinha: March-June.
- Argentina critical window: December-February.
- Variables: heat stress, GDD, rainfall anomaly, soil moisture, drought index, crop condition.

Rice:

- India monsoon, Thai/Vietnam offseason crop, Mekong Delta, Indonesia/Philippines hydrology.
- Variables: monsoon cumulative rainfall, flood extent, reservoir levels, typhoon/flood events, government stock buffers.

Palm oil:

- Malaysia/Sumatra/Kalimantan rainfall anomalies.
- Variables: 3/6/9/12-month rainfall, IOD, ENSO, flood disruptions, FFB yield, OER.
- Treat dry-weather impact as lagged; treat floods/logistics as short-term.

Example:

```text
weather_stress =
    0.30 * heat_stress_z
  + 0.30 * soil_moisture_deficit_z
  + 0.20 * rainfall_deficit_z
  + 0.10 * crop_stage_weight
  + 0.10 * tight_inventory_weight
```

### 4.3 Policy Factors

Corn:

- U.S. RFS/RVO, ethanol margins, China import policy, trade disputes, export logistics, fertilizer shocks.

Rice:

- India export bans/taxes/minimum export prices/removals.
- MSP and government procurement.
- Philippines import suspension/tariff changes.
- Indonesia Bulog procurement/import tenders.
- Thailand/Vietnam export policies.

Palm oil:

- Indonesia B40/B50 biodiesel mandate.
- Export levy/export tax/domestic market obligation.
- Malaysia biodiesel mandate.
- India import duties and edible oil stock policy.
- EUDR/sustainability rules as medium-term demand/friction variables.

Policy event schema:

```text
policy_shock =
  +1 for exporter restriction or major importer urgent tender
  -1 for exporter liberalization or importer cancellation
  +1 for biodiesel mandate increase or export levy that reduces exportable surplus
  -1 for mandate delay, subsidy stress, or levy easing
```

### 4.4 Relative Value and Macro Factors

- Corn versus soybeans acreage ratio.
- Corn versus wheat feed substitution.
- U.S. Gulf corn versus Brazil Paranagua FOB, freight and FX adjusted.
- Thai/Vietnam/India/Pakistan rice FOB spreads.
- CPO versus soybean oil/rapeseed oil/sunflower oil.
- POGO spread: palm oil versus gasoil.
- USD/MYR, USD/IDR, USD/BRL, USD/INR.
- Crude oil, gasoil, natural gas, urea, DAP, potash.
- CFTC managed money net positions for crowding risk.

## 5. Strategy Portfolio

### 5.1 Corn Strategies

#### C1. WASDE/NASS Surprise Momentum

Logic:

- Bullish when ending stocks, production, or yield are cut more than expected and exports/feed/ethanol use are raised.
- Bearish when stocks/production/yield rise or export demand weakens.

Signal:

```text
corn_balance_surprise =
  - z(delta_us_ending_stocks)
  - z(delta_global_ending_stocks)
  - z(delta_us_production)
  - z(delta_us_yield)
  + z(delta_exports)
  + z(delta_feed_use)
  + z(delta_ethanol_use)
```

Trade:

- `score > +1`: long nearby or new-crop Dec contract depending on old/new crop driver.
- `score < -1`: short nearby or new-crop Dec.
- Increase weight during crop-year-defining events: Prospective Plantings, Acreage, Grain Stocks, WASDE May-August.
- Reduce weight if managed money is already extremely crowded in the same direction.

Backtest:

- Event windows: `[0,+1]`, `[0,+3]`, `[0,+5]`, `[0,+20]`.
- Use 12:00 ET WASDE release timestamp.
- For NASS reports, use actual release time and next executable bar.

Failure modes:

- No reliable market consensus.
- Pre-positioning before report reverses post-report drift.
- Old-crop and new-crop signals conflict.

#### C2. Pollination and Safrinha Weather Risk Premium

Logic:

- Heat/drought during key crop stages raises weather risk premium, especially when stocks are not loose.

Inputs:

- NOAA/CPC forecasts, actual weather, crop progress, crop condition, soil moisture, weather model dispersion.
- Brazil safrinha rainfall and harvest progress.
- Inventory regime from WASDE/ERS.

Signal:

```text
weather_long_score =
  0.35 * heat_stress_z
+ 0.30 * soil_moisture_deficit_z
+ 0.20 * rainfall_deficit_z
+ 0.10 * crop_condition_decline_z
+ 0.05 * tight_stock_regime
```

Trade:

- High stress and normal/tight stocks: long Dec corn or relevant crop-year contract.
- Forecast turns wet/cool: reduce long or fade weather rally.
- Loose stocks: trade only shorter horizon and smaller size.

Failure modes:

- Forecast revision whipsaw.
- Weather issue outside key region/stage.
- Large stocks suppress sustained response.

#### C3. Calendar Spread, Basis, and Carry

Logic:

- Nearby strength versus deferred contracts usually confirms physical tightness.
- Wider carry usually confirms surplus or storage pressure.

Signal:

```text
curve_tightness =
    z(basis)
  + z(nearby_minus_deferred)
  - z(carry_adjusted_spread)
  - z(stocks_to_use)
```

Trade:

- Tightness rising: long nearby / short deferred.
- Surplus rising: short nearby / long deferred.
- Combine with WASDE and Grain Stocks to avoid curve-only false signals.

Failure modes:

- Delivery mechanics and first-notice constraints.
- Storage rates and financing cost shifts.
- Spread liquidity differs from outright liquidity.

### 5.2 Rice Strategies

#### R1. India Export Policy and Surplus Regime

Logic:

- India is the dominant export swing factor. Export restrictions tighten world availability; liberalization plus surplus stocks depress global prices.

Inputs:

- India export policy, MSP, government stocks, IRRI/USDA FAS reports, FAO Rice Price Update, Indian/Thai/Vietnam/Pakistan FOB.

Signal:

```text
india_export_availability =
    z(india_public_stocks)
  + z(india_production)
  - z(export_restriction_intensity)
  - z(domestic_inflation_pressure)

rice_policy_score =
  +1 if large exporter restricts exports
  -1 if large exporter removes restrictions while stocks are high
  +1 if major importer announces urgent tender
  -1 if major importer suspends imports
```

Trade:

- Export restriction: long FOB-linked exposure or cautious CBOT rough rice long.
- Export liberalization plus high stocks: short rallies or reduce longs.
- Import tender shock: short-term long nearby, fast risk controls.

Failure modes:

- CBOT rough rice disconnects from Asian FOB prices.
- Policy arrives outside trading hours.
- Government actions create price floors/ceilings.

#### R2. Supply Glut Mean-Reversion / Trend Hybrid

Logic:

- In high-stock, high-export-availability regimes, rice rallies often fail.
- However, sharp declines can trigger procurement, farmer pressure, or export restrictions.

Signal:

```text
rice_surplus_score =
    z(global_ending_stocks)
  + z(india_export_availability)
  + z(exporter_stock_build)
  - z(import_tender_intensity)
  - z(weather_damage_score)
```

Trade:

- High surplus score: short rallies in spot/forward/futures subject to liquidity.
- Near policy-sensitive price levels: reduce short exposure.
- New restriction/tender: exit or reverse.

Failure modes:

- Data availability for FOB/forward execution.
- Regional quality/grade differences.
- Policy floors and food inflation response.

#### R3. FOB Origin Relative Value

Logic:

- Thai, Vietnam, India, and Pakistan FOB spreads signal export competitiveness and pressure on benchmarks.
- Implemented proxy variants include the standalone origin-spread strategy and a supply-regime-filtered extension. The filtered extension improved selected fixed-split OOS drawdown but did not beat the standalone origin-spread strategy in anchored walk-forward validation, so it remains an overlay candidate.

Signal:

```text
india_discount = india_5pct_fob - thai_5pct_fob
vietnam_discount = vietnam_5pct_fob - thai_5pct_fob
pakistan_discount = pakistan_5pct_fob - thai_5pct_fob
```

Trade:

- India discount widening: bearish global rice complex.
- Thai premium excessive: short Thai-linked exposure / long cheaper origin exposure if physically executable.
- If only CBOT is tradable, use FOB spread only as directional filter.

Failure modes:

- FOB quotes are indications, not guaranteed tradable levels.
- Freight, grade, payment terms, and buyer restrictions matter.

#### R4. Hydrology and Import Demand

Logic:

- Rice weather shocks matter most when they create import demand or reduce export availability beyond government buffers.

Inputs:

- Monsoon anomalies, flood maps, reservoir levels, USDA FAS country reports, FAO GIEWS, import tender announcements.

Trade:

- Hydrology damage plus importer tender: long regional rice exposure.
- Flood/drought but high government stocks and no tenders: monitor only.

Failure modes:

- Weather damage can be offset by government stocks.
- Importer policy can switch quickly.

### 5.3 Palm Oil Strategies

#### P1. MPOB Inventory Surprise

Logic:

- MPOB production, exports, and closing stocks are the clearest monthly FCPO fundamental event.

Signal:

```text
mpob_surprise_score =
  - z(stock_actual - stock_consensus)
  - z(production_actual - production_consensus)
  + z(export_actual - export_consensus)
```

If consensus is unavailable:

```text
seasonally_adjusted_stock_surprise =
  stock_actual - five_year_seasonal_expected_stock
```

Trade:

- `score > +1`: long FCPO nearby or long M1-M3 spread.
- `score < -1`: short FCPO nearby or short spread.
- Use CPO-soyoil spread as demand filter.

Failure modes:

- Survey consensus unavailable.
- Pre-release shipper estimates already priced in.
- Strong substitute-oil move dominates MPOB.

#### P2. Indonesia Biodiesel and Export Levy Policy

Logic:

- Indonesia B40/B50 absorbs CPO domestically and can reduce exportable surplus. Export levies/taxes affect export incentives and biodiesel subsidy financing.

Signal:

```text
biofuel_policy_score =
  +1 if mandate rises or allocation increases
  +1 if levy/tax reduces export economics while stocks are tight
  -1 if mandate delayed or subsidy funding weakens
  -1 if levy/tax eased while production recovers
```

Trade:

- Mandate/levy bullish and stocks tight: long FCPO or long nearby spreads.
- Mandate delay plus stocks rising: short FCPO.
- High uncertainty: prefer spreads over outright.

Failure modes:

- Policy announcement differs from implementation.
- Subsidy funding constraints.
- Crude/gasoil price changes alter biodiesel economics.

#### P3. CPO-Soybean Oil Relative Value

Logic:

- Palm oil demand is price sensitive. Large palm discount can attract India/China demand; palm premium can push buyers to soybean/sunflower/rapeseed oil.

Signal:

```text
palm_soyoil_discount = cpo_usd_per_ton - soybean_oil_usd_per_ton
discount_z = z(palm_soyoil_discount)
```

Trade:

- Palm very cheap and exports improving: long FCPO.
- Palm expensive and exports weak: short FCPO.
- If soybean oil is not tradable in our account, use only as signal.

Failure modes:

- Currency mismatch and time-zone mismatch.
- Substitute oil supply shocks.
- India import duty changes.

#### P4. ENSO/IOD Lagged Production Model

Logic:

- Palm oil production responds to rainfall and heat with delays. Dryness can lower output months later, while floods can disrupt short-term harvesting and transport.

Model:

```text
production_growth_{t+k} =
  beta_0
+ beta_1 * rainfall_anomaly_t
+ beta_2 * drought_index_t
+ beta_3 * flood_dummy_t
+ beta_4 * enso_probability_t
+ beta_5 * lagged_production_growth_t
+ epsilon
```

Trade:

- Flood disruption: tactical nearby long/spread long.
- Dry-weather lag: medium-term deferred long if stocks are not building.
- Production recovery plus weak exports: short.

Failure modes:

- Biological lag varies by region and estate age.
- MPOB aggregate data can hide regional stress.
- Policy and substitute oils can dominate weather.

## 6. Architecture and Backtest Design

### 6.1 Data Tables

Core tables:

```text
prices(
  trade_ts,
  commodity,
  venue,
  instrument_type,
  contract,
  expiry,
  open,
  high,
  low,
  close,
  volume,
  open_interest,
  currency,
  unit,
  source,
  ingested_at
)

spot_prices(
  price_ts,
  commodity,
  origin,
  grade,
  incoterm,
  price,
  currency,
  unit,
  source,
  ingested_at
)

fundamental_reports(
  release_ts,
  report_name,
  source,
  commodity,
  country,
  marketing_year,
  metric,
  value,
  previous_report_value,
  consensus,
  unit,
  source_url,
  revision_id,
  ingested_at
)

weather_features(
  valid_ts,
  release_ts,
  region,
  commodity,
  variable,
  value,
  anomaly,
  forecast_or_observed,
  model_name,
  source,
  ingested_at
)

policy_events(
  event_ts,
  release_ts,
  country,
  commodity,
  policy_type,
  direction,
  expected_supply_impact,
  expected_demand_impact,
  confidence,
  description,
  source_url,
  ingested_at
)

signals(
  decision_ts,
  commodity,
  strategy_name,
  signal_value,
  target_position,
  confidence,
  explanation,
  model_version
)
```

### 6.2 Timestamp Rules

This project should be strict about timestamps from day one.

- `release_ts` is mandatory for reports and policy events.
- `valid_ts` is mandatory for weather forecasts and observations.
- `decision_ts` must be after all feature `effective_ts`.
- If a report is released during trading hours, the first allowed execution price must be after the release time plus a conservative processing delay.
- Historical WASDE "as released" CSV is preferred for event studies because revised historical PS&D data can create hidden look-ahead.
- Monthly values cannot be used from the first day of the month unless the source was actually released then.
- Weather observations cannot replace historical forecasts in forecast-based strategies.

### 6.3 Feature Pipeline

1. Ingest raw prices and contract metadata.
2. Build contract-level returns and optional continuous futures.
3. Ingest official reports with release timestamps.
4. Parse fundamental values and preserve units.
5. Build revision and consensus surprise variables.
6. Ingest weather observations and forecasts separately.
7. Create crop-stage-specific weather stress.
8. Compute basis, curve, carry, FOB spread, and substitute-oil spreads.
9. Merge features by availability timestamp.
10. Generate labels at multiple horizons.
11. Train baselines and strategy-specific models.
12. Backtest with costs, roll, liquidity, and risk overlays.
13. Write evaluation results to `EVALUATION.md`.

### 6.4 Backtest Methods

Event studies:

- WASDE, NASS, MPOB, policy shocks, ENSO updates.
- Windows: `[-5,+1]`, `[0,+1]`, `[0,+3]`, `[0,+5]`, `[0,+20]`.
- Avoid trading before release unless explicitly modeling pre-event positioning.

Time-series forecasting:

- Naive and seasonal naive.
- ARIMA/SARIMA/ARIMAX.
- VAR/VARX for price/spread/fundamental panels.
- MIDAS for daily futures plus weekly/monthly fundamentals.
- GARCH/EGARCH/GJR-GARCH/HAR-RV for volatility sizing.

Regime models:

- Markov switching: tight/normal/surplus.
- HMM: returns, curve slope, volatility, basis, inventory z-score.
- Kalman/state-space: latent market tightness from noisy fundamentals.

Machine learning:

- Start with XGBoost/LightGBM + SHAP.
- Use LSTM/GRU/TCN only after baseline features are stable.
- Use time-series foundation models as benchmarks, not automatic trading engines.
- Require walk-forward validation and no random shuffle.

### 6.5 Label Design

```text
r_1d  = log(P_{t+1} / P_t)
r_5d  = log(P_{t+5} / P_t)
r_20d = log(P_{t+20} / P_t)
spread_change_5d = spread_{t+5} - spread_t
rv_20d = realized_volatility(t+1, t+20)
```

For event strategies, labels should be measured from the first tradable timestamp after the event, not from the calendar date.

### 6.6 Evaluation Metrics

| Objective | Metrics |
|---|---|
| Forecasting | MAE, RMSE, MAPE, directional accuracy |
| Trading | Annualized Sharpe, Sortino, Calmar, max drawdown |
| Tail risk | VaR, expected shortfall, worst 5 event losses |
| Event strategy | Average event return, hit rate, t-stat, post-event drift |
| Execution | Turnover, slippage-adjusted PnL, capacity, average spread |
| Robustness | Walk-forward stability, parameter sensitivity, regime performance |
| Interpretability | SHAP stability, factor sign consistency, feature drift |

## 7. Implementation Roadmap

### Phase 1: Official Data and Rule Strategies

Build:

- Price ingestion for ZC, ZR, FCPO and selected spot/FOB proxies.
- WASDE, ERS Feed, ERS Rice, FAS Grain/Oilseeds, MPOB, FAO rice price parsers.
- Release calendar with exact timestamps.
- First event-study module.

Strategies:

- Corn C1 WASDE/NASS surprise.
- Corn C2 weather risk premium.
- Palm P1 MPOB inventory surprise.
- Palm P3 CPO-soyoil spread.
- Rice R1 policy shock monitor.

### Phase 2: Weather and Policy Databases

Build:

- Crop calendar and region mapping.
- Weather forecast/observation separation.
- Policy event schema and manual seed dataset.
- FOB origin spread tables.

Strategies:

- Rice R2/R3/R4.
- Palm P2/P4.
- Corn South America export-competition module.

### Phase 3: Statistical and ML Models

Build:

- ARIMAX/VARX/MIDAS baselines.
- Volatility sizing using GARCH/HAR-RV.
- Regime classifier.
- XGBoost/LightGBM + SHAP benchmark.
- TSFM benchmark using monthly prices and selected exogenous-free tasks.

### Phase 4: Portfolio and Execution Layer

Build:

- Product-level risk budgets.
- Event risk caps.
- Cross-product correlation stress.
- Slippage and capacity model.
- Weekly dashboard: prices, curves, stocks, weather, policy, signal, risk.

## 8. First Strategy Implementation Order

Start here:

1. Palm oil P1: MPOB inventory surprise plus CPO-soyoil demand filter.
2. Corn C1: WASDE/NASS balance surprise.
3. Corn C2: pollination weather risk premium.
4. Palm oil P2/P3: Indonesia biodiesel plus CPO-soyoil spread.
5. Rice R1/R3: India policy and FOB origin spread monitor.

Reasoning:

- Palm oil P1 has the cleanest monthly event and structured data.
- Corn has the best futures liquidity and official data depth.
- Rice has strong fundamental logic but weaker executable futures liquidity, so it should begin as monitoring plus low-frequency spot/forward analysis.

## 9. Risk Controls and Common Mistakes

### 9.1 Do Not Do These

- Do not use final weather observations to backtest a forecast strategy.
- Do not join monthly report values by month without release timestamps.
- Do not assume rice futures liquidity resembles corn futures liquidity.
- Do not use revised PS&D data to test historical WASDE surprises.
- Do not trade news sentiment directly without classifying policy direction, affected origin, and expected supply/demand channel.
- Do not apply one crop's weather rule to another crop.
- Do not ignore roll, delivery, financing, storage, FX, or contract multiplier details.

### 9.2 Product-Specific Risks

Corn:

- Weather forecasts can reverse quickly.
- Large stocks can mute bullish weather signals.
- Managed-money crowding can cause squeeze or reversal.

Rice:

- Policy shocks are discontinuous.
- FOB quotes may not be executable.
- Government stocks/procurement can dominate weather.
- CBOT rough rice slippage can erase backtest alpha.

Palm oil:

- Indonesia policy can gap FCPO overnight.
- MPOB data may already be anticipated by shipper estimates.
- FX and time-zone mismatches matter.
- Weather effects are lagged and nonlinear.

## 10. Core References

Official and data-bearing sources:

- USDA WASDE: https://www.usda.gov/about-usda/general-information/staff-offices/office-chief-economist/commodity-markets/wasde-report
- Historical WASDE CSV: https://www.usda.gov/historical-wasde-report-data-3
- USDA FAS PS&D: https://apps.fas.usda.gov/psdonline
- USDA FAS Grain WMT: https://apps.fas.usda.gov/psdonline/circulars/grain.pdf
- USDA FAS Oilseeds WMT: https://apps.fas.usda.gov/psdonline/circulars/oilseeds.pdf
- USDA FAS World Agricultural Production: https://apps.fas.usda.gov/psdonline/circulars/production.pdf
- USDA ERS Feed Outlook: https://www.ers.usda.gov/publications/pub-details?pubid=114042
- USDA ERS Rice Outlook: https://www.ers.usda.gov/publications/pub-details?pubid=114057
- USDA NASS Quick Stats API: https://quickstats.nass.usda.gov/api
- USDA FAS GAIN: https://www.fas.usda.gov/data/search?reports%5B0%5D=report_type%3A10251
- FAO Cereal Supply and Demand Brief: https://www.fao.org/worldfoodsituation/csdb/en
- FAO Rice Price Update: https://www.fao.org/markets-and-trade/commodities/rice/fao-rice-price-update
- AMIS Market Monitor: https://www.amis-outlook.org/market-monitor
- Food Security Portal AMIS April 2026 PDF: https://www.foodsecurityportal.org/sites/default/files/2026-04/AMIS_Market_Monitor_April_2026.pdf
- MPOB Monthly Release: https://bepi.mpob.gov.my/index.php/monthly-release
- NOAA CPC ENSO Discussion: https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso_advisory/ensodisc.shtml
- NOAA CPC ENSO Probabilities: https://cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/probabilities.php
- IRI ENSO Forecast: https://iri.columbia.edu/our-expertise/climate/forecasts/enso/current/
- GEOGLAM Crop Monitor for AMIS: https://www.cropmonitor.org/crop-monitor-for-amis
- World Bank Commodity Markets: https://www.worldbank.org/en/research/commodity-markets
- CFTC COT historical files: https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm

Product and exchange sources:

- CME Corn: https://www.cmegroup.com/markets/agriculture/grains/corn.contractSpecs.html
- CME Rough Rice: https://www.cmegroup.com/markets/agriculture/grains/rough-rice.contractSpecs.html
- Bursa FCPO: https://www.bursamalaysia.com/trade/our_products_services/derivatives/commodity_derivatives/crude_palm_oil_futures

Selected analysis and methodology:

- IRRI, "The Price of Plenty: India's Rice Surplus and Global Market Effects": https://books.irri.org/briefs/irri-global-rice-market-brief-series-issue1-sept-2025.pdf
- OECD, "Biofuels and trade policies to mitigate food price shocks": https://www.oecd.org/en/publications/biofuels-and-trade-policies-to-mitigate-food-price-shocks_40c49187-en.html
- Wang & Zhang, 2026 TSFM agricultural forecasting: https://ideas.repec.org/p/arx/papers/2601.06371.html
- OCBC 1H 2026 Commodities Outlook: https://www.ocbc.com/iwov-resources/sg/ocbc/gbc/pdf/commodities%20research/outlook/2026/1h26%20commodities%20outlook.pdf
- USDA Indonesia Oilseeds and Products Annual 2026 summary: https://usda-indonesia.org/oilseeds-and-products-annual-3/
