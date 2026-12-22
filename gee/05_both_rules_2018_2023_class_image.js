// =====================================================================
// Irrigated vs rainfed cropland, Maharashtra: 2018-19 and 2023-24
// Same timeline as CRC/MRSAC "Updated_Maharashtra.pdf", two rules:
//   CRC rule : Kharif only -> rainfed; 2+ seasons -> irrigated
//   Our rule : green (p90 NDVI >= 0.5) in late Rabi (15 Feb-31 Mar) or
//              Summer (Apr-May) while CHIRPS rain in that window < 30 mm
// Plus a 2018-19 -> 2023-24 transition map for each rule.
//
// Sentinel-2 L1C (S2_HARMONIZED) + Cloud Score+ is used for BOTH years,
// because Surface Reflectance (L2A) does not cover Kharif 2018 in India.
// Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay
// =====================================================================

// ---- Settings -------------------------------------------------------
var YEARS     = [2018, 2023];  // water years 2018-19 and 2023-24
var SCALE     = 30;            // area scale (m); use 100 if it times out
var CS_MIN    = 0.6;           // Cloud Score+ clear threshold
var PEAK_MIN  = 0.4;           // CRC rule: season present if NDVI peak >= 0.4
var RISE_MIN  = 0.2;           //   and peak - season minimum >= 0.2
var GREEN_MIN = 0.5;           // Our rule: p90 NDVI in dry window
var DRY_MM    = 30;            // Our rule: max CHIRPS rain in dry window

// ---- Boundary -------------------------------------------------------
var districts = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM1_NAME', 'Maharashtra'));
var state = districts.geometry().dissolve();
Map.centerObject(state, 7);

// ---- Cropland mask (ESA WorldCover 2021, cropland = 40) -------------
var crop = ee.ImageCollection('ESA/WorldCover/v200').first().eq(40);

// ---- Sentinel-2 NDVI, Cloud Score+ masked ---------------------------
var csPlus = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED');

function ndviCol(start, end) {
  return ee.ImageCollection('COPERNICUS/S2_HARMONIZED')
    .filterBounds(state).filterDate(start, end)
    .linkCollection(csPlus, ['cs_cdf'])
    .map(function (img) {
      return img.normalizedDifference(['B8', 'B4']).rename('NDVI')
        .updateMask(img.select('cs_cdf').gte(CS_MIN))
        .copyProperties(img, ['system:time_start']);
    });
}

function rain(start, end) {
  return ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
    .filterDate(start, end).sum();
}

// ---- One water year -------------------------------------------------
function classify(y) {
  var y1 = y + 1;

  // CRC rule: count seasons
  function present(s, e) {
    var p = ndviCol(s, e).reduce(ee.Reducer.percentile([10, 90]));
    var peak = p.select('NDVI_p90'), low = p.select('NDVI_p10');
    return peak.gte(PEAK_MIN).and(peak.subtract(low).gte(RISE_MIN)).unmask(0);
  }
  var K = present(y + '-06-01', y + '-11-01');
  var R = present(y + '-11-01', y1 + '-03-01');
  var S = present(y1 + '-03-01', y1 + '-06-01');
  var n = K.add(R).add(S);

  // 1 rainfed, 2 irrigated, 3 single Rabi/Summer only, 0 no season
  var crc = ee.Image(0)
    .where(n.eq(1).and(K.eq(1)), 1)
    .where(n.gte(2), 2)
    .where(n.eq(1).and(K.eq(0)), 3)
    .updateMask(crop).clip(state).rename('crc');

  // Our rule: still green in a dry late window
  function wateredIn(s, e) {
    var green = ndviCol(s, e).reduce(ee.Reducer.percentile([90]))
      .gte(GREEN_MIN).unmask(0);
    var dry = rain(s, e).lt(DRY_MM);
    return green.and(dry);
  }
  var lateRabi = wateredIn(y1 + '-02-15', y1 + '-04-01');
  var summer   = wateredIn(y1 + '-04-01', y1 + '-06-01');

  // 1 rainfed, 2 irrigated
  var ours = ee.Image(1)
    .where(lateRabi.or(summer), 2)
    .updateMask(crop).clip(state).rename('ours');

  return crc.addBands(ours);
}

var a = classify(YEARS[0]);
var b = classify(YEARS[1]);

