"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { createPortal } from "react-dom";
import { motion, AnimatePresence } from "framer-motion";
import { AlertTriangle, Loader2 } from "lucide-react";
import { cn } from "@/lib/cn";
import { sceneOf, useDioramaStore } from "../store/dioramaStore";
import { slugify } from "../utils/sceneSerializer";
import { downloadBlob, toPrintFile } from "./printExport";
import { buildPrintPiece, printBaseSize } from "./printScene";
import {
  COMMON_BED_MM,
  loadPrintSettings,
  PRINT_FORMATS,
  PRINT_MATERIALS,
  PRINT_SCALES,
  savePrintSettings,
  thinnestRodMm,
  type PrintFormat,
  type PrintMaterial,
  type PrintSettings,
} from "./printSettings";

interface PrintDialogProps {
  open: boolean;
  onClose: () => void;
}

type Result = {
  fileName: string;
  size: { x: number; y: number; z: number };
  triangles: number;
  kb: number;
  loose: string[];
  left: number;
};

const CHOICE =
  "rounded-xl border px-3 py-2 text-left text-sm transition-colors focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[#8B6F52] cursor-pointer";
const CHOICE_ON = "border-[#F0B27A] bg-white text-[#4A3421]";
const CHOICE_OFF = "border-[#8b6f52]/15 bg-white/50 text-[#4A3421]/75 hover:bg-white";

const mm = (value: number) => `${Math.round(value)}`;

function Choice({ selected, onClick, children }: { selected: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button type="button" aria-pressed={selected} onClick={onClick} className={cn(CHOICE, selected ? CHOICE_ON : CHOICE_OFF)}>
      {children}
    </button>
  );
}

function Warning({ children }: { children: React.ReactNode }) {
  return (
    <p className="flex gap-2 text-xs text-[#8B5A2B]">
      <AlertTriangle size={13} className="mt-0.5 shrink-0" aria-hidden />
      <span>{children}</span>
    </p>
  );
}

/**
 * "Print file" (plan/Stage-26-Implementation.md D3): the open diorama as a
 * single solid piece for a 3D printer or a print shop.
 */
export function PrintDialog({ open, onClose }: PrintDialogProps) {
  // The portal needs document.body, which the server render does not have.
  const isClient = useSyncExternalStore(
    subscribeNever,
    () => true,
    () => false
  );
  if (!isClient) return null;
  return createPortal(<AnimatePresence>{open && <PrintPanel key="print" onClose={onClose} />}</AnimatePresence>, document.body);
}

const subscribeNever = () => () => {};

