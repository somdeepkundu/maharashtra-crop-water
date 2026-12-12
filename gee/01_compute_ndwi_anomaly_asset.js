// =====================================================================
// SCRIPT 1 — Compute NDWI anomaly (Rabi 2025-26 vs 2019-24) and save as asset
// Run in the Earth Engine Code Editor, then Tasks -> RUN. Takes ~15-40 min.
// Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay
// =====================================================================
var ASSET = 'projects/ee-project-tapas/assets/MH_NDWI_anomaly_Rabi_2025_26_500m';
var BASE_YEARS  = [2019, 2020, 2021, 2022, 2023, 2024];
var TARGET_YEAR = 2025;
var MIN_CLEAR   = 3;
var SCALE       = 500;

var mh  = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM1_NAME', 'Maharashtra'));
var aoi = mh.geometry();

function seasonalNDWI(year) {
  var col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(aoi)
    .filterDate(year + '-11-01', (year + 1) + '-03-01')
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 40))
    .map(function (img) {
      var scl = img.select('SCL');
      // keep vegetation, bare soil, water, unclassified (4, 5, 6, 7)
      var clear = scl.gte(4).and(scl.lte(7));
      return img.normalizedDifference(['B8', 'B11']).rename('ndwi')
        .updateMask(clear);
    });
  return col.median().rename('ndwi').addBands(col.count().rename('n'));
}

var baseCol  = ee.ImageCollection(BASE_YEARS.map(seasonalNDWI));
var target   = seasonalNDWI(TARGET_YEAR);
var baseMean = baseCol.select('ndwi').mean();
var baseStd  = baseCol.select('ndwi').reduce(ee.Reducer.stdDev());
var minObs   = baseCol.select('n').min().min(target.select('n'));
var cropMask = ee.ImageCollection('ESA/WorldCover/v200').first().eq(40);

var z = target.select('ndwi').subtract(baseMean)
  .divide(baseStd.max(0.01))
  .updateMask(minObs.gte(MIN_CLEAR))
  .rename('z');

// Save z plus the cropland flag (1 = cropland)
var out = z.addBands(cropMask.rename('crop')).toFloat().clip(aoi);

Export.image.toAsset({
  image: out,
  description: 'MH_NDWI_anomaly_Rabi_2025_26_500m',
  assetId: ASSET,
  region: aoi.bounds(),
  scale: SCALE,
  crs: 'EPSG:4326',
  maxPixels: 1e10
});
print('Go to Tasks tab and click RUN.');
