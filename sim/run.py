"""
CLI entry point for gravity well simulation.

Usage:
    python -m sim.run --params <path> --out <path> [--export-ghost <tag>]

Example:
    python -m sim.run --params data/rig/rig_params.yaml --out runs/test/trajectory.csv
    python -m sim.run --params data/rig/rig_params.yaml --out runs/E1/trajectory.csv --export-ghost E1
"""

import sys
import argparse
from pathlib import Path

from .params import load_params
from .surface import create_surface
from .dynamics import Dynamics
from .termination import TerminationChecker
from .integrator import integrate
from .output import write_output, write_ghost


def main():
    """Main entry point for simulation."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description='SpecterSync gravity well simulation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m sim.run --params data/rig/rig_params.yaml --out runs/test/trajectory.csv
  python -m sim.run --params data/rig/rig_params.yaml --out runs/E1/trajectory.csv --export-ghost E1
        """
    )
    
    parser.add_argument(
        '--params',
        required=True,
        help='Path to YAML parameter file'
    )
    
    parser.add_argument(
        '--out',
        required=True,
        help='Path to output CSV file'
    )
    
    parser.add_argument(
        '--export-ghost',
        dest='export_ghost',
        default=None,
        help='Export ghost trajectory with given tag (e.g., E1)'
    )
    
    args = parser.parse_args()
    
    try:
        # Load parameters
        print(f"Loading parameters from {args.params}...")
        params = load_params(args.params)
        
        # Workspace root is current working directory
        # (relative paths in params are resolved against cwd)
        workspace_root = Path.cwd()
        
        # Create surface
        print(f"Creating surface (type: {params.surface['type']})...")
        surface = create_surface(params, workspace_root)
        
        # Create dynamics
        print("Initializing dynamics...")
        dynamics = Dynamics(params, surface)
        
        # Create termination checker
        print("Setting up termination conditions...")
        termination = TerminationChecker(params)
        
        # Run integration
        print("Running integration...")
        result = integrate(dynamics, params, termination)
        
        print(f"Integration completed: {len(result.t)} steps, stop reason: {result.stop_reason}")
        
        # Write output
        print(f"Writing output to {args.out}...")
        write_output(result, params, surface, args.out)
        
        # Export ghost if requested
        if args.export_ghost:
            print(f"Exporting ghost trajectory with tag {args.export_ghost}...")
            write_ghost(result, params, surface, args.export_ghost)
            print("Ghost export complete.")
        
        print("Simulation complete.")
        return 0
        
    except FileNotFoundError as e:
        print(f"Error: File not found - {e}", file=sys.stderr)
        return 1
    
    except ValueError as e:
        print(f"Error: Invalid parameter or data - {e}", file=sys.stderr)
        return 1
    
    except RuntimeError as e:
        print(f"Error: Simulation failed - {e}", file=sys.stderr)
        return 1
    
    except FileExistsError as e:
        print(f"Error: Output file exists - {e}", file=sys.stderr)
        return 1
    
    except Exception as e:
        print(f"Error: Unexpected error - {type(e).__name__}: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())