#!/usr/bin/env python3
"""
Generate a Litematica .litematic file containing a rotated tauroid (torus-like) shell.

Inputs (CLI):
  - outer radius of the tauroid (blocks)
  - thickness of the tauroid (blocks)
  - x angle of rotation (degrees)
  - y angle of rotation (degrees)
  - texturing preset name

Output:
  - .litematic file readable by Litematica
"""

import argparse
import math
import random
from typing import Dict, List, Tuple

try:
    from litemapy import Schematic, Region, BlockState  # type: ignore
except ImportError as e:
    raise SystemExit(
        "This script requires the 'litemapy' library.\n"
        "Install it with:\n"
        "  pip install litemapy\n"
    ) from e

from textures import TEXTURE_PRESETS, normalise_preset_name, list_presets

Vec3 = Tuple[int, int, int]

# ---------------------------------------------------------------------------
# Pre-create BlockState objects lazily, once we know which presets are used
# ---------------------------------------------------------------------------

_BLOCKSTATE_CACHE: Dict[str, BlockState] = {}


def _get_block_state(block_id: str) -> BlockState:
    """Get or create a BlockState for the given block ID."""
    if block_id not in _BLOCKSTATE_CACHE:
        _BLOCKSTATE_CACHE[block_id] = BlockState(block_id)
    return _BLOCKSTATE_CACHE[block_id]


# ---------------------------------------------------------------------------
# Geometry – tauroid / torus
# ---------------------------------------------------------------------------

def build_rotation_matrix(x_angle_deg: float, y_angle_deg: float) -> List[List[float]]:
    """
    Build a 3x3 rotation matrix R for:
      local -> rotate about X (x_angle), then about Y (y_angle) -> world

    world = R * local
    """
    ax = math.radians(x_angle_deg)
    ay = math.radians(y_angle_deg)

    cx, sx = math.cos(ax), math.sin(ax)
    cy, sy = math.cos(ay), math.sin(ay)

    # Rotation around X
    Rx = [
        [1.0, 0.0, 0.0],
        [0.0, cx, -sx],
        [0.0, sx, cx],
    ]

    # Rotation around Y
    Ry = [
        [cy, 0.0, sy],
        [0.0, 1.0, 0.0],
        [-sy, 0.0, cy],
    ]

    # R = Ry * Rx
    R = [[0.0] * 3 for _ in range(3)]
    for i in range(3):
        for j in range(3):
            R[i][j] = sum(Ry[i][k] * Rx[k][j] for k in range(3))
    return R


def transpose_matrix(M: List[List[float]]) -> List[List[float]]:
    return [list(row) for row in zip(*M)]


def apply_matrix(M: List[List[float]], v: Tuple[float, float, float]) -> Tuple[float, float, float]:
    x, y, z = v
    return (
        M[0][0] * x + M[0][1] * y + M[0][2] * z,
        M[1][0] * x + M[1][1] * y + M[1][2] * z,
        M[2][0] * x + M[2][1] * y + M[2][2] * z,
    )


def generate_tauroid_coords(
    outer_radius: float,
    thickness: float,
    x_angle_deg: float,
    y_angle_deg: float,
    shell_thickness_blocks: float = 2.0,
) -> List[Vec3]:
    """
    Generate integer block coordinates for a rotated tauroid shell.

    Tauroid / torus implicit equation (unrotated, centred at origin):

      Let R_c = centre radius (distance from origin to tube centre)
      Let r  = tube radius = thickness / 2

      For local coordinates (X, Y, Z):
         q = sqrt(X^2 + Z^2)
         distance_to_circle_centre = sqrt((q - R_c)^2 + Y^2)

      Points on the tube surface satisfy distance_to_circle_centre == r.
      We keep all blocks where this distance is within ~shell_thickness_blocks / 2.

    We:
      - define the torus in local coordinates
      - loop over integer coordinates in world space
      - apply the inverse rotation to get local coordinates
      - test the implicit equation in local space
    """
    if thickness <= 0:
        raise ValueError("Thickness must be positive.")
    r = thickness / 2.0
    R_c = outer_radius - r
    if R_c <= 0:
        raise ValueError("Outer radius must be > thickness/2 (so centre radius is positive).")

    # Max distance from centre to any point of torus
    max_r = R_c + r
    max_extent = math.ceil(max_r) + 2  # safety pad

    # Rotation from local -> world
    R = build_rotation_matrix(x_angle_deg, y_angle_deg)
    # Inverse rotation from world -> local (orthonormal matrix, so inverse is transpose)
    R_inv = transpose_matrix(R)

    coords: List[Vec3] = []

    half_shell = shell_thickness_blocks / 2.0
    fudge = 0.3  # makes voxelisation a bit thicker and less patchy

    for x in range(-max_extent, max_extent + 1):
        for y in range(-max_extent, max_extent + 1):
            for z in range(-max_extent, max_extent + 1):
                # Convert world integer position to local coordinates (as floats)
                lx, ly, lz = apply_matrix(R_inv, (float(x), float(y), float(z)))

                q = math.sqrt(lx * lx + lz * lz)
                val = (q - R_c) ** 2 + ly * ly  # squared distance to circle centre

                distance_to_surface = abs(math.sqrt(val) - r)
                if distance_to_surface <= half_shell + fudge:
                    coords.append((x, y, z))

    return coords


# ---------------------------------------------------------------------------
# Litematica / Litemapy helpers
# ---------------------------------------------------------------------------

