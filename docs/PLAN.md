# Phase 1 plan — maps and report

Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay · guided by Prof. Pennan Chinnasamy

**Goal:** statewide maps of cropland, net and gross sown area, and irrigated vs rainfed land for Maharashtra, water year 2025–26 (June 2025 – May 2026), with a written analysis report. A dashboard is proposed as Phase 2.

## Methodology

```mermaid
flowchart TD
    subgraph IN["1 · Open data"]
        S2["Sentinel-2 L2A<br/>Earth Search STAC<br/>Jun 2019 – May 2026"]
        CH["CHIRPS v2.0<br/>daily rainfall"]
        WC["ESA WorldCover 10 m"]
        BD["District / taluka<br/>boundaries"]
    end

    subgraph PRE["2 · Preprocessing (lab server, 0.5° tiles)"]
        CM["Cloud mask (SCL 3, 8, 9, 10)<br/>scale + offset"]
        IDX["NDVI · NDWI · OPTRAM STR"]
        MON["Monthly median composites, 20 m"]
        RF["Monthly and seasonal rainfall"]
    end

    subgraph AN["3 · Analysis"]
        OPT["OPTRAM wet / dry edges<br/>per agro-climatic zone → SMI"]
        CROP["Cropland mask<br/>WorldCover + NDVI amplitude"]
        SEAS["Season detection<br/>Kharif · Rabi · Summer"]
        NSA["Net sown = ≥ 1 season"]
        GSA["Gross sown = Σ seasons<br/>Cropping intensity = GSA ÷ NSA"]
        IRR["Irrigated vs rainfed<br/>green + wet + moist in dry months"]
        ANOM["Anomalies vs 2019–24<br/>NDVI · NDWI · SMI z-scores"]
    end

    subgraph QC["4 · Checks"]
        RULE{"NSA ≤ cropland<br/>GSA ≥ NSA"}
        VAL["District totals vs<br/>DES / Agriculture Dept statistics"]
        GT["Ground points<br/>Loni Devkar · Datli · Musalgaon"]
    end

    subgraph OUT["5 · Outputs"]
        MAPS["Statewide maps (PNG / PDF)"]
        TAB["District and taluka tables (ha)"]
        REP["Analysis report"]
        P2["Phase 2 proposal: dashboard"]
    end

    S2 --> CM --> IDX --> MON
    CH --> RF
    MON --> OPT
    MON --> CROP
    WC --> CROP
    CROP --> SEAS
    MON --> SEAS
    SEAS --> NSA --> GSA
    SEAS --> IRR
    RF --> IRR
    OPT --> IRR
    MON --> ANOM
    OPT --> ANOM
    NSA --> RULE
    GSA --> RULE
    RULE --> VAL
    IRR --> GT
    BD --> TAB
    VAL --> TAB
    GT --> MAPS
    ANOM --> MAPS
    TAB --> REP
    MAPS --> REP
    REP --> P2
```

## Decision rules (first guesses, to be calibrated)

| Output | Rule |
|---|---|
| Cropland | WorldCover class 40, or annual NDVI amplitude ≥ 0.25 with a clear seasonal peak |
| Season present | NDVI peak ≥ 0.4 and rise ≥ 0.2 above the season's minimum |
| Net sown area | Cropland pixel with ≥ 1 season |
| Gross sown area | Number of seasons per pixel × pixel area |
| Irrigated | Rabi or Summer season present while CHIRPS rainfall for those months is below the dry threshold, with NDWI and SMI above the rainfed reference |
| Anomaly | z = (2025–26 value − 2019–24 mean) ÷ 2019–24 std, per season |

## Timeline

```mermaid
gantt
    title Phase 1 — Maharashtra crop-water maps and report
    dateFormat YYYY-MM-DD
    axisFormat %d %b

    section Setup
    Repo, scripts, server environment      :done,    s1, 2026-12-09, 2d
    Sinnar test tile                       :active,  s2, 2026-12-10, 1d

    section Data download (server)
    Sentinel-2 monthly tiles 2025-26       :         d1, after s2, 3d
    CHIRPS 2019-26                         :         d2, after s2, 1d
    Sentinel-2 baseline 2019-25            :         d3, after d1, 7d

    section Analysis
    Cropland mask + season detection       :         a1, after d1, 4d
    OPTRAM edges per zone + SMI            :         a2, after d1, 3d
    Irrigated vs rainfed                   :         a3, after a1, 3d
    Anomalies vs baseline                  :         a4, after d3, 3d
    Validation vs DES stats + ground points:         a5, after a3, 3d

    section Outputs
    Statewide maps                         :         o1, after a4, 3d
    District / taluka tables               :         o2, after a5, 2d
    Report draft                           :         o3, after o1, 4d
    Review with Pennan sir                 :milestone, m1, after o3, 0d
```

Target: report draft about four weeks from now, early January 2027. The baseline download is the longest step; if it runs slowly, the 2025–26 maps can be finished first and the anomaly maps added after.

## Report outline

1. Summary (one page, key numbers)
2. Study area and period
3. Data (table of open sources)
4. Methodology (flowchart above, decision rules)
5. Results: cropland · net and gross sown area · cropping intensity · irrigated vs rainfed · anomalies · rainfall context
6. Validation against government statistics and ground points
7. Limitations (Kharif cloud cover, 20 m mixed pixels, rule thresholds)
8. Next step: interactive dashboard (Phase 2)
