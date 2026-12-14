import { Box3, Matrix4, Vector3 } from "three";
import { ASSET_REGISTRY } from "../assets/assetRegistry";
import { DEFAULT_BUILDING_PARAMS } from "../assets/buildingPresets";
import { SURFACE_KIND_SPECS, surfaceKindOfCode } from "../assets/surfaceKinds";
import { buildBuildingGeometry, buildingPrintCore, BUILDING_SLOTS } from "../objects/building/buildingGeometry";
import type { DioramaEnvironment, DioramaObject } from "../types/diorama.types";
import { CORNER } from "../utils/cornerLayout";
import { buildingParamsOf, runPiecesOf } from "../utils/objectParams";
import { runPieceOffsets } from "../utils/runParams";
import { toMatrix } from "../utils/sceneGraph";
import { SURFACE_CELL } from "../utils/surfaceMap";
import { loadPrintModules, loadPrintTriangles } from "./printModels";
import { BASE_SLAB_MM } from "./printSettings";

/**
 * The diorama as one printable piece (plan/Stage-26-Implementation.md D1,
 * D4), built from the scene data rather than from what is on screen: the
 * ground as a solid block on a base slab, and every visible object's print
 * model at its place. Output is in millimeters at the chosen scale, Z up,
 * the base centered on the origin and its underside at Z = 0.
 */

export interface PrintOptions {
  /** The N of 1:N. */
  scale: number;
  includeFigures: boolean;
}

export interface PrintPiece {
  /** Unindexed triangles, x y z per corner, millimeters. */
  positions: Float32Array;
  /** Extent of the piece in millimeters: x and y on the bed, z the height. */
  size: { x: number; y: number; z: number };
  /** Visible objects printed, and left out by the print rules. */
  printed: number;
  left: number;
  /** Labels of the objects that touch nothing: they would print as loose pieces. */
  loose: string[];
}

/** A ground of cells, each a level in meters: the plot's surface map, or the corner base's layout. */
interface Heightfield {
  cols: number;
  rows: number;
  cell: number;
  /** Level of cell (i, j); i runs along X, j along Z, from the −X −Z corner. */
  level: (i: number, j: number) => number;
}

function heightfieldOf(environment: DioramaEnvironment): Heightfield {
  const surface = environment.base === "plot" ? environment.surface : undefined;
  if (surface) {
    const levels = surface.rows.map((row) => Array.from(row, (code) => SURFACE_KIND_SPECS[surfaceKindOfCode(code) ?? "gravel"].level));
    return {
      cols: surface.cols,
      rows: surface.rows.length,
      cell: SURFACE_CELL,
      level: (i, j) => levels[j][i],
    };
  }
  // The street corner (utils/cornerLayout.ts): the lot and sidewalks at 0, the L of road a curb lower.
  const count = (CORNER.half * 2) / SURFACE_CELL;
  const centerOf = (k: number) => -CORNER.half + (k + 0.5) * SURFACE_CELL;
  return {
    cols: count,
    rows: count,
    cell: SURFACE_CELL,
    level: (i, j) => (centerOf(i) > CORNER.roadEdge || centerOf(j) > CORNER.roadEdge ? CORNER.roadY : 0),
  };
}

/** Collects triangles in meters, in the scene's frame (Y up). */
class Triangles {
  private chunks: Float32Array[] = [];
  private pending: number[] = [];
  length = 0;

  add(positions: Float32Array, matrix?: Matrix4): Box3 {
    const out = new Float32Array(positions.length);
    const v = new Vector3();
    const box = new Box3();
    for (let k = 0; k < positions.length; k += 3) {
      v.set(positions[k], positions[k + 1], positions[k + 2]);
      if (matrix) v.applyMatrix4(matrix);
      out[k] = v.x;
      out[k + 1] = v.y;
      out[k + 2] = v.z;
      box.expandByPoint(v);
    }
    this.chunks.push(out);
    this.length += out.length;
    return box;
  }

  /** A quad a b c d, counter-clockwise seen from the side it faces. */
  quad(a: number[], b: number[], c: number[], d: number[]): void {
    this.pending.push(...a, ...b, ...c, ...a, ...c, ...d);
  }