// ---- Transition: 1 stable rainfed, 2 rainfed->irrigated,
//                  3 irrigated->rainfed, 4 stable irrigated -----------
function transition(c0, c1) {
  var r0 = c0.eq(1), i0 = c0.eq(2), r1 = c1.eq(1), i1 = c1.eq(2);
  return ee.Image(0)
    .where(r0.and(r1), 1).where(r0.and(i1), 2)
    .where(i0.and(r1), 3).where(i0.and(i1), 4)
    .selfMask();
}
var trCRC  = transition(a.select('crc'),  b.select('crc')).rename('tr_crc');
var trOurs = transition(a.select('ours'), b.select('ours')).rename('tr_ours');

// ---- Map layers -----------------------------------------------------
var visCls = {min: 0, max: 3, palette: ['bdbdbd', 'e6b84c', '2c7fb8', '9e6ab8']};
var visTr  = {min: 1, max: 4, palette: ['e6b84c', '41ab5d', 'd7301f', '2c7fb8']};
Map.addLayer(a.select('crc'),  visCls, 'CRC rule ' + YEARS[0], false);
Map.addLayer(b.select('crc'),  visCls, 'CRC rule ' + YEARS[1], false);
Map.addLayer(a.select('ours'), visCls, 'Our rule ' + YEARS[0], false);
Map.addLayer(b.select('ours'), visCls, 'Our rule ' + YEARS[1]);
Map.addLayer(trCRC,  visTr, 'Transition, CRC rule', false);
Map.addLayer(trOurs, visTr, 'Transition, our rule', false);

// ---- Area sums (lakh ha) --------------------------------------------
function areaBy(img, band, geom) {
  return ee.Image.pixelArea().divide(1e9).addBands(img.select(band))
    .reduceRegion({
      reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'class'}),
      geometry: geom, scale: SCALE, maxPixels: 1e13, tileScale: 16
    }).get('groups');
}

print('CRC rule ' + YEARS[0] + ' (1 rainfed, 2 irrigated, 3 Rabi/Summer only, 0 none)',
      areaBy(a, 'crc', state));
print('CRC rule ' + YEARS[1], areaBy(b, 'crc', state));
print('Our rule ' + YEARS[0] + ' (1 rainfed, 2 irrigated)', areaBy(a, 'ours', state));
print('Our rule ' + YEARS[1], areaBy(b, 'ours', state));
print('Transition CRC (1 stable RF, 2 RF->IR, 3 IR->RF, 4 stable IR)',
      areaBy(trCRC, 'tr_crc', state));
print('Transition ours', areaBy(trOurs, 'tr_ours', state));

// ---- District table to Drive ---------------------------------------
var stack = a.select(['crc', 'ours'], ['crc_' + YEARS[0], 'ours_' + YEARS[0]])
  .addBands(b.select(['crc', 'ours'], ['crc_' + YEARS[1], 'ours_' + YEARS[1]]));
var px = ee.Image.pixelArea().divide(1e9);
var bandNames = ['crc_' + YEARS[0], 'ours_' + YEARS[0],
                 'crc_' + YEARS[1], 'ours_' + YEARS[1]];

// lakh ha irrigated (class 2) and rainfed (class 1) per band
var parts = [];
bandNames.forEach(function (bn) {
  var c = stack.select(bn);
  parts.push(px.updateMask(c.eq(2)).unmask(0).rename(bn + '_irr'));
  parts.push(px.updateMask(c.eq(1)).unmask(0).rename(bn + '_rf'));
});
var areaBands = ee.Image.cat(parts);
var outCols = [];
bandNames.forEach(function (bn) { outCols.push(bn + '_irr', bn + '_rf'); });

var table = areaBands.reduceRegions({
  collection: districts.select(['ADM2_NAME']),
  reducer: ee.Reducer.sum(), scale: SCALE, tileScale: 16
});

Export.table.toDrive({
  collection: table,
  description: 'irrigated_rainfed_districts_' + YEARS.join('_'),
  fileFormat: 'CSV',
  selectors: ['ADM2_NAME'].concat(outCols)
});

// ---- Class image to an Asset (100 m); district_sums_from_asset.js
//      reads it fast. The direct district export above times out. ----
Export.image.toAsset({
  image: stack.addBands(trCRC.unmask(0)).addBands(trOurs.unmask(0)).toByte(),
  description: 'irrigated_rainfed_classes_asset',
  assetId: 'irrigated_rainfed_classes_' + YEARS.join('_'),
  region: state, scale: 100, maxPixels: 1e13, crs: 'EPSG:32643'
});
