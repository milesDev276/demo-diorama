import { BufferAttribute, type BufferGeometry, type Material, type Mesh } from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import type { BuildingSlot, ModuleGeometries, SlotGeometries } from "../objects/building/buildingGeometry";
import { BUILDING_MODULE_NAMES, BUILDING_MODULES } from "../objects/building/buildingLayout";

/**
 * The print models of art/blender/build.py --print: geometry only, with the
 * glass and the parts too small to print left out and thin rods thickened
 * (plan/Stage-26-Implementation.md D2). Loaded only when a print file is made.
 */

/** "/models/props/x.glb" → "/models/print/props/x.glb". */
export function printModelUrl(modelUrl: string): string {
  return modelUrl.replace(/^\/models\//, "/models/print/");
}

const loader = new GLTFLoader();
const meshes = new Map<string, Promise<Mesh[]>>();

function loadMeshes(url: string): Promise<Mesh[]> {
  let promise = meshes.get(url);
  if (!promise) {
    promise = loader.loadAsync(url).then((gltf) => {
      gltf.scene.updateMatrixWorld(true);
      const found: Mesh[] = [];
      gltf.scene.traverse((child) => {
        if ((child as Mesh).isMesh) found.push(child as Mesh);
      });
      return found;
    });
    // A failed load is not cached, so the next attempt retries.
    promise.catch(() => meshes.delete(url));
    meshes.set(url, promise);
  }
  return promise;
}

/** Unindexed triangle positions in the model's own frame (meters). */
function trianglePositions(geometry: BufferGeometry, mesh: Mesh): Float32Array {
  const source = geometry.index ? geometry.toNonIndexed() : geometry.clone();
  source.applyMatrix4(mesh.matrixWorld);
  const positions = (source.getAttribute("position") as BufferAttribute).array as Float32Array;
  source.dispose();
  return positions;
}

const triangles = new Map<string, Promise<Float32Array>>();

/** A print model as one array of triangle positions (x, y, z per corner). */
export function loadPrintTriangles(modelUrl: string): Promise<Float32Array> {
  const url = printModelUrl(modelUrl);
  let promise = triangles.get(url);
  if (!promise) {
    promise = loadMeshes(url).then((found) => {
      const parts = found.map((mesh) => trianglePositions(mesh.geometry, mesh));
      const out = new Float32Array(parts.reduce((sum, part) => sum + part.length, 0));
      let offset = 0;
      for (const part of parts) {
        out.set(part, offset);
        offset += part.length;
      }
      return out;
    });
    promise.catch(() => triangles.delete(url));
    triangles.set(url, promise);
  }
  return promise;
}

/**
 * The building modules' print models, split by material slot as
 * buildBuildingGeometry expects. The print GLBs carry no colors, normals or
 * UVs; placeholders are added so the builder can merge them like the real ones.
 */
export async function loadPrintModules(): Promise<ModuleGeometries> {
  const entries = await Promise.all(
    BUILDING_MODULE_NAMES.map(async (name) => {
      const found = await loadMeshes(printModelUrl(BUILDING_MODULES[name]));
      const slots: SlotGeometries = {};
      for (const mesh of found) {
        const slot = (mesh.material as Material).name as BuildingSlot;
        const geometry = mesh.geometry.clone();
        const count = geometry.getAttribute("position").count;
        if (!geometry.getAttribute("normal")) geometry.computeVertexNormals();
        if (!geometry.getAttribute("color")) geometry.setAttribute("color", new BufferAttribute(new Float32Array(count * 3), 3));
        if (!geometry.getAttribute("uv")) geometry.setAttribute("uv", new BufferAttribute(new Float32Array(count * 2), 2));
        slots[slot] = geometry;
      }
      return [name, slots] as const;
    })
  );
  return Object.fromEntries(entries) as ModuleGeometries;
}
