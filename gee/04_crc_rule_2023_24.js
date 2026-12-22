// =====================================================================
// CRC / MRSAC rule replica — Maharashtra
// Rule (Updated_Maharashtra.pdf):
//   Kharif only            -> rainfed
//   2 or more seasons      -> irrigated
//   No NDWI, no rainfall / dry-month test.
// Our Sentinel-2 seasons stand in for NRSC LULC seasonal classes.
// Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay
// =====================================================================

// ---- Settings -------------------------------------------------------
var START_YEAR = 2023;   // 2023 -> water year 2023-24 (matches CRC). Use 2025 for ours.
var SCALE      = 30;     // area scale (m), same as our district sums
var PEAK_MIN   = 0.4;    // season present: NDVI peak >= 0.4
var RISE_MIN   = 0.2;    //   and rise >= 0.2 above season minimum

// ---- Boundary -------------------------------------------------------
var districts = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM1_NAME', 'Maharashtra'));
var state = districts.geometry().dissolve();
Map.centerObject(state, 7);

// ---- Sentinel-2 NDVI with SCL cloud mask ----------------------------
function prep(img) {
  var scl  = img.select('SCL');
  var mask = scl.neq(3).and(scl.neq(8)).and(scl.neq(9)).and(scl.neq(10));
  var ndvi = img.normalizedDifference(['B8', 'B4']).rename('NDVI');
  return ndvi.updateMask(mask).copyProperties(img, ['system:time_start']);
}
function s2(start, end) {
  return ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(state).filterDate(start, end)
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 60))
    .map(prep);
}

// ---- Seasons --------------------------------------------------------
var y = START_YEAR;
var seasons = {
  kharif: [y + '-06-01', y + '-11-01'],
  rabi:   [y + '-11-01', (y + 1) + '-03-01'],
  summer: [(y + 1) + '-03-01', (y + 1) + '-06-01']
};

function seasonPresent(range) {
  var col  = s2(range[0], range[1]);
  var pct  = col.reduce(ee.Reducer.percentile([10, 90]));
  var peak = pct.select('NDVI_p90');
  var low  = pct.select('NDVI_p10');
  return peak.gte(PEAK_MIN).and(peak.subtract(low).gte(RISE_MIN)).unmask(0);
}

var K = seasonPresent(seasons.kharif).rename('K');
var R = seasonPresent(seasons.rabi).rename('R');
var S = seasonPresent(seasons.summer).rename('S');
var n = K.add(R).add(S).rename('n');

// ---- Cropland mask (ESA WorldCover cropland = 40) -------------------
var crop = ee.ImageCollection('ESA/WorldCover/v200').first().eq(40);

// ---- Classes --------------------------------------------------------
// 1 = rainfed (Kharif only), 2 = irrigated (>=2 seasons),
// 3 = single Rabi or Summer season only (CRC rule silent), 0 = no season
var cls = ee.Image(0)
  .where(n.eq(1).and(K.eq(1)), 1)
  .where(n.gte(2), 2)
  .where(n.eq(1).and(K.eq(0)), 3)
  .updateMask(crop).clip(state).rename('class');

Map.addLayer(cls, {min: 0, max: 3,
  palette: ['bdbdbd', 'e6b84c', '2c7fb8', '9e6ab8']}, 'CRC-rule classes');

// ---- Areas (lakh ha) ------------------------------------------------
var areaImg = ee.Image.pixelArea().divide(1e9)          // m2 -> lakh ha
  .addBands(cls);

function sums(geom) {
  return areaImg.reduceRegion({
    reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'class'}),
    geometry: geom, scale: SCALE, maxPixels: 1e13, tileScale: 8
  });
}
print('Statewide area by class (lakh ha). 1 rainfed, 2 irrigated, 3 Rabi/Summer-only, 0 no season',
      sums(state));

// ---- District table to Drive ---------------------------------------
var byDistrict = districts.map(function (d) {
  var g = ee.List(ee.Dictionary(sums(d.geometry())).get('groups'));
  var dict = ee.Dictionary(g.iterate(function (x, acc) {
    x = ee.Dictionary(x);
    return ee.Dictionary(acc).set(
      ee.String('c').cat(ee.Number(x.get('class')).format('%d')), x.get('sum'));
  }, ee.Dictionary({c0: 0, c1: 0, c2: 0, c3: 0})));
  return ee.Feature(null, {
    district: d.get('ADM2_NAME'),
    no_season_lakhha: dict.get('c0'),
    rainfed_lakhha:   dict.get('c1'),
    irrigated_lakhha: dict.get('c2'),
    rabi_or_summer_only_lakhha: dict.get('c3')
  });
});

Export.table.toDrive({
  collection: byDistrict,
  description: 'crc_rule_districts_' + y + '_' + (y + 1),
  fileFormat: 'CSV'
});