  /** An axis-aligned box, its faces outward. */
  box([xa, ya, za]: number[], [xb, yb, zb]: number[]): void {
    this.quad([xa, yb, zb], [xb, yb, zb], [xb, yb, za], [xa, yb, za]); // +Y
    this.quad([xa, ya, za], [xb, ya, za], [xb, ya, zb], [xa, ya, zb]); // −Y
    this.quad([xb, ya, zb], [xb, ya, za], [xb, yb, za], [xb, yb, zb]); // +X
    this.quad([xa, ya, za], [xa, ya, zb], [xa, yb, zb], [xa, yb, za]); // −X
    this.quad([xa, ya, zb], [xb, ya, zb], [xb, yb, zb], [xa, yb, zb]); // +Z
    this.quad([xb, ya, za], [xa, ya, za], [xa, yb, za], [xb, yb, za]); // −Z
  }

  flush(): void {
    if (!this.pending.length) return;
    this.add(new Float32Array(this.pending));
    this.pending = [];
  }

  toArray(): Float32Array {
    this.flush();
    const out = new Float32Array(this.length);
    let offset = 0;
    for (const chunk of this.chunks) {
      out.set(chunk, offset);
      offset += chunk.length;
    }
    return out;
  }
}

/**
 * The ground as closed boxes: one slab under the whole base from `bottom` up
 * to the lowest level, and on it a box for each run of cells (along a row)
 * that stands higher. Every box is a closed shell of its own; where boxes
 * meet, the slicer unions them. (One welded solid would share an edge among
 * four faces wherever two raised cells touch only at a corner.)
 */
function addGround(out: Triangles, field: Heightfield, bottom: number): Box3 {
  const { cols, rows, cell } = field;
  const x0 = (-cols * cell) / 2;
  const z0 = (-rows * cell) / 2;
  let lowest = Infinity;
  let highest = -Infinity;
  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < cols; i++) {
      lowest = Math.min(lowest, field.level(i, j));
      highest = Math.max(highest, field.level(i, j));
    }
  }
  out.box([x0, bottom, z0], [-x0, lowest, -z0]);
  for (let j = 0; j < rows; j++) {
    let i = 0;
    while (i < cols) {
      const h = field.level(i, j);
      let end = i + 1;
      while (end < cols && field.level(end, j) === h) end++;
      if (h > lowest) out.box([x0 + i * cell, lowest, z0 + j * cell], [x0 + end * cell, h, z0 + (j + 1) * cell]);
      i = end;
    }
  }
  out.flush();
  return new Box3(new Vector3(x0, bottom, z0), new Vector3(-x0, highest, -z0));
}

/** The triangles of a modular building in its own frame: every slot but glass, on its solid core. */
async function buildingTriangles(object: DioramaObject, modules: Awaited<ReturnType<typeof loadPrintModules>>): Promise<Float32Array> {
  const params = buildingParamsOf(object) ?? DEFAULT_BUILDING_PARAMS;
  const slots = buildBuildingGeometry(params, modules);
  const geometries = [...BUILDING_SLOTS.filter((slot) => slot !== "glass").map((slot) => slots[slot]), buildingPrintCore(params)];
  const arrays = geometries.flatMap((geometry) => {
    if (!geometry) return [];
    const array = geometry.getAttribute("position").array as Float32Array;
    return [array.slice()];
  });
  for (const slot of BUILDING_SLOTS) slots[slot]?.dispose();
  const out = new Float32Array(arrays.reduce((sum, a) => sum + a.length, 0));
  let offset = 0;
  for (const a of arrays) {
    out.set(a, offset);
    offset += a.length;
  }
  return out;
}

/** How close two parts must come to count as touching, in meters. */
const TOUCH = 0.05;

