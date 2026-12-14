/** Shared low-poly material palette — keeps every procedural object visually consistent. */
export const DIORAMA_COLORS = {
  // Nature
  grassTop: "#9fbf84",
  dirt: "#a9764f",
  dirtDark: "#8a5f40",
  trunk: "#7a5a40",
  foliageLight: "#86ad62",
  foliageDark: "#5f8c4a",
  rock: "#a19d93",
  rockDark: "#86827a",
  // Autumn ginkgo (イチョウ): mostly turned, a few clumps still greenish
  ginkgoLeaf: "#dcb247",
  ginkgoLeafLight: "#e8c86a",
  ginkgoLeafDeep: "#c28f34",
  ginkgoLeafGreen: "#aea24e",
  bark: "#6b6156",
  // Autumn zelkova (ケヤキ): orange turning to rust
  zelkovaLeafLight: "#d99149",
  zelkovaLeafDeep: "#a85c35",
  // Evergreen hedge
  hedgeLeaf: "#567a45",
  hedgeLeafDark: "#456539",
  // Fallen leaves and scatter (scatter pieces)
  zelkovaLeaf: "#c8743f",
  leafBrown: "#9a6d45",
  pebble: "#b9b3a6",

  // Japanese building
  wallPlaster: "#efe6d3",
  wallSiding: "#d9d2c3",
  roofTile: "#4a535a",
  woodTrim: "#5b3f2c",
  shopAwning: "#8f3b3b",
  shopAwningLight: "#b76a5c",
  windowGlow: "#ffd88a",
  acUnit: "#e4e1d9",
  acFan: "#6f6c66",
  foundation: "#b4afa3",
  roofSlab: "#a3a79e",
  doorDark: "#4d423a",
  // Residential (Stage 15)
  roofMetal: "#6b7378",
  steelPaint: "#7b6c5f",
  doorSteel: "#d3cbbb",
  charredBoard: "#3f3934",
  woodLight: "#a07a55",
  shojiPaper: "#f2ead6",
  // Workshop and old shop (Stage 24)
  wallMetal: "#a7aca8",
  copperGreen: "#6f9586",
  mortarFront: "#d6cdb9",
  workFloor: "#8d8c86",
  // Garage house, coin laundry, machiya (Stage 25)
  roofGalvalume: "#5d6266",
  laundryWhite: "#eceeea",
  latticeWood: "#57392b",
  norenIndigo: "#2e3d59",

  // Street
  asphalt: "#55575a",
  asphaltLine: "#e8e2d0",
  sidewalkConcrete: "#c9c3b6",
  sidewalkJoint: "#b3ad9f",
  curb: "#dcd7cc",
  lotGravel: "#bdb4a0",
  plinth: "#3d3835",
  pavingTile: "#b98f76",
  pavingJoint: "#9c7763",
  concreteSlab: "#aeb0ab",
  lawn: "#8fae72",
  soil: "#8f7358",
  plinthWood: "#644632",
  plinthWoodDark: "#4b3325",
  plinthBrass: "#c2a35c",
  roadbed: "#8f897d",
  subsoil: "#7d6450",
  subsoilDark: "#5f4c3e",
  mirrorOrange: "#d98236",
  mirrorGlass: "#b7ccd4",
  glassPane: "#c3d6d8",

  // Infrastructure
  poleConcrete: "#9c978b",
  poleGuard: "#d6b13f",
  transformer: "#8e979b",
  insulator: "#ece9e1",
  wireGray: "#2b2b2b",

  // Props
  vendingBody: "#c24f47",
  vendingPanel: "#f4f1ea",
  vendingDark: "#3a3634",
  canBlue: "#5d7fa3",
  canGreen: "#6f9a5b",
  canYellow: "#d9b45a",
  signRed: "#b8433a",
  signBoard: "#f4f1ea",
  signPost: "#a9adb0",
  fenceGreen: "#5f7f6a",
  postRed: "#c0392f",
  concreteBlock: "#a9a59a",
  mortar: "#7e7a71",
  meterGray: "#b9bcb8",
  plateYellow: "#e6c34f",
  terracotta: "#b8734f",
  tankCream: "#e3dcc4",
  coneRed: "#cf5236",
  lampWhite: "#f3f0e4",
  propaneBlue: "#97a3a8",

  // Vehicles
  carBody: "#a9c4b6",
  carGlass: "#39434b",
  tireRubber: "#2f2d2b",
  metalLight: "#c4c7c8",
  bikeFrame: "#7d98a3",
  carSeat: "#6c6a6c",

  // People (model-railway figures: flat painted colors)
  clothNavy: "#46506a",
  clothBeige: "#bba98b",
  clothWhite: "#e9e5db",
  clothGray: "#77757a",
  skin: "#dfb896",
  hairDark: "#3b322c",
  hairGray: "#aaa59d",
  clothMauve: "#8e7a82",
  catGinger: "#c98d55",

  // Paint (Stage 19). A painted region is modeled in paintBase, a neutral gray
  // with room above it for shading; the app multiplies it by the chosen color
  // (objects/materials.ts getPaintMaterial). The swatches the inspector offers
  // besides the defaults (assets/paintSwatches.ts): restrained, slightly dusty.
  paintBase: "#cccccc",
  paintCarWhite: "#ecebe6",
  paintCarSilver: "#b8bbbc",
  paintCarNavy: "#3e485a",
  paintCarRed: "#8e4b43",
  paintCarCream: "#e6d9bd",
  paintCarCharcoal: "#36373a",
  paintVendingBlue: "#4a6b8c",
  paintVendingWhite: "#ebe9e2",
  paintVendingGreen: "#5b7a4c",
  paintVendingMustard: "#bd9f58",
  paintVendingBlack: "#2d2e30",
  paintWallWhite: "#f1eee6",
  paintWallSand: "#ddcfb2",
  paintWallSage: "#c7d1bb",
  paintWallBlueGrey: "#c2cad1",
  paintWallBrown: "#93806c",
  paintMetalBlue: "#8197a2",
  paintMetalRust: "#9b6f58",

  // Weather
  snow: "#eef2f6",
  puddle: "#b4c2cf",

  // Editor
  selection: "#f0b27a",
  locked: "#9db4c0",
} as const;
