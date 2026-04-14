"""
CLI argument generation from shape metadata.

Shapes define their parameters using ShapeParameter metadata,
which can be automatically converted to argparse arguments.
"""

import argparse
from typing import Type, Any

from ..core.shape import BaseShape, ShapeParameter
from ..materials.presets import list_presets


def add_shape_arguments(
    parser: argparse.ArgumentParser,
    shape_class: Type[BaseShape],
) -> None:
    """
    Add shape-specific arguments to a parser.

    Args:
        parser: argparse.ArgumentParser to add arguments to
        shape_class: Shape class with parameter metadata
    """
    for param in shape_class.parameters:
        arg_name = f"--{param.name.replace('_', '-')}"
        kwargs: dict[str, Any] = {
            "type": param.param_type,
            "help": param.description,
        }

        if param.default is not None:
            kwargs["default"] = param.default
        else:
            kwargs["required"] = True

        parser.add_argument(arg_name, **kwargs)


def add_common_arguments(parser: argparse.ArgumentParser) -> None:
    """
    Add arguments common to all shape CLIs.

    These include transform, material, shell, and output options.
    """
    # Transform arguments
    transform_group = parser.add_argument_group("transform")
    transform_group.add_argument(
        "--translate",
        type=float,
        nargs=3,
        default=[0, 0, 0],
        metavar=("X", "Y", "Z"),
        help="Translation offset (default: 0 0 0)",
    )
    transform_group.add_argument(
        "--rotate-x",
        type=float,
        default=0.0,
        help="Rotation around X axis in degrees (default: 0)",
    )
    transform_group.add_argument(
        "--rotate-y",
        type=float,
        default=0.0,
        help="Rotation around Y axis in degrees (default: 0)",
    )
    transform_group.add_argument(
        "--rotate-z",
        type=float,
        default=0.0,
        help="Rotation around Z axis in degrees (default: 0)",
    )

    # Material arguments
    material_group = parser.add_argument_group("material")
    material_group.add_argument(
        "--preset",
        type=str,
        default="plain",
        help="Texturing preset name (default: plain). Use --list-presets to see options.",
    )
    material_group.add_argument(
        "--list-presets",
        action="store_true",
        help="List available texturing presets and exit.",
    )

    # Shell arguments
    shell_group = parser.add_argument_group("shell")
    shell_group.add_argument(
        "--shell-thickness",
        type=float,
        default=2.0,
        help="Shell thickness in blocks. Use 0 for solid. (default: 2.0)",
    )

    # Output arguments
    output_group = parser.add_argument_group("output")
    output_group.add_argument(
        "-o", "--output",
        type=str,
        default=None,
        help="Output .litematic file name",
    )
    output_group.add_argument(
        "--name",
        type=str,
        default="",
        help="Schematic name shown in Litematica",
    )
    output_group.add_argument(
        "--author",
        type=str,
        default="",
        help='Schematic author (default: "LitematicaFramework")',
    )
    output_group.add_argument(
        "--description",
        type=str,
        default="",
        help="Schematic description",
    )
    # Some shapes already declare their own --seed; skip the common one in that case.
    if "--seed" not in parser._option_string_actions:
        output_group.add_argument(
            "--seed",
            type=int,
            default=None,
            help="Random seed for reproducible texturing",
        )


def run_shape_cli(
    shape_class: Type[BaseShape],
    args: argparse.Namespace,
) -> None:
    """
    Execute a shape CLI command.

    Args:
        shape_class: Shape class to instantiate
        args: Parsed command-line arguments
    """
    # Handle --list-presets
    if args.list_presets:
        list_presets()
        return

    # Extract shape parameters from args
    shape_params = {}
    for param in shape_class.parameters:
        arg_name = param.name.replace("-", "_")
        if hasattr(args, arg_name):
            shape_params[param.name] = getattr(args, arg_name)

    # Create shape
    shape = shape_class(**shape_params)

    # Build transform
    from ..core.transform import Transform
    transform = (
        Transform.rotation_x(args.rotate_x)
        .then(Transform.rotation_y(args.rotate_y))
        .then(Transform.rotation_z(args.rotate_z))
        .then(Transform.translation(*args.translate))
    )

    # Get material
    from ..materials import get_preset
    try:
        material = get_preset(args.preset)
    except KeyError as e:
        print(f"Error: {e}")
        print("Use --list-presets to see available presets.")
        return

    # Build scene
    from ..scene import Scene
    scene = Scene(
        name=args.name or f"{shape_class.shape_name.title()}",
        author=args.author,
        description=args.description,
        seed=args.seed,
    )
    scene.add(
        shape=shape,
        material=material,
        transform=transform,
        shell_thickness=args.shell_thickness,
    )

    # Determine output path
    output_path = args.output or f"{shape_class.shape_name}.litematic"

    # Export
    from ..export import export_scene
    export_scene(scene, output_path)