export async function buildPrintPiece(
  objects: DioramaObject[],
  environment: DioramaEnvironment,
  options: PrintOptions
): Promise<PrintPiece> {
  const mmPerMeter = 1000 / options.scale;
  const field = heightfieldOf(environment);
  let lowest = Infinity;
  for (let j = 0; j < field.rows; j++) for (let i = 0; i < field.cols; i++) lowest = Math.min(lowest, field.level(i, j));
  const bottom = lowest - BASE_SLAB_MM / mmPerMeter;

  const out = new Triangles();
  const groundBox = addGround(out, field, bottom);

  const byParent = new Map<string, DioramaObject[]>();
  for (const object of objects) {
    if (!object.parentId) continue;
    byParent.set(object.parentId, [...(byParent.get(object.parentId) ?? []), object]);
  }

  const needsModules = objects.some((object) => object.type === "building" && object.visible);
  const modules = needsModules ? await loadPrintModules() : null;

  let printed = 0;
  let left = 0;
  const placed: Array<{ label: string; box: Box3; parentId?: string }> = [];

  const visit = async (object: DioramaObject, parentMatrix: Matrix4 | null): Promise<void> => {
    if (!object.visible) return; // hidden, with everything attached to it, as on screen
    const asset = ASSET_REGISTRY[object.type];
    const matrix = parentMatrix ? parentMatrix.clone().multiply(toMatrix(object)) : toMatrix(object);
    const rule = asset.print;
    const skip = rule === "drop" || (rule === "figure" && !options.includeFigures);

    if (skip) {
      left++;
    } else {
      let box: Box3 | null = null;
      if ("modelUrl" in asset) {
        const model = await loadPrintTriangles(asset.modelUrl);
        const pieces = runPiecesOf(object);
        const offsets = pieces > 1 && asset.tile ? runPieceOffsets(pieces, asset.tile) : [0];
        for (const x of offsets) {
          const piece = x === 0 ? matrix : matrix.clone().multiply(new Matrix4().makeTranslation(x, 0, 0));
          const pieceBox = out.add(model, piece);
          box = box ? box.union(pieceBox) : pieceBox;
        }
      } else if (object.type === "building" && modules) {
        box = out.add(await buildingTriangles(object, modules), matrix);
      }
      if (box) {
        printed++;
        placed.push({ label: asset.label, box, parentId: object.parentId });
      } else {
        left++;
      }
    }

    for (const child of byParent.get(object.id) ?? []) await visit(child, matrix);
  };

  for (const object of objects) {
    if (!object.parentId) await visit(object, null);
  }

  // A part touches the ground if it stands over the base and reaches down to its highest level; otherwise it must touch another part.
  const groundTop = groundBox.max.y;
  const grown = placed.map(({ box }) => box.clone().expandByScalar(TOUCH));
  const loose = placed
    .filter(({ box, parentId }, index) => {
      if (parentId) return false; // attached to a building it stands on or hangs from
      const overBase =
        box.max.x >= groundBox.min.x && box.min.x <= groundBox.max.x && box.max.z >= groundBox.min.z && box.min.z <= groundBox.max.z;
      if (overBase && box.min.y <= groundTop + TOUCH) return false;
      return !grown.some((other, k) => k !== index && other.intersectsBox(grown[index]));
    })
    .map(({ label }) => label);

  // Meters, Y up → millimeters, Z up: (x, y, z) → (x, −z, y − bottom), a rotation, so faces keep their winding.
  const meters = out.toArray();
  const positions = new Float32Array(meters.length);
  const min = [Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  for (let k = 0; k < meters.length; k += 3) {
    const x = meters[k] * mmPerMeter;
    const y = -meters[k + 2] * mmPerMeter;
    const z = (meters[k + 1] - bottom) * mmPerMeter;
    positions[k] = x;
    positions[k + 1] = y;
    positions[k + 2] = z;
    if (x < min[0]) min[0] = x;
    if (y < min[1]) min[1] = y;
    if (x > max[0]) max[0] = x;
    if (y > max[1]) max[1] = y;
    if (z > max[2]) max[2] = z;
  }

  return {
    positions,
    size: { x: max[0] - min[0], y: max[1] - min[1], z: max[2] },
    printed,
    left,
    loose,
  };
}

/** The printed size of the base alone, in millimeters, before anything is built (for the dialog). */
export function printBaseSize(environment: DioramaEnvironment, scale: number): { x: number; y: number } {
  const field = heightfieldOf(environment);
  return {
    x: (field.cols * field.cell * 1000) / scale,
    y: (field.rows * field.cell * 1000) / scale,
  };
}
