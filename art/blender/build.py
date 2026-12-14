"""Headless asset build.

    blender --background --factory-startup --python art/blender/build.py -- <asset_name ...|all>

For each asset script in art/blender/assets/<category>/<name>.py this builds the
mesh, bakes weathering, exports public/models/<category>/<name>.glb and renders
review images into art/previews/. Asset scripts define NAME, CATEGORY,
TRI_BUDGET and build(builder), and may define WEATHER (keyword overrides for
lib.finish.weather) and PAINT (the palette key of the default color of their
"paint" faces, for previews; the app registry's first swatch must match). An asset over its triangle budget or over MAX_DRAW_CALLS
is still exported for review, but the build exits non-zero.

    blender --background --factory-startup --python art/blender/build.py -- --print <asset_name ...|all>

builds the print models instead (plan/Stage-26-Implementation.md D2): each
script again with MeshBuilder in print mode (no glass, no parts marked
printable=False, rods thickened to lib.builder.PRINT_MIN), geometry only,
to public/models/print/<category>/<name>.glb, and writes what print mode did
per asset to art/print_audit.json. No weathering, no previews, no budgets.
"""

import importlib.util
import json
import sys
import traceback
from pathlib import Path

import bpy

ART_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ART_DIR))

from lib.builder import PRINT_MIN, MeshBuilder  # noqa: E402
from lib.finish import draw_calls, export_glb, export_print_glb, triangle_count, weather  # noqa: E402
from lib.palette import REPO_ROOT, load_palette  # noqa: E402
from lib.preview import render_previews  # noqa: E402

# bpy changes between releases; assets are only guaranteed to build on this one.
REQUIRED_VERSION = (5, 2)

# Stage 12 D2: base + emissive + printed + glass at most (roadmap L4/L8 said three).
# Stage 19 adds "paint", still within four for every asset that has it.
MAX_DRAW_CALLS = 4

# Assets finished by hand in the Blender GUI: their .blend is the source, never rebuild.
HAND_FINISHED: set[str] = set()

MODELS_DIR = REPO_ROOT / "public" / "models"
PRINT_MODELS_DIR = MODELS_DIR / "print"
PRINT_AUDIT = ART_DIR.parent / "print_audit.json"

# Never printed (the app drops scatter layers), so they get no print model.
NO_PRINT_MODEL = {"nature_scatter_grass_01", "nature_scatter_leaves_01", "nature_scatter_pebbles_01", "nature_scatter_weeds_01"}
PREVIEWS_DIR = REPO_ROOT / "art" / "previews"


def discover_assets() -> dict[str, Path]:
    return {p.stem: p for p in sorted((ART_DIR / "assets").rglob("*.py"))}


def load_module(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reset_scene() -> None:
    for collection in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for block in list(collection):
            collection.remove(block)


def build_asset(path: Path) -> bool:
    module = load_module(path)
    reset_scene()
    palette = load_palette()

    builder = MeshBuilder(module.NAME, palette)
    builder.paint_preview = getattr(module, "PAINT", None)
    module.build(builder)
    obj = builder.to_object()
    weather(obj, seed=module.NAME, **getattr(module, "WEATHER", {}))

    glb = MODELS_DIR / module.CATEGORY / f"{module.NAME}.glb"
    export_glb(obj, glb)
    tris = triangle_count(obj)
    calls = draw_calls(obj)
    previews = render_previews(obj, PREVIEWS_DIR, palette)

    tris_ok = tris <= module.TRI_BUDGET
    calls_ok = calls <= MAX_DRAW_CALLS
    print(f"[build] {module.NAME}: {tris} tris / budget {module.TRI_BUDGET} {'OK' if tris_ok else 'OVER BUDGET'}")
    print(f"[build]   {calls} draw calls / max {MAX_DRAW_CALLS} {'OK' if calls_ok else 'OVER BUDGET'}")
    print(f"[build]   glb {glb.relative_to(REPO_ROOT)} ({glb.stat().st_size / 1024:.1f} KB)")
    for p in previews:
        print(f"[build]   preview {p.relative_to(REPO_ROOT)}")
    return tris_ok and calls_ok


def build_print_asset(path: Path) -> dict:
    """The asset's print model; returns its audit entry."""
    module = load_module(path)
    reset_scene()
    builder = MeshBuilder(module.NAME, load_palette(), print_mode=True)
    module.build(builder)
    obj = builder.to_object()
    glb = PRINT_MODELS_DIR / module.CATEGORY / f"{module.NAME}.glb"
    export_print_glb(obj, glb)

    log = builder.print_log
    count = lambda action: sum(1 for e in log if e["action"] == action)  # noqa: E731
    thin = sorted(e["size"] for e in log if e["action"] == "thin")
    entry = {
        "tris": triangle_count(obj),
        "kb": round(glb.stat().st_size / 1024, 1),
        "thickened": count("thickened"),
        "dropped": count("dropped"),
        "thin_left": len(thin),
        "thinnest_m": thin[0] if thin else None,
    }
    print(
        f"[print] {module.NAME}: {entry['tris']} tris, {entry['kb']} KB; thickened {entry['thickened']}, "
        f"dropped {entry['dropped']}, thin details left {entry['thin_left']}"
    )
    return entry


def main_print(names: list[str], assets: dict[str, Path]) -> int:
    # The app states the thinnest rod in its print dialog; it must be this PRINT_MIN.
    settings = (REPO_ROOT / "features" / "diorama" / "print" / "printSettings.ts").read_text(encoding="utf-8")
    if f"PRINT_MODEL_MIN_ROD = {PRINT_MIN};" not in settings:
        print(f"[print] PRINT_MODEL_MIN_ROD in features/diorama/print/printSettings.ts must equal PRINT_MIN ({PRINT_MIN})")
        return 1
    audit = json.loads(PRINT_AUDIT.read_text(encoding="utf-8")) if PRINT_AUDIT.exists() else {}
    audit.pop("_about", None)
    ok = True
    for name in names:
        if name in NO_PRINT_MODEL:
            continue
        try:
            audit[name] = build_print_asset(assets[name])
        except Exception:
            traceback.print_exc()
            ok = False
    about = (
        f"Print models (plan/Stage-26-Implementation.md D2). Rods under {PRINT_MIN} m across and at least "
        "0.45 m long are thickened; 'thin_left' counts the parts still under it (details on a surface); "
        "sizes in meters."
    )
    ordered = {"_about": about, **dict(sorted(audit.items()))}
    PRINT_AUDIT.write_text(json.dumps(ordered, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if ok else 1


def main(argv: list[str]) -> int:
    if bpy.app.version[:2] != REQUIRED_VERSION:
        print(f"[build] Blender {'.'.join(map(str, REQUIRED_VERSION))} required, got {bpy.app.version_string}")
        return 1

    print_mode = "--print" in argv
    argv = [a for a in argv if a != "--print"]
    assets = discover_assets()
    names = list(assets) if not argv or argv == ["all"] else argv
    unknown = [n for n in names if n not in assets]
    if unknown:
        print(f"[build] Unknown asset(s): {', '.join(unknown)}. Available: {', '.join(assets)}")
        return 1
    if print_mode:
        # A hand-finished asset would need its print model made by hand too, or `print: "drop"` in the registry.
        return main_print([n for n in names if n not in HAND_FINISHED], assets)

    ok = True
    for name in names:
        if name in HAND_FINISHED:
            print(f"[build] {name}: hand-finished, skipped")
            continue
        try:
            ok = build_asset(assets[name]) and ok
        except Exception:
            traceback.print_exc()
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    sys.exit(main(args))
