import os

import pytest

python_exe = "python"
weather_file = os.path.join("..", "GBR_ENG_Leeds.Wea.Ctr.033470_TMYx 2.epw")
hem_py = os.path.join("src", "hem.py")




def _test_demo_file(root: str, file: str):
    # Run HEM on a demo file and check its results against the expected results
    demo_dir = os.path.normpath(root).split(os.path.sep)[2]
    assert demo_dir in ["core", "wrappers"]
    demo_base = file[:-5]  # Remove the trailing .json
    demo_file = os.path.join(root, f"{file}")
    hem_flags = ["--future-homes-standard"] if "future_homes_standard" in root else []
    cmd = f"{python_exe} {hem_py} -w \"{weather_file}\" {' '.join(hem_flags)} {demo_file}"
    print(f"executing cmd: {cmd}")
    ret = os.system(cmd)
    assert ret == 0
    # Results will be output in test/demo_files/{demo_dir}/{demo_base}__results/{demo_file}__{demo_dir}__results.csv
    results_file = os.path.join(root, f"{demo_base}__results", f"{demo_base}__{demo_dir}__results.csv")
    # Expected results are in test/e2e/expected_results/{demo_dir}/{demo_base}__results/{demo_file}__{demo_dir}__results.csv
    expected_results_file = os.path.join(
        "test", "e2e", "expected_results", demo_dir, f"{demo_base}__results", f"{demo_base}__{demo_dir}__results.csv"
    )
    # Compare the 2 files
    cmd = f"diff {results_file} {expected_results_file}"
    print(f"executing cmd: {cmd}")
    ret = os.system(cmd)
    assert ret == 0


def test_all_demo_files():
    # Run HEM with all the files under the directory test/demo_files
    for root, dirs, files in os.walk(os.path.join("test", "demo_files")):
        for file in files:
            if file.endswith(".json"):
                _test_demo_file(root, file)
