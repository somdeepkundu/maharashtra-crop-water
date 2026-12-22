// =====================================================================
// Step 2: district areas from the saved class image (fast).
// Step 1 = irrigated_rainfed_2018_2023.js, whose image export now goes
// to an Asset. Run this only after that Asset task shows a tick.
// Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay
// =====================================================================

// Paste your asset path here (Assets tab -> click the asset -> copy ID)
var img = ee.Image('projects/space-time-somdeep/assets/irrigated_rainfed_classes_2018_2023')
  // an uploaded GeoTIFF loses band names (b1..b6); restore them in export order
  .rename(['crc_2018', 'ours_2018', 'crc_2023', 'ours_2023', 'tr_crc', 'tr_ours']);

var districts = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM1_NAME', 'Maharashtra'));

var px = ee.Image.pixelArea().divide(1e9);   // lakh ha
var bands = ['crc_2018', 'ours_2018', 'crc_2023', 'ours_2023', 'tr_crc', 'tr_ours'];
var classes = {
  crc_2018: {irr: 2, rf: 1, rabi_only: 3}, crc_2023: {irr: 2, rf: 1, rabi_only: 3},
  ours_2018: {irr: 2, rf: 1},             ours_2023: {irr: 2, rf: 1},
  tr_crc:  {stableRF: 1, RFtoIR: 2, IRtoRF: 3, stableIR: 4},
  tr_ours: {stableRF: 1, RFtoIR: 2, IRtoRF: 3, stableIR: 4}
};

var parts = [], cols = [];
bands.forEach(function (b) {
  var c = img.select(b);
  Object.keys(classes[b]).forEach(function (k) {
    parts.push(px.updateMask(c.eq(classes[b][k])).unmask(0).rename(b + '_' + k));
    cols.push(b + '_' + k);
  });
});

var table = ee.Image.cat(parts).reduceRegions({
  collection: districts.select(['ADM2_NAME']),
  reducer: ee.Reducer.sum(), scale: 100, tileScale: 4
});

Export.table.toDrive({
  collection: table,
  description: 'irrigated_rainfed_districts_2018_2023',
  fileFormat: 'CSV',
  selectors: ['ADM2_NAME'].concat(cols)
});
