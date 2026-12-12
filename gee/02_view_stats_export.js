// =====================================================================
// SCRIPT 2 — View NDWI anomaly map, stats, PNG, exports (reads the asset)
// Run after Script 1's task has finished.
// Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay
// =====================================================================
var ASSET = 'projects/ee-project-tapas/assets/MH_NDWI_anomaly_Rabi_2025_26_500m';
var SCALE = 500;

var mh = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM1_NAME', 'Maharashtra'));
var districts = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM1_NAME', 'Maharashtra'));
var aoi = mh.geometry();
Map.centerObject(mh, 7);

var img     = ee.Image(ASSET);
var crop    = img.select('crop').eq(1);
var zCrop   = img.select('z').updateMask(crop);
var notCrop = ee.Image(1).updateMask(crop.not()).clip(aoi);

// 1 much drier (<-1.5), 2 drier, 3 normal (+-0.5), 4 wetter, 5 much wetter (>1.5)
var zClass = ee.Image(3)
  .where(zCrop.lt(-1.5), 1)
  .where(zCrop.gte(-1.5).and(zCrop.lt(-0.5)), 2)
  .where(zCrop.gt(0.5).and(zCrop.lte(1.5)), 4)
  .where(zCrop.gt(1.5), 5)
  .updateMask(zCrop.mask())
  .rename('class');

var palette = ['a6611a', 'dfc27d', 'f5f5f0', '80cdc1', '018571'];
var outline = ee.Image().byte();

// ---------- Map ----------
Map.setOptions('SATELLITE');
Map.addLayer(notCrop, {palette: ['e4e1da']}, 'Not cropland');
Map.addLayer(zClass, {min: 1, max: 5, palette: palette}, 'NDWI anomaly class');
Map.addLayer(outline.paint(districts, 1, 1), {palette: '555555'}, 'Districts');
Map.addLayer(outline.paint(mh, 1, 2), {palette: '000000'}, 'Maharashtra');

var legend = ui.Panel({style: {position: 'bottom-left', padding: '8px 12px'}});
legend.add(ui.Label('NDWI anomaly, Rabi 2025-26 vs 2019-24',
  {fontWeight: 'bold', fontSize: '13px', margin: '0 0 6px 0'}));
var names = ['Much drier (z < -1.5)', 'Drier (-1.5 to -0.5)', 'Near normal (±0.5)',
             'Wetter (0.5 to 1.5)', 'Much wetter (z > 1.5)', 'Not cropland'];
var cols = palette.concat(['e4e1da']);
names.forEach(function (n, i) {
  legend.add(ui.Panel([
    ui.Label('', {backgroundColor: '#' + cols[i], padding: '8px',
                  margin: '0 6px 4px 0', border: '1px solid #999'}),
    ui.Label(n, {margin: '0 0 4px 0', fontSize: '12px'})
  ], ui.Panel.Layout.Flow('horizontal')));
});
legend.add(ui.Label('Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay',
  {fontSize: '10px', color: '#777', margin: '6px 0 0 0'}));
Map.add(legend);

// ---------- Stats ----------
var area = ee.Image.pixelArea().divide(1e6);   // km2
print('Cropland km2 by class (1 much drier ... 5 much wetter):',
  area.addBands(zClass).reduceRegion({
    reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'class'}),
    geometry: aoi, scale: SCALE, maxPixels: 1e10
  }));
var distStats = zCrop.reduceRegions({
  collection: districts, reducer: ee.Reducer.mean().setOutputs(['mean_z']),
  scale: SCALE
}).select(['ADM2_NAME', 'mean_z']);
print('District mean z:', distStats);

// ---------- PNG ----------
var visual = ee.ImageCollection([
  ee.Image(1).clip(aoi).visualize({palette: ['ffffff']}),
  notCrop.visualize({palette: ['e4e1da']}),
  zClass.visualize({min: 1, max: 5, palette: palette}),
  outline.paint(districts, 1, 1).visualize({palette: '555555'}),
  outline.paint(mh, 1, 2).visualize({palette: '000000'})
]).mosaic();
print('Map PNG (click):', visual.getThumbURL({
  region: aoi.bounds(), dimensions: 1600, format: 'png'
}));

// ---------- Exports (Tasks tab -> Run both) ----------
Export.image.toDrive({
  image: img.toFloat(), description: 'MH_NDWI_anomaly_Rabi_2025_26_500m_tif',
  folder: 'MH_crop_water', region: aoi.bounds(), scale: SCALE,
  crs: 'EPSG:4326', maxPixels: 1e10
});
Export.table.toDrive({
  collection: distStats, description: 'MH_NDWI_anomaly_districts_Rabi_2025_26',
  folder: 'MH_crop_water', fileFormat: 'CSV'
});