/** The dialog itself, mounted fresh on every opening: the last settings, no old result. */
function PrintPanel({ onClose }: { onClose: () => void }) {
  const [settings, setSettings] = useState<PrintSettings>(loadPrintSettings);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState<string | null>(null);
  const environment = useDioramaStore((s) => s.environment);

  // The editor's shortcuts (Delete, Ctrl+Z, W/E/R, Esc, …) listen on the window. A listener there in the
  // capture phase sees every key first, wherever the focus is, and keeps it from them while the dialog is open.
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      event.stopPropagation();
      if (event.key === "Escape" && !busy) onClose();
    };
    window.addEventListener("keydown", onKeyDown, true);
    return () => window.removeEventListener("keydown", onKeyDown, true);
  }, [busy, onClose]);

  const update = (patch: Partial<PrintSettings>) => {
    const next = { ...settings, ...patch };
    setSettings(next);
    savePrintSettings(next);
    setResult(null);
  };

  const material = PRINT_MATERIALS[settings.material];
  const base = printBaseSize(environment, settings.scale);
  const rod = thinnestRodMm(settings.scale);
  const tooThin = rod < material.minRodMm - 1e-6;
  const largerScale = PRINT_SCALES.filter((n) => thinnestRodMm(n) >= material.minRodMm - 1e-6).at(-1);
  // Once made, the piece's own footprint counts: trees and eaves can reach past the base.
  const footprint = result ? result.size : base;
  const fitsBed = Math.max(footprint.x, footprint.y) <= COMMON_BED_MM.x && Math.min(footprint.x, footprint.y) <= COMMON_BED_MM.y;
  const fittingScale = PRINT_SCALES.find((n) => {
    const size = printBaseSize(environment, n);
    return Math.max(size.x, size.y) <= COMMON_BED_MM.x && Math.min(size.x, size.y) <= COMMON_BED_MM.y;
  });

  const makeFile = async () => {
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const state = useDioramaStore.getState();
      const scene = sceneOf(state);
      const piece = await buildPrintPiece(scene.objects, scene.environment, settings);
      const blob = toPrintFile(piece.positions, settings.format, scene.name);
      const fileName = `${slugify(scene.name, "diorama")}-1-${settings.scale}.${settings.format}`;
      downloadBlob(fileName, blob);
      setResult({
        fileName,
        size: piece.size,
        triangles: piece.positions.length / 9,
        kb: blob.size / 1024,
        loose: piece.loose,
        left: piece.left,
      });
    } catch (cause) {
      console.warn("[diorama] Could not make the print file", cause);
      setError("The print file could not be made. Try again; if it keeps failing, reload the page.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.15 }}
      onClick={busy ? undefined : onClose}
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#2b1d12]/30 p-4 backdrop-blur-sm"
    >
      <motion.div
        role="dialog"
        aria-modal="true"
        aria-labelledby="print-title"
        initial={{ opacity: 0, scale: 0.96, y: 8 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.96, y: 8 }}
        transition={{ duration: 0.2, ease: "easeOut" }}
        onClick={(event) => event.stopPropagation()}
        className="max-h-[calc(100vh-2rem)] w-full max-w-lg overflow-y-auto rounded-3xl border border-[#8b6f52]/15 bg-[#FDF6EC] p-5 shadow-[0_16px_48px_rgba(74,52,33,0.25)]"
      >
        <h3 id="print-title" className="text-sm font-semibold text-[#4A3421]">
          Print file
        </h3>
        <p className="mt-1 text-sm text-[#4A3421]/60">This diorama as one solid piece, for a 3D printer or a print shop.</p>

        {/* The choices are fixed while a file is being made, so the result matches what they show. */}
        <fieldset disabled={busy}>
          <fieldset className="mt-4">
            <legend className="mb-1.5 text-xs font-medium text-[#4A3421]/60">Printer</legend>
            <div className="grid grid-cols-2 gap-2">
              {(Object.keys(PRINT_MATERIALS) as PrintMaterial[]).map((key, index) => (
                <button
                  key={key}
                  autoFocus={index === 0}
                  type="button"
                  aria-pressed={settings.material === key}
                  onClick={() =>
                    update({
                      material: key,
                      scale: PRINT_MATERIALS[key].defaultScale,
                    })
                  }
                  className={cn(CHOICE, settings.material === key ? CHOICE_ON : CHOICE_OFF)}
                >
                  <span className="block font-medium">{PRINT_MATERIALS[key].label}</span>
                  <span className="block text-xs text-[#4A3421]/55">{PRINT_MATERIALS[key].hint}</span>
                </button>
              ))}
            </div>
          </fieldset>

          <fieldset className="mt-3">
            <legend className="mb-1.5 text-xs font-medium text-[#4A3421]/60">Scale</legend>
            <div className="grid grid-cols-4 gap-2">
              {PRINT_SCALES.map((n) => (
                <Choice key={n} selected={settings.scale === n} onClick={() => update({ scale: n })}>
                  <span className="block text-center font-medium">1:{n}</span>
                </Choice>
              ))}
            </div>
          </fieldset>

          <fieldset className="mt-3">
            <legend className="mb-1.5 text-xs font-medium text-[#4A3421]/60">File</legend>
            <div className="grid grid-cols-2 gap-2">
              {(Object.keys(PRINT_FORMATS) as PrintFormat[]).map((key) => (
                <Choice key={key} selected={settings.format === key} onClick={() => update({ format: key })}>
                  <span className="block font-medium">{PRINT_FORMATS[key].label}</span>
                  <span className="block text-xs text-[#4A3421]/55">{PRINT_FORMATS[key].hint}</span>
                </Choice>
              ))}
            </div>
          </fieldset>

          <label className="mt-3 flex cursor-pointer items-center gap-2 text-sm text-[#4A3421]">
            <input
              type="checkbox"
              checked={settings.includeFigures}
              onChange={(event) => update({ includeFigures: event.target.checked })}
              className="h-4 w-4 accent-[#F0B27A]"
            />
            Include people and bicycles <span className="text-xs text-[#4A3421]/50">(small and fragile)</span>
          </label>
        </fieldset>

        <div className="mt-4 rounded-2xl border border-[#8b6f52]/15 bg-white/50 p-3">
          <p className="text-sm text-[#4A3421]">
            {result ? (
              <>
                Piece{" "}
                <strong>
                  {mm(result.size.x)} × {mm(result.size.y)} × {mm(result.size.z)} mm
                </strong>
              </>
            ) : (
              <>
                Base{" "}
                <strong>
                  {mm(base.x)} × {mm(base.y)} mm
                </strong>
              </>
            )}
            <span className="text-[#4A3421]/55"> · thinnest poles {rod.toFixed(1)} mm</span>
          </p>
          <p className="mt-1 text-xs text-[#4A3421]/55">
            Left out: power lines, road paint, grass and leaves, glass. The print is one color; paint it by hand.
          </p>
          <div className="mt-2 flex flex-col gap-1.5">
            {tooThin && (
              <Warning>
                At 1:{settings.scale} the poles and lamp arms come out {rod.toFixed(1)} mm thick, thinner than {material.printer}
                builds reliably ({material.minRodMm} mm)
                {largerScale ? `. Choose 1:${largerScale} or larger.` : "."}
              </Warning>
            )}
            {!fitsBed && (
              <Warning>
                Larger than many printers&apos; beds (about {COMMON_BED_MM.x} × {COMMON_BED_MM.y} mm): it needs a print shop or a large
                printer
                {fittingScale ? `, or choose 1:${fittingScale}` : ""}.
              </Warning>
            )}
            {settings.material === "fdm" && (
              <Warning>Eaves, balconies and lamp arms print on supports the slicer adds; break them off afterwards.</Warning>
            )}
          </div>
        </div>

        {result && (
          <div role="status" className="mt-3 text-xs text-[#4A3421]/70">
            <p>
              Saved <strong>{result.fileName}</strong>: {mm(result.size.x)} × {mm(result.size.y)} × {mm(result.size.z)} mm,{" "}
              {result.triangles.toLocaleString("en-US")} triangles,{" "}
              {result.kb < 1024 ? `${Math.round(result.kb)} KB` : `${(result.kb / 1024).toFixed(1)} MB`}.
              {result.left > 0 && ` ${result.left} object${result.left === 1 ? "" : "s"} left out.`}
            </p>
            {result.loose.length > 0 && (
              <div className="mt-1.5">
                <Warning>Not touching anything, so they would print as loose pieces: {[...new Set(result.loose)].join(", ")}.</Warning>
              </div>
            )}
          </div>
        )}
        {error && (
          <p role="alert" className="mt-3 text-xs text-red-700">
            {error}
          </p>
        )}

        <div className="mt-4 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            disabled={busy}
            className="rounded-full border border-[#8b6f52]/20 bg-white/50 px-4 py-2 text-sm font-medium text-[#4A3421] transition-colors hover:bg-white cursor-pointer disabled:cursor-wait disabled:opacity-60"
          >
            {result ? "Done" : "Cancel"}
          </button>
          <button
            type="button"
            onClick={makeFile}
            disabled={busy}
            className="flex items-center gap-1.5 rounded-full bg-[#F0B27A] px-4 py-2 text-sm font-medium text-[#4A3421] shadow-[0_4px_16px_rgba(240,178,122,0.4)] transition-colors hover:bg-[#eda868] cursor-pointer disabled:cursor-wait disabled:opacity-70"
          >
            {busy && <Loader2 size={14} className="animate-spin" aria-hidden />}
            {busy ? "Making file…" : "Make file"}
          </button>
        </div>
      </motion.div>
    </motion.div>
  );
}
