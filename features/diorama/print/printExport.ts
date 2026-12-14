import { strToU8, zipSync } from "three/examples/jsm/libs/fflate.module.js";
import type { PrintFormat } from "./printSettings";

/**
 * Print files from a piece's triangles (millimeters, Z up): binary STL, or a
 * 3MF package holding one mesh object (plan/Stage-26-Implementation.md D3).
 */

/** Binary STL: an 80-byte header, the triangle count, then 50 bytes per triangle. */
export function toStl(positions: Float32Array, title: string): Blob {
  const count = positions.length / 9;
  const buffer = new ArrayBuffer(84 + count * 50);
  const view = new DataView(buffer);
  // The header must not begin with "solid" (the mark of an ASCII STL); UTF-8 is cut at 80 bytes.
  const header = strToU8(`Japanese Diorama Builder, ${title}, millimeters`).subarray(0, 80);
  new Uint8Array(buffer, 0, header.length).set(header);
  view.setUint32(80, count, true);
  let offset = 84;
  for (let t = 0; t < count; t++) {
    const k = t * 9;
    const ux = positions[k + 3] - positions[k];
    const uy = positions[k + 4] - positions[k + 1];
    const uz = positions[k + 5] - positions[k + 2];
    const vx = positions[k + 6] - positions[k];
    const vy = positions[k + 7] - positions[k + 1];
    const vz = positions[k + 8] - positions[k + 2];
    let nx = uy * vz - uz * vy;
    let ny = uz * vx - ux * vz;
    let nz = ux * vy - uy * vx;
    const length = Math.hypot(nx, ny, nz) || 1;
    nx /= length;
    ny /= length;
    nz /= length;
    view.setFloat32(offset, nx, true);
    view.setFloat32(offset + 4, ny, true);
    view.setFloat32(offset + 8, nz, true);
    for (let c = 0; c < 9; c++) view.setFloat32(offset + 12 + c * 4, positions[k + c], true);
    view.setUint16(offset + 48, 0, true);
    offset += 50;
  }
  return new Blob([buffer], { type: "model/stl" });
}

const escapeXml = (text: string) =>
  text.replace(
    /[<>&"']/g,
    (c) =>
      ({
        "<": "&lt;",
        ">": "&gt;",
        "&": "&amp;",
        '"': "&quot;",
        "'": "&apos;",
      })[c] ?? c
  );

/** Rounds to a micrometer so that corners shared by triangles become one vertex. */
const round = (value: number) => Math.round(value * 1000) / 1000;

/** 3MF core: vertices shared between triangles, degenerate triangles left out (the format forbids them). */
export function to3mf(positions: Float32Array, title: string): Blob {
  const index = new Map<string, number>();
  const vertices: string[] = [];
  const triangles: string[] = [];
  const corner = (k: number) => {
    const x = round(positions[k]);
    const y = round(positions[k + 1]);
    const z = round(positions[k + 2]);
    const key = `${x},${y},${z}`;
    let i = index.get(key);
    if (i === undefined) {
      i = vertices.length;
      index.set(key, i);
      vertices.push(`<vertex x="${x}" y="${y}" z="${z}"/>`);
    }
    return i;
  };
  for (let k = 0; k < positions.length; k += 9) {
    const a = corner(k);
    const b = corner(k + 3);
    const c = corner(k + 6);
    if (a !== b && b !== c && a !== c) triangles.push(`<triangle v1="${a}" v2="${b}" v3="${c}"/>`);
  }

  const model = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">',
    `<metadata name="Title">${escapeXml(title)}</metadata>`,
    '<metadata name="Application">Japanese Diorama Builder</metadata>',
    '<resources><object id="1" type="model"><mesh><vertices>',
    vertices.join(""),
    "</vertices><triangles>",
    triangles.join(""),
    "</triangles></mesh></object></resources>",
    '<build><item objectid="1"/></build>',
    "</model>",
  ].join("\n");

  const contentTypes =
    '<?xml version="1.0" encoding="UTF-8"?>' +
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' +
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' +
    '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>' +
    "</Types>";
  const rels =
    '<?xml version="1.0" encoding="UTF-8"?>' +
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
    '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>' +
    "</Relationships>";

  const zip = zipSync(
    {
      "[Content_Types].xml": strToU8(contentTypes),
      "_rels/.rels": strToU8(rels),
      "3D/3dmodel.model": strToU8(model),
    },
    { level: 6 }
  );
  return new Blob([zip], { type: "model/3mf" });
}

export function toPrintFile(positions: Float32Array, format: PrintFormat, title: string): Blob {
  return format === "3mf" ? to3mf(positions, title) : toStl(positions, title);
}

export function downloadBlob(fileName: string, blob: Blob): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = fileName;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  // Some browsers read the blob after click() returns.
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