def compute_bounds(blocks: List[Vec3]) -> Tuple[Vec3, Vec3]:
    xs = [b[0] for b in blocks]
    ys = [b[1] for b in blocks]
    zs = [b[2] for b in blocks]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def build_region_from_coords(
    coords: List[Vec3],
    preset_name: str,
    rng: random.Random,
) -> Region:
    if not coords:
        raise ValueError("No coordinates generated for tauroid; check your radii.")

    (min_x, min_y, min_z), (max_x, max_y, max_z) = compute_bounds(coords)

    width = max_x - min_x + 1
    height = max_y - min_y + 1
    length = max_z - min_z + 1

    # Region origin at (0, 0, 0) inside the schematic
    reg = Region(0, 0, 0, width, height, length)

    norm_preset = normalise_preset_name(preset_name)
    if norm_preset not in TEXTURE_PRESETS:
        print(f"[Warning] Unknown preset '{preset_name}', falling back to 'plain'.")
        norm_preset = "plain"

    preset = TEXTURE_PRESETS[norm_preset]
    block_defs = preset["blocks"]

    # Prebuild block state options and weights
    states = []
    weights = []
    for block_id, weight in block_defs:
        states.append(_get_block_state(block_id))
        weights.append(weight)

    # Normalise weights so absolute scale does not matter
    total_w = sum(weights)
    if total_w <= 0:
        raise ValueError(f"Preset '{norm_preset}' has non-positive total weight.")
    weights = [w / total_w for w in weights]

    for wx, wy, wz in coords:
        rx = wx - min_x
        ry = wy - min_y
        rz = wz - min_z

        # Pick a block state according to the preset weights
        block_state = rng.choices(states, weights=weights, k=1)[0]
        reg[rx, ry, rz] = block_state

    return reg


def create_tauroid_litematic(
    outer_radius: float,
    thickness: float,
    x_angle: float,
    y_angle: float,
    preset_name: str,
    shell_thickness_blocks: float,
    name: str,
    author: str,
    description: str,
    seed: int | None,
    output_path: str,
) -> None:
    rng = random.Random(seed)

    print("Generating tauroid coordinates...")
    coords = generate_tauroid_coords(
        outer_radius=outer_radius,
        thickness=thickness,
        x_angle_deg=x_angle,
        y_angle_deg=y_angle,
        shell_thickness_blocks=shell_thickness_blocks,
    )
    print(f"Generated {len(coords)} blocks in shell.")

    print("Building Litematica region with texturing preset...")
    region = build_region_from_coords(coords, preset_name=preset_name, rng=rng)

    print("Creating schematic and saving .litematic file...")
    schem_name = name or f"Tauroid_R{outer_radius}_T{thickness}_{preset_name}"
    schem_desc = description or (
        f"Tauroid shell (outer_radius={outer_radius}, thickness={thickness}, "
        f"x_angle={x_angle}, y_angle={y_angle}, preset={preset_name})"
    )

    schem: Schematic = region.as_schematic(
        name=schem_name,
        author=author or "TauroidGenerator",
        description=schem_desc,
    )
    schem.save(output_path)
    print(f"Saved: {output_path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a .litematic file for a rotated tauroid (torus) shell with texturing presets."
    )
    parser.add_argument(
        "--outer-radius",
        type=float,
        default=None,
        help="Outer radius of the tauroid (blocks) – distance from centre to outside of tube.",
    )
    parser.add_argument(
        "--thickness",
        type=float,
        default=None,
        help="Thickness of the tauroid (blocks) – diameter of the tube.",
    )
    parser.add_argument(
        "--x-angle",
        type=float,
        default=0.0,
        help="Rotation around X axis in degrees (default: 0).",
    )
    parser.add_argument(
        "--y-angle",
        type=float,
        default=0.0,
        help="Rotation around Y axis in degrees (default: 0).",
    )
    parser.add_argument(
        "--shell-thickness",
        type=float,
        default=2.0,
        help="Approximate shell thickness in blocks (default: 2.0).",
    )
    parser.add_argument(
        "--preset",
        type=str,
        default="plain",
        help="Texturing preset name. Use --list-presets to see options.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for texturing. Use a fixed value to reproduce block pattern.",
    )
    parser.add_argument(
        "--name",
        type=str,
        default="",
        help="Schematic name (shown in Litematica). Defaults to an auto-generated name.",
    )
    parser.add_argument(
        "--author",
        type=str,
        default="",
        help='Schematic author (default: "TauroidGenerator").',
    )
    parser.add_argument(
        "--description",
        type=str,
        default="",
        help="Optional schematic description.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        default="tauroid.litematic",
        help="Output .litematic file name (default: tauroid.litematic).",
    )
    parser.add_argument(
        "--list-presets",
        action="store_true",
        help="List available texturing presets and exit.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.list_presets:
        list_presets()
        return

    if args.outer_radius is None or args.thickness is None:
        raise SystemExit("Error: --outer-radius and --thickness are required unless --list-presets is used.")

    create_tauroid_litematic(
        outer_radius=args.outer_radius,
        thickness=args.thickness,
        x_angle=args.x_angle,
        y_angle=args.y_angle,
        preset_name=args.preset,
        shell_thickness_blocks=args.shell_thickness,
        name=args.name,
        author=args.author,
        description=args.description,
        seed=args.seed,
        output_path=args.output,
    )


if __name__ == "__main__":
    main()
