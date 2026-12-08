import os
from pathlib import Path
import time
import RBC_Statement_to_CSV as rbc


def measure_runtime(func):
    """Decorator that measures and prints the execution time of a function."""
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        elapsed_time = time.time() - start_time
        print(f"Time taken = {elapsed_time}")
        return result
    return wrapper


@measure_runtime
def process_path(target_path):
    """Recursively process a file or directory of statements using the RBC parser."""
    # Resolve the shared output folder relative to the project root.
    output_directory = Path(__file__).resolve().parent.parent / "outputs"
    assert output_directory.is_dir(), f"Output directory does not exist: {output_directory}"

    processed_results = []
    if os.path.isfile(target_path):
        # Process a single statement file directly.
        print("processing: ", target_path)
        processed_results.append(rbc.process_statement(target_path, output_directory))
    elif os.path.isdir(target_path):
        # Walk subdirectories and files in sorted order, recursing into each item.
        for current_dir, subdirs, filenames in os.walk(target_path):
            subdirs.sort()
            filenames.sort()
            for filename in filenames:
                full_path = os.path.join(current_dir, filename)
                process_path(full_path)
    else:
        raise ValueError("Input path is neither a valid file nor a directory")

    print(processed_results)
    return None


default_statement_dir = Path.home() / "Downloads/RBC/RBC_CC"

if __name__ == "__main__":
    # Run batch processing on the default statement directory.
    process_path(default_statement_dir)
