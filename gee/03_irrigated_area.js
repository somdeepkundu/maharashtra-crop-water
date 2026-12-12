// =====================================================================
// Irrigated vs rainfed cropland, Maharashtra, water year 2025-26 — v2 (late-season test)
// Runs as background tasks: Tasks tab -> RUN both. ~30-90 min.
// RuDRA Lab, C-TARA, IIT Bombay
// =====================================================================
var NDVI_GREEN   = 0.50;   // crop counted as green above this (90th pct NDVI)
var DRY_RAIN_MAX = 30;     // mm: dry window must get less rain than this
var AREA_SCALE   = 30;     // m, for hectare totals
var MAP_SCALE    = 100;    // m, for the map GeoTIFF

var mh = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM1_NAME', 'Maharashtra'));
var districts = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM1_NAME', 'Maharashtra'));
var aoi = mh.geometry();

function greenness(start, end) {
  return ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(aoi).filterDate(start, end)
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 40))
    .map(function (img) {
      var scl = img.select('SCL');
      var clear = scl.gte(4).and(scl.lte(7));
      return img.normalizedDifference(['B8', 'B4']).rename('ndvi').updateMask(clear);
    })
    .reduce(ee.Reducer.percentile([90])).rename('ndvi');
}
var rabiNDVI   = greenness('2026-02-15', '2026-04-01');   // late Rabi
var summerNDVI = greenness('2026-04-01', '2026-06-01');   // Summer

var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY');
var rabiRain   = chirps.filterDate('2026-02-15', '2026-04-01').sum();
var summerRain = chirps.filterDate('2026-04-01', '2026-06-01').sum();

var crop = ee.ImageCollection('ESA/WorldCover/v200').first().eq(40);

// 0 not cropland, 1 rainfed, 2 irrigated Rabi, 3 irrigated Rabi+Summer / perennial
var rabiIrr   = rabiNDVI.gte(NDVI_GREEN).and(rabiRain.lt(DRY_RAIN_MAX));
var summerIrr = summerNDVI.gte(NDVI_GREEN).and(summerRain.lt(DRY_RAIN_MAX));
var cls = ee.Image(0)
  .where(crop, 1)
  .where(crop.and(rabiIrr.unmask(0)), 2)
  .where(crop.and(summerIrr.unmask(0)), 3)
  .clip(aoi).rename('class').toByte();

var ha = ee.Image.pixelArea().divide(1e4);
var areas = ee.Image.cat([
  ha.rename('total_ha'),
  ha.updateMask(cls.gte(1)).rename('cropland_ha'),
  ha.updateMask(cls.eq(1)).rename('rainfed_ha'),
  ha.updateMask(cls.eq(2)).rename('irrigated_rabi_ha'),
  ha.updateMask(cls.eq(3)).rename('irrigated_rabi_summer_ha'),
  ha.updateMask(cls.gte(2)).rename('irrigated_total_ha')
]);
var distAreas = areas.reduceRegions({
  collection: districts.select(['ADM2_NAME']),
  reducer: ee.Reducer.sum(), scale: AREA_SCALE, tileScale: 16
});

Export.table.toDrive({
  collection: distAreas, description: 'MH_irrigated_area_v2_2025_26',
  folder: 'MH_crop_water', fileFormat: 'CSV',
  selectors: ['ADM2_NAME', 'total_ha', 'cropland_ha', 'rainfed_ha',
              'irrigated_rabi_ha', 'irrigated_rabi_summer_ha', 'irrigated_total_ha']
});
Export.image.toDrive({
  image: cls, description: 'MH_irrigated_class_v2_2025_26_100m',
  folder: 'MH_crop_water', region: aoi.bounds(), scale: MAP_SCALE,
  crs: 'EPSG:4326', maxPixels: 1e10
});
print('Go to Tasks tab and RUN both tasks.');
