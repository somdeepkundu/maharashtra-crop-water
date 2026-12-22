// Report maps only (250 m).
// =====================================================================
// OUR RULE for the CRC/MRSAC report years: 2018-19 and 2023-24
// Irrigated = cropland still green (p90 NDVI >= 0.5) in late Rabi
// (15 Feb - 31 Mar) or Summer (Apr - May) while CHIRPS rain in that
// window < 30 mm. Everything else on cropland = rainfed.
// Same data as the 2025-26 Phase 1 run: Sentinel-2 L2A (SR) + SCL mask.
// (SR covers Feb-May 2019, so 2018-19 works for our rule.)
// Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay
// =====================================================================

var YEARS     = [2018, 2023];
var SCALE     = 30;      // 100 if it times out
var GREEN_MIN = 0.5;
var DRY_MM    = 30;

var districts = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM1_NAME', 'Maharashtra'));
var state = districts.geometry().dissolve();
Map.centerObject(state, 7);

var crop = ee.ImageCollection('ESA/WorldCover/v200').first().eq(40);

function ndviSR(start, end) {
  return ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(state).filterDate(start, end)
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 60))
    .map(function (img) {
      var scl = img.select('SCL');
      var ok = scl.neq(3).and(scl.neq(8)).and(scl.neq(9)).and(scl.neq(10));
      return img.normalizedDifference(['B8', 'B4']).rename('NDVI').updateMask(ok);
    });
}

function wateredIn(s, e) {
  var green = ndviSR(s, e).reduce(ee.Reducer.percentile([90]))
    .gte(GREEN_MIN).unmask(0);
  var rain = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').filterDate(s, e).sum();
  return green.and(rain.lt(DRY_MM));
}

// 1 rainfed, 2 irrigated (3 = late Rabi only, 4 = summer/perennial, for detail)
function ours(y) {
  var y1 = y + 1;
  var late = wateredIn(y1 + '-02-15', y1 + '-04-01');
  var summ = wateredIn(y1 + '-04-01', y1 + '-06-01');
  return ee.Image(1).where(late, 2).where(summ, 2)
    .updateMask(crop).clip(state)
    .addBands(ee.Image(0).where(late.and(summ.not()), 3).where(summ, 4)
      .updateMask(crop).clip(state))
    .rename(['cls', 'detail']);
}

var a = ours(YEARS[0]), b = ours(YEARS[1]);
var r0 = a.select('cls').eq(1), i0 = a.select('cls').eq(2);
var r1 = b.select('cls').eq(1), i1 = b.select('cls').eq(2);
var tr = ee.Image(0).where(r0.and(r1), 1).where(r0.and(i1), 2)
  .where(i0.and(r1), 3).where(i0.and(i1), 4).selfMask().rename('tr');

var vis = {min: 1, max: 2, palette: ['e6b84c', '2c7fb8']};
Map.addLayer(a.select('cls'), vis, 'Our rule ' + YEARS[0], false);
Map.addLayer(b.select('cls'), vis, 'Our rule ' + YEARS[1]);
Map.addLayer(tr, {min: 1, max: 4, palette: ['e6b84c', '41ab5d', 'd7301f', '2c7fb8']},
  'Transition (1 RF, 2 RF->IR, 3 IR->RF, 4 IR)', false);

// ---- Report maps: coloured GeoTIFFs at 250 m (small, ready to open) --
var bg = ee.Image(1).clip(state).visualize({palette: ['eeeeee']});
function rgb(img, v) { return bg.blend(img.visualize(v)); }
var visTr = {min: 1, max: 4, palette: ['e6b84c', '41ab5d', 'd7301f', '2c7fb8']};
[['map_our_rule_' + YEARS[0], rgb(a.select('cls'), vis)],
 ['map_our_rule_' + YEARS[1], rgb(b.select('cls'), vis)],
 ['map_our_rule_transition', rgb(tr, visTr)]].forEach(function (m) {
  Export.image.toDrive({
    image: m[1], description: m[0], folder: 'maharashtra_maps',
    region: state.bounds(), scale: 250, crs: 'EPSG:4326', maxPixels: 1e10
  });
});
