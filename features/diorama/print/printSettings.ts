/**
 * The choices of the print dialog (plan/Stage-26-Implementation.md D3) and
 * what each implies. An editor preference: remembered in this browser, never
 * stored in the scene.
 */

export type PrintMaterial = "fdm" | "resin";
export type PrintFormat = "stl" | "3mf";

export interface PrintSettings {
  material: PrintMaterial;
  /** The N of 1:N. */
  scale: number;
  format: PrintFormat;
  /** People, the cat and bicycles (the registry's `print: "figure"`). */
  includeFigures: boolean;
}

export const PRINT_MATERIALS: Record<
  PrintMaterial,
  { label: string; printer: string; hint: string; minRodMm: number; defaultScale: number }
> = {
  fdm: {
    label: "FDM · PLA",
    printer: "an FDM printer",
    hint: "Basic filament printer. Cheap; shows its layers.",
    minRodMm: 1.2,
    defaultScale: 120,
  },
  resin: {
    label: "Resin",
    printer: "a resin printer",
    hint: "Fine detail, smooth surface. Dearer.",
    minRodMm: 0.8,
    defaultScale: 150,
  },
};

export const PRINT_SCALES = [87, 100, 120, 150] as const;

export const PRINT_FORMATS: Record<PrintFormat, { label: string; hint: string }> = {
  stl: {
    label: "STL",
    hint: "Accepted by every printer, slicer and print shop.",
  },
  "3mf": {
    label: "3MF",
    hint: "Newer; carries its units, so the size cannot be misread.",
  },
};

/**
 * The defaults are the safest for a first print (the user's choice,
 * 2026-12-14): a basic FDM printer, a scale where a full plot fits nearly any
 * printer's bed, the format every shop accepts, no fragile figures.
 */
export const DEFAULT_PRINT_SETTINGS: PrintSettings = {
  material: "fdm",
  scale: 120,
  format: "stl",
  includeFigures: false,
};

/** The thinnest rod the print models have, in meters (art/blender/lib/builder.py PRINT_MIN). */
export const PRINT_MODEL_MIN_ROD = 0.15;

/** The block under the ground, in millimeters at any scale. */
export const BASE_SLAB_MM = 5;

/** A common FDM bed (a Prusa MK4 is 250 × 210 mm; many are 220 × 220 or 256 × 256). */
export const COMMON_BED_MM = { x: 250, y: 210 };

const STORAGE_KEY = "diorama-print-settings";

export function loadPrintSettings(): PrintSettings {
  try {
    const raw = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "null") as Partial<PrintSettings> | null;
    if (!raw) return DEFAULT_PRINT_SETTINGS;
    return {
      material: raw.material === "resin" ? "resin" : "fdm",
      scale: PRINT_SCALES.includes(raw.scale as (typeof PRINT_SCALES)[number]) ? (raw.scale as number) : DEFAULT_PRINT_SETTINGS.scale,
      format: raw.format === "3mf" ? "3mf" : "stl",
      includeFigures: raw.includeFigures === true,
    };
  } catch {
    return DEFAULT_PRINT_SETTINGS;
  }
}

export function savePrintSettings(settings: PrintSettings): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
  } catch {
    // A preference only; the dialog works without it.
  }
}

/** How thick the thinnest rod of the print models comes out, in millimeters. */
export function thinnestRodMm(scale: number): number {
  return (PRINT_MODEL_MIN_ROD * 1000) / scale;
}
