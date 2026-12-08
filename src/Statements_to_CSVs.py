import os
import argparse
from pathlib import Path
import time
import RBC_Statement_to_CSV as rbc

def timer(func):
    """just curious how long it takes. want to have verboseness"""
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        stop = time.time()
        delta = stop - start
        print(f"Time taken = {delta}")
        return result
    return wrapper

@timer
def apply(path):
    output_directory = Path(__file__).resolve().parent.parent / "outputs"
    assert output_directory.is_dir(), f"Output directory does not exist: {output_directory}"
    accounted = []
    if os.path.isfile(path):
        # accounted.append(path)
        print('processing: ', path)
        # handle edge cases: output dir DNE
        accounted.append(rbc.main(path, output_directory))
    elif os.path.isdir(path):
        for name, dirs, files in os.walk(path):
            dirs.sort()
            files.sort()
            # if dirs != []:
            #     for dir in dirs:
            #         apply(os.path.join(name, dir))
            for file in files:
                full_name = os.path.join(name, file)
                apply(full_name)
                # accounted.append(full_name)
    # accounted.sort()
    else:
        raise Exception("input not a file or dir")  # make it if not pdf or dir
    print(accounted)
    return None

sfile = Path.home() / "Downloads/RBC/RBC_CC" # put particular statement here
if __name__ == "__main__":
    ## make sfile something you give in he cli
    output = apply(sfile)
# trdf, acctdf = apply(sfile)
